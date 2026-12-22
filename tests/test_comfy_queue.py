"""comfy_queue.py against a stand-in ComfyUI that is slow, forgets jobs, refuses graphs and fails them.
Standard library only; the same file is in every repository that ships comfy_queue.py. Run: python tests/test_comfy_queue.py
Other tests here may use the stand-in: from test_comfy_queue import Server
"""
import contextlib
import faulthandler
import io
import json
import re
import socketserver
import sys
import threading
import time
import unittest
import urllib.parse
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
for folder in [HERE, HERE.parent / "scripts", *HERE.parent.glob("skills/*/scripts")]:
    if (folder / "comfy_queue.py").is_file():
        sys.path.insert(0, str(folder))
import comfy_queue as cq  # noqa: E402

GRAPH = {"9": {"class_type": "SaveImage", "inputs": {}}}


def done(filename="a.png", node="9", kind="images"):
    return {"status": {"status_str": "success", "completed": True, "messages": []}, "outputs": {node: {kind: [{"filename": filename}]}}}


def failed(kind="execution_error", **info):
    return {"status": {"status_str": "error", "completed": False, "messages": [["execution_start", {}], [kind, info]]}, "outputs": {}}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, data, code=200):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        with contextlib.suppress(OSError):  # the client may have given up on a slow answer
            self.send_response(code)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def silent(self, kind):
        """True, after a while, for the first n requests of a kind, which get no answer."""
        s = self.server
        s.seen[kind] = s.seen.get(kind, 0) + 1
        if s.seen[kind] <= s.silent.get(kind, 0):
            time.sleep(s.silence)
            return True
        return False

    def do_POST(self):
        s = self.server
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if self.path == "/upload/image":
            form, name = {}, None
            for part in body.split(b"--" + self.headers["Content-Type"].split("boundary=")[1].encode())[1:-1]:
                head, _, data = part[2:-2].partition(b"\r\n\r\n")
                field, *file = [x.decode() for x in re.findall(rb'name="([^"]*)"', head)]
                form[field], name = data, file[0] if file else name
            s.files[name] = form["image"]
            return self.silent("upload") or self.reply({"name": name, "subfolder": form["subfolder"].decode(), "type": "input"})
        body = json.loads(body)
        pid = body.get("prompt_id") or str(uuid.uuid4())
        if s.refuse:
            return self.reply(s.refuse, 400)
        if s.seen.get("post") or not s.drops_first_post:
            s.jobs.append(pid)
            s.graphs.append(body["prompt"])
        if not self.silent("post"):
            self.reply({"prompt_id": pid, "number": 1, "node_errors": s.node_errors})

    def do_GET(self):
        s, path = self.server, urllib.parse.urlsplit(self.path)
        kind, _, pid = path.path.strip("/").partition("/")
        if self.silent(kind):
            return
        phase = s.phase() if callable(s.phase) else s.phase
        if kind == "queue":
            jobs = [[1, j, {}, {}, []] for j in s.jobs]
            self.reply({"queue_running": jobs if phase == "running" else [], "queue_pending": jobs if phase == "pending" else []})
        elif kind == "history":
            entry = s.entry(s.jobs.index(pid)) if callable(s.entry) and pid in s.jobs else s.entry
            self.reply({pid: entry} if phase == "done" and pid in s.jobs else {})
        elif kind == "view":
            name = urllib.parse.parse_qs(path.query)["filename"][0]
            self.reply(s.files[name] if name in s.files else {"error": "no such file"}, 200 if name in s.files else 404)
        else:
            page = path.path.strip("/")
            self.reply(s.pages.get(page, {}), 200 if page in s.pages else 404)


class Server(ThreadingHTTPServer):
    """phase: pending, running, done or gone, or a function that says which. entry: the history entry of every job, or a
    function of the job's number. silent: {"post": 1} leaves the first POST without an answer. pages: other paths."""
    daemon_threads = True

    def __init__(self, **settings):
        super().__init__(("127.0.0.1", 0), Handler)
        self.jobs, self.graphs, self.seen, self.silent, self.silence = [], [], {}, {}, 0.6
        self.phase, self.entry, self.files = "done", done(), {"a.png": b"PNG"}
        self.refuse, self.node_errors, self.drops_first_post, self.pages = None, {}, False, {}
        self.__dict__.update(settings)
        self.url = "http://127.0.0.1:%d" % self.server_address[1]
        threading.Thread(target=self.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()

    def server_bind(self):  # HTTPServer's own also looks up the host's name, which takes half a minute on some Macs
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]

    def close(self):
        self.shutdown()
        self.server_close()


class Queue(unittest.TestCase):
    def setUp(self):
        faulthandler.dump_traceback_later(30, exit=True)  # a lost protection shows as a hang: end it, with the place
        self.addCleanup(faulthandler.cancel_dump_traceback_later)
        self.s = Server()
        self.said = io.StringIO()
        quiet = contextlib.redirect_stderr(self.said)
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        self.addCleanup(self.s.close)

    def impatient(self):
        """Every request gives up after 0.1 s."""
        real, cq.call = cq.call, lambda base, path, data=None, timeout=30: real(base, path, data, 0.1)
        self.addCleanup(setattr, cq, "call", real)

    def wait(self, timeout=5, **limits):
        self.s.jobs.append("job")
        return cq.wait(self.s.url, "job", timeout, **{"poll": 0.02, "every": 0.05, **limits})

    def says(self, text, call, *a, **kw):
        with self.assertRaises(cq.QueueError) as e:
            call(*a, **kw)
        self.assertIn(text, str(e.exception))

    def test_a_job_runs_and_its_file_comes_back(self):
        entry = cq.run(self.s.url + "/", GRAPH, 5, "test")
        self.assertEqual([cq.fetch(self.s.url + "/", f) for f in cq.files(entry)], [b"PNG"])
        self.assertEqual((self.s.graphs, self.said.getvalue()), ([GRAPH], ""))

    def test_files_of_every_kind_are_listed_and_none_is_an_error(self):
        entry = {"outputs": {"3": {"images": [{"filename": "b.mp4"}], "animated": [True]}, "2": {"text": ["x"], "audio": [{"filename": "a.flac"}]}}}
        self.assertEqual([f["filename"] for f in cq.files(entry)], ["a.flac", "b.mp4"])
        self.says("without making a file", cq.files, {"outputs": {"2": {"text": ["x"]}}})

    def test_a_post_without_an_answer_is_not_sent_twice(self):
        self.s.silent["post"] = 1
        self.assertEqual([cq.post(self.s.url, GRAPH, timeout=0.2, pause=0.02)], self.s.jobs)

    def test_a_post_the_server_never_took_is_sent_again(self):
        self.s.silent["post"], self.s.drops_first_post = 1, True
        self.assertEqual([cq.post(self.s.url, GRAPH, timeout=0.2, pause=0.02)], self.s.jobs)
        self.assertEqual(self.s.seen["post"], 2)

    def test_a_server_that_never_answers_ends_the_post(self):
        self.s.silent.update(post=99, queue=99)
        self.impatient()
        self.says("never answered", cq.post, self.s.url, GRAPH, patience=0.4, pause=0.02)

    def test_nobody_listening_is_said_at_once(self):
        self.s.close()
        self.says("no ComfyUI answers at", cq.post, self.s.url, GRAPH, patience=20)

    def test_a_refused_graph_carries_the_nodes_own_reason(self):
        self.s.refuse = {"error": {"message": "Prompt outputs failed validation"}, "node_errors": {
            "1": {"class_type": "UNETLoader", "errors": [{"message": "Value not in list", "details": "unet_name: 'x.safetensors'"}]}}}
        self.says("node 1 (UNETLoader): Value not in list unet_name: 'x.safetensors'", cq.post, self.s.url, GRAPH)

    def test_a_partly_refused_graph_is_an_error_unless_partial(self):
        self.s.node_errors = {"4": {"class_type": "LoraLoader", "errors": [{"message": "no such file", "details": ""}]}}
        self.says("part of the graph: node 4 (LoraLoader): no such file", cq.post, self.s.url, GRAPH)
        self.assertEqual(cq.post(self.s.url, GRAPH, partial=True), self.s.jobs[-1])
        self.assertIn("left out part of the graph", self.said.getvalue())

    def test_missed_polls_do_not_end_the_wait(self):
        self.s.silent["history"] = 2
        self.impatient()
        self.assertEqual(self.wait(), done())

    def test_time_behind_other_jobs_is_not_the_jobs_own(self):
        t0 = time.time()
        self.s.phase = lambda: "pending" if time.time() - t0 < 0.8 else "done"
        self.assertEqual(self.wait(timeout=0.4), done())

    def test_the_queue_can_count_or_have_its_own_limit(self):
        self.s.phase = "pending"
        self.says("was not done after", self.wait, timeout=0.2, queue_limit=0)
        self.says("still behind other jobs", self.wait, timeout=5, queue_limit=0.2)

    def test_each_job_in_a_row_gets_its_answer(self):
        self.s.jobs += ["one", "two", "three"]
        entries = [done("1.png"), failed(node_type="KSampler", exception_message="out of memory"), done("3.png")]
        self.s.entry = lambda n: entries[n]
        got = list(cq.wait_each(self.s.url, self.s.jobs, 5, poll=0.02))
        self.assertEqual([entry and cq.files(entry)[0]["filename"] for entry, _ in got], ["1.png", None, "3.png"])
        self.assertEqual([error and "out of memory" in str(error) for _, error in got], [None, True, None])

    def test_nobody_waits_behind_a_job_that_did_not_finish(self):
        self.s.jobs += ["one", "two", "three", "four"]
        self.s.entry = lambda n: done()
        self.s.phase = lambda: "done" if time.time() - t0 < 0.1 else "running"
        t0 = time.time()
        got = []
        for entry, error in cq.wait_each(self.s.url, self.s.jobs, 0.4, poll=0.02):
            got.append(entry or str(error))
            time.sleep(0.2)
        self.assertEqual(got[0], done())
        self.assertIn("job two was not done after", got[1])
        self.assertIn("job three is behind job two, which did not finish", got[2])
        self.assertIn("job four is behind job two, which did not finish", got[3])
        self.assertLess(time.time() - t0, 1.5)

    def test_a_long_queue_is_mentioned_now_and_then(self):
        t0 = time.time()
        self.s.phase = lambda: "pending" if time.time() - t0 < 1.2 else "done"
        self.wait(tell=0.4)
        self.assertIn(self.said.getvalue().count("behind other jobs for"), (1, 2, 3))

    def test_a_running_job_times_out(self):
        self.s.phase = "running"
        self.says("was not done after", self.wait, timeout=0.3)

    def test_a_failed_job_says_why_at_once(self):
        self.s.entry = failed(node_type="VAEDecode", exception_message="Allocation on device\n")
        self.says("VAEDecode: Allocation on device", self.wait, timeout=60)

    def test_an_interrupted_job_says_so(self):
        self.s.entry = failed("execution_interrupted", node_id="7")
        self.says("somebody interrupted it", self.wait)

    def test_a_job_the_server_forgot_is_said_early(self):
        self.s.phase = "gone"
        self.says("no longer has job", self.wait, timeout=60)

    def test_a_server_that_stopped_is_said_early(self):
        self.s.phase = lambda: threading.Thread(target=self.s.close).start() or "running"
        self.says("no longer has job", self.wait, timeout=60)

    def test_a_missed_upload_is_sent_again(self):
        self.s.silent["upload"] = 2
        self.assertEqual(cq.upload(self.s.url, "in.png", b"\r\n--\x00pixels", timeout=0.2, pause=0.02), "in.png")
        self.assertEqual((self.s.files["in.png"], self.s.seen["upload"]), (b"\r\n--\x00pixels", 3))
        self.assertEqual(cq.upload(self.s.url, "in.wav", b"x", "mine"), "mine/in.wav")

    def test_an_upload_to_nobody_is_said_at_once(self):
        self.s.close()
        self.says("no ComfyUI answers at", cq.upload, self.s.url, "in.png", b"x", pause=20)

    def test_a_missed_download_is_asked_again_and_a_missing_file_is_not(self):
        self.s.silent["view"] = 2
        self.assertEqual(cq.fetch(self.s.url, {"filename": "a.png"}, timeout=0.2, pause=0.02), b"PNG")
        self.says("did not hand it over", cq.fetch, self.s.url, {"filename": "b.png"}, pause=0.02)
        self.assertEqual(self.s.seen["view"], 4)


if __name__ == "__main__":
    unittest.main()
