"""AI styling pass (fw_ai.py) without a GPU: workflow builder, smoothing, no-host fallback, a fake ComfyUI.

Run: python -m unittest discover -s tests -v
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
import fw  # noqa: E402
import fw_ai  # noqa: E402
from test_comfy_queue import Server, done, failed  # noqa: E402


def echo(**settings):
    """A stand-in ComfyUI that hands every uploaded picture back unchanged."""
    s = Server(pages={"system_stats": {}}, **settings)
    s.entry = s.entry if "entry" in settings else lambda n: done(s.graphs[n]["4"]["inputs"]["image"], "10")
    return s


class Hosts:
    def __init__(self, value):
        self.value, self.old = value, None

    def __enter__(self):
        self.old = os.environ.get("FW_COMFY_HOSTS")
        os.environ["FW_COMFY_HOSTS"] = self.value

    def __exit__(self, *a):
        if self.old is None:
            os.environ.pop("FW_COMFY_HOSTS", None)
        else:
            os.environ["FW_COMFY_HOSTS"] = self.old


class TestAiPass(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        r = fw.load_recipe("julia-rabbit")
        r["size"]["w"], r["size"]["h"] = 64, 48
        r["params"]["max_iter"] = 100
        cls.recs = fw.loop_frames(fw.normalise(r), 4, phase=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_workflow_builder(self):
        g = fw_ai.build_workflow("in.png", prompt="p", seed=11, denoise=0.25)
        ks = g["8"]["inputs"]
        self.assertEqual((ks["seed"], ks["denoise"], ks["cfg"], ks["steps"]), (11, 0.25, 1.0, 9))
        self.assertEqual(g["4"]["inputs"]["image"], "in.png")
        self.assertEqual(g["5"]["inputs"]["pixels"], ["4", 0])
        self.assertEqual(ks["latent_image"], ["5", 0])
        self.assertEqual(g["2"]["inputs"]["type"], "lumina2")
        text = json.dumps(g).lower()
        self.assertNotIn("krea", text)
        self.assertNotIn("sam3", text)
        self.assertEqual(fw_ai.MODEL["licence"], "Apache-2.0")
        for bad in (0, 1.5):
            with self.assertRaises(ValueError):
                fw_ai.build_workflow("x.png", denoise=bad)

    def test_smoothing_keeps_geometry_and_cuts_flicker(self):
        rng = np.random.default_rng(0)
        exact = [np.full((8, 8, 3), 0.5)] * 12
        styled = [np.clip(e + rng.normal(0, 0.05, e.shape), 0, 1) for e in exact]
        same = fw_ai.smooth_residuals(exact, styled, alpha=1.0)
        self.assertTrue(all(np.allclose(a, b) for a, b in zip(same, styled)))
        sm = fw_ai.smooth_residuals(exact, styled, alpha=0.5)
        self.assertLess(fw_ai.flicker(sm), fw_ai.flicker(styled))
        const = [e + 0.1 for e in exact]
        self.assertTrue(all(np.allclose(a, c) for a, c in zip(fw_ai.smooth_residuals(exact, const), const)))

    def test_no_host_fallback(self):
        with Hosts(""):
            rp, notes = fw.write_video("loop", self.recs, {"fps": 4, "duration_s": 1}, self.dir / "nohost.mp4")
        rec = json.loads(rp.read_text(encoding="utf-8"))
        self.assertIsNone(rec["ai_pass"])
        self.assertIn("no ComfyUI host", " ".join(notes))
        self.assertFalse((self.dir / "nohost_ai.mp4").exists())
        self.assertTrue((self.dir / "nohost.mp4").exists())

    def render(self, name, server, **kw):
        self.addCleanup(server.close)
        with Hosts(server.url.split("//")[1]):
            return fw.write_video("loop", self.recs, {"fps": 4, "duration_s": 1}, self.dir / name, **kw)

    def test_fake_host_applies_pass(self):
        rp, notes = self.render("ai.mp4", echo())
        rec = json.loads(rp.read_text(encoding="utf-8"))
        ap = rec["ai_pass"]
        self.assertEqual(ap["status"], "applied")
        self.assertEqual((ap["model"], ap["licence"], ap["seed"], ap["denoise"]),
                         ("Z-Image Turbo", "Apache-2.0", fw_ai.DEFAULT_SEED, fw_ai.DEFAULT_DENOISE))
        self.assertTrue((self.dir / "ai.mp4").exists())
        self.assertTrue((self.dir / "ai_ai.mp4").exists())
        self.assertEqual(len(list((self.dir / "ai_frames").glob("*.png"))), 4)
        self.assertEqual(len(list((self.dir / "ai_ai_frames").glob("*.png"))), 4)
        side = json.loads((self.dir / "ai_ai.json").read_text(encoding="utf-8"))
        self.assertTrue(side["interpreted"])
        # echo server: styled == exact, so the residual is zero and flicker matches the exact frames
        self.assertAlmostEqual(ap["flicker"]["styled"], ap["flicker"]["exact"], delta=0.01)

    def test_cli_flags_parse_and_validate(self):
        ap = fw.argparse.ArgumentParser()
        fw._video_args(ap, "x.mp4")
        a = ap.parse_args(["seahorse", "--ai-prompt", "stained glass", "--ai-denoise", "0.45", "--ai-seed", "99"])
        self.assertEqual(fw_ai.kw_from(a), {"prompt": "stained glass", "denoise": 0.45, "seed": 99})
        d = ap.parse_args(["seahorse"])
        self.assertEqual(fw_ai.kw_from(d), {"prompt": fw_ai.DEFAULT_PROMPT, "denoise": 0.3, "seed": fw_ai.DEFAULT_SEED})
        for bad in ("0", "1.2"):
            with self.assertRaises(SystemExit):
                fw_ai.kw_from(ap.parse_args(["seahorse", "--ai-denoise", bad]))

    def test_flags_land_in_workflow_and_ai_recipe(self):
        srv = echo()
        self.render("fl.mp4", srv, ai_kw={"prompt": "stained glass", "denoise": 0.45, "seed": 99})
        graphs = srv.graphs
        self.assertEqual(len(graphs), 4)
        for g in graphs:
            self.assertEqual(g["6"]["inputs"]["text"], "stained glass")
            self.assertEqual((g["8"]["inputs"]["denoise"], g["8"]["inputs"]["seed"]), (0.45, 99))
        side = json.loads((self.dir / "fl_ai.json").read_text(encoding="utf-8"))
        ap = side["ai_pass"]
        self.assertEqual((ap["prompt"], ap["denoise"], ap["seed"]), ("stained glass", 0.45, 99))

    def test_audio_has_ai_flags(self):
        ap = fw.argparse.ArgumentParser()
        sub = ap.add_subparsers()
        import fw_audio
        fw_audio.register(sub)
        a = ap.parse_args(["audio", "song.wav", "--ai-denoise", "0.2", "--ai-seed", "5"])
        self.assertEqual(fw_ai.kw_from(a)["denoise"], 0.2)
        self.assertEqual(fw_ai.kw_from(a)["seed"], 5)

    def test_broken_host_keeps_exact(self):
        srv = echo(entry=failed(node_type="KSampler", exception_message="Allocation on device"))
        rp, notes = self.render("bad.mp4", srv)
        rec = json.loads(rp.read_text(encoding="utf-8"))
        self.assertEqual(rec["ai_pass"]["status"], "failed")
        self.assertIn("KSampler: Allocation on device", rec["ai_pass"]["error"])
        self.assertTrue((self.dir / "bad.mp4").exists())
        self.assertFalse((self.dir / "bad_ai.json").exists())


if __name__ == "__main__":
    unittest.main()
