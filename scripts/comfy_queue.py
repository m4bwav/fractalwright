"""comfy_queue.py: the round trip to a ComfyUI server (upload, queue, wait, fetch), also when the server is busy.
Standard library only, Python 3.9+.

    entry = run(base, graph, timeout=900, client="my-tool")
    pictures = [fetch(base, f) for f in files(entry)]      # every failure is a QueueError that says why

Shared by brandwright, fractalwright, logowright, musicwright, polywright and sfxwright. The file is the same in each of
them, and so is tests/test_comfy_queue.py: a change goes into all of them.

Each of these has cost a good render:
- A server that is loading a model can leave a request unanswered for minutes. A missed upload, poll or download is
  asked again. A missed POST is looked up by the id chosen here before it is sent again: no graph is queued twice.
- Time behind other people's jobs is not the job's own: the timeout runs from the moment the job starts.
- A job that failed is reported at once, in ComfyUI's words, and not as a timeout at the end.
- A server that stopped or was restarted no longer has the job. That is said within a minute, not at the end.
"""
import http.client
import json
import mimetypes
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

NO_ANSWER = (OSError, ValueError, http.client.HTTPException)  # refused, timed out, cut off, or not JSON


class QueueError(RuntimeError):
    """The job has no result; the text says why."""


class Unfinished(QueueError):
    """Nobody knows how the job ends: it ran out of time, or the server lost it. Jobs queued behind it wait as long."""


def refused(e):
    """True when nobody listens at the address, unlike a server that is too busy to answer."""
    return isinstance(getattr(e, "reason", e), ConnectionRefusedError)


def say(text):
    print("   " + text, file=sys.stderr, flush=True)


def answer(req, timeout):
    """The reply's bytes. An HTTP error is closed here, and what it said is kept as its text."""
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        with e:
            e.text = e.read().decode("utf-8", "replace")
        raise


def call(base, path, data=None, timeout=30):
    req = urllib.request.Request(base.rstrip("/") + path, data=None if data is None else json.dumps(data).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    return json.loads(answer(req, timeout).decode("utf-8"))


def place(base, pid):
    """'running', 'pending', 'done', or None when the server has no such job."""
    queue = call(base, "/queue")
    for name in ("running", "pending"):
        if any(len(job) > 1 and job[1] == pid for job in queue.get("queue_" + name, [])):
            return name
    return "done" if pid in call(base, "/history/" + pid) else None


def reasons(reply):
    """ComfyUI's explanation of a refused graph: the error, then each node's own."""
    try:
        reply = reply if isinstance(reply, dict) else json.loads(reply)
        top = reply.get("error") or {}
        out = [top.get("message", "") if isinstance(top, dict) else str(top)]
        for node, info in (reply.get("node_errors") or {}).items():
            for e in info.get("errors", []):
                out.append("node %s (%s): %s %s" % (node, info.get("class_type", "?"), e.get("message", ""), e.get("details", "")))
        return "; ".join(x.strip() for x in out if x.strip())[:1500]
    except (ValueError, AttributeError):
        return str(reply)[:1500]


def post(base, graph, client="comfy-queue", partial=False, timeout=60, patience=1800, pause=5):
    """Queue the graph and return its id. partial: when the server refuses some outputs, run the others."""
    pid, t0 = str(uuid.uuid4()), time.time()
    while True:
        try:
            got = call(base, "/prompt", {"prompt": graph, "client_id": client, "prompt_id": pid}, timeout)
            if got.get("node_errors"):
                if not partial:
                    raise QueueError("ComfyUI refused part of the graph: " + reasons(got))
                say("ComfyUI left out part of the graph: " + reasons(got))
            return got.get("prompt_id", pid)
        except urllib.error.HTTPError as e:
            raise QueueError("ComfyUI refused the graph (HTTP %d): %s" % (e.code, reasons(e.text)))
        except NO_ANSWER as e:
            if refused(e):
                raise QueueError("no ComfyUI answers at %s" % base)
            why = getattr(e, "reason", e)
        say("ComfyUI has not answered for %d s; looking for the job before sending it again" % (time.time() - t0))
        while True:
            if time.time() - t0 > patience:
                raise QueueError("ComfyUI at %s took the graph for %d s and never answered (%s)" % (base, time.time() - t0, why))
            try:
                if place(base, pid):
                    return pid
                break
            except NO_ANSWER:
                time.sleep(pause)


def failure(entry):
    """What went wrong in a finished job, or None."""
    status = entry.get("status") or {}
    if status.get("status_str") != "error":
        return None
    for name, info in (m for m in status.get("messages", []) if len(m) > 1):
        if name == "execution_error":
            return "%s: %s" % (info.get("node_type", "a node"), str(info.get("exception_message", "")).strip()[:800])
        if name == "execution_interrupted":
            return "somebody interrupted it"
    return "no reason given"


def wait(base, pid, timeout, queue_limit=12 * 3600, poll=2.0, every=15.0, tell=60.0):
    """The finished job's history entry. timeout: seconds from the job's start. queue_limit: seconds behind other jobs;
    0 counts the queue as part of the timeout."""
    began = t0 = told = time.time()
    asked = missing = 0
    while True:
        entry, where = None, "unknown"
        try:
            entry = call(base, "/history/" + pid).get(pid)
            if not entry and time.time() - asked >= every:
                asked = time.time()
                where = place(base, pid)
        except NO_ANSWER as e:
            if refused(e) and time.time() - asked >= every:
                asked, where = time.time(), None
        now = time.time()
        if entry:
            if failure(entry):
                raise QueueError("ComfyUI stopped job %s: %s" % (pid, failure(entry)))
            return entry
        if where == "pending" and queue_limit:
            t0 = now
            if now - began > queue_limit:
                raise Unfinished("job %s is still behind other jobs after %d s; it stays queued" % (pid, now - began))
            if now - told >= tell:
                told = now
                say("behind other jobs for %d s" % (now - began))
        if where != "unknown":
            missing = missing + 1 if where is None else 0
            if missing >= 3:
                raise Unfinished("ComfyUI no longer has job %s: it stopped, was restarted, or its history was cleared" % pid)
        if now - t0 > timeout:
            raise Unfinished("job %s was not done after %d s; it may still finish" % (pid, now - t0))
        time.sleep(poll)


def wait_each(base, pids, timeout, **limits):
    """For jobs queued in a row, as soon as it is known: (history entry, None), or (None, the QueueError). timeout is for
    each job, from its own start. A failed job does not end the wait for the next one; an unfinished job does."""
    stuck = None
    for pid in pids:
        entry = error = None
        try:
            if stuck:
                raise Unfinished("job %s is behind job %s, which did not finish" % (pid, stuck))
            entry = wait(base, pid, timeout, **limits)
        except QueueError as e:
            error = e
            if isinstance(e, Unfinished):
                stuck = stuck or pid
        yield entry, error


def run(base, graph, timeout, client="comfy-queue", partial=False, **limits):
    """Queue the graph and return its finished history entry."""
    return wait(base, post(base, graph, client, partial), timeout, **limits)


def files(entry):
    """Every file of a finished job, by node: a {"filename", "subfolder", "type"} each."""
    found = [f for _, out in sorted(entry.get("outputs", {}).items()) for kind in out.values() if isinstance(kind, list)
             for f in kind if isinstance(f, dict) and f.get("filename")]
    if not found:
        raise QueueError("ComfyUI finished the job without making a file")
    return found


def again(req, what, base, timeout, tries, pause):
    """The reply's bytes, asked for until the server answers: only for a request that does no harm when repeated."""
    for n in range(1, tries + 1):
        try:
            return answer(req, timeout)
        except NO_ANSWER as e:
            if refused(e):
                raise QueueError("%s: no ComfyUI answers at %s" % (what, base))
            if n == tries or isinstance(e, urllib.error.HTTPError) and e.code < 500:
                raise QueueError("%s: %s" % (what, e))
            time.sleep(pause)


def upload(base, name, data, folder="", timeout=120, tries=5, pause=5):
    """Put a picture or sound in the server's input folder, or a folder in it; returns its name for a loader node."""
    edge = uuid.uuid4().hex
    part = "--%s\r\nContent-Disposition: form-data; name=\"%s\"%s\r\n\r\n"
    kind = mimetypes.guess_type(name)[0] or "application/octet-stream"
    head = "".join(part % (edge, k, "") + v + "\r\n" for k, v in (("overwrite", "true"), ("subfolder", folder)))
    head += part % (edge, "image", "; filename=\"%s\"\r\nContent-Type: %s" % (name, kind))
    req = urllib.request.Request(base.rstrip("/") + "/upload/image",
                                 data=head.encode("utf-8") + data + ("\r\n--%s--\r\n" % edge).encode("ascii"),
                                 headers={"Content-Type": "multipart/form-data; boundary=" + edge})
    got = json.loads(again(req, "ComfyUI did not take %s" % name, base, timeout, tries, pause).decode("utf-8"))
    return "/".join(x for x in (got.get("subfolder"), got["name"]) if x)


def fetch(base, file, timeout=120, tries=5, pause=5):
    """The bytes of one of files(entry)."""
    query = urllib.parse.urlencode({k: file.get(k) or d for k, d in (("filename", ""), ("subfolder", ""), ("type", "output"))})
    return again(base.rstrip("/") + "/view?" + query, "ComfyUI made %s but did not hand it over" % file.get("filename"),
                 base, timeout, tries, pause)
