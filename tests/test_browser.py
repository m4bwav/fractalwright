"""fw_browser.py: a page that does not start says why and does not break the next one."""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from fw_browser import Headless  # noqa: E402

GOOD = "<script>window.fwtest = {renderer: () => 'a renderer'}</script>"


def start(html):
    b = Headless("test", html, "fwtest")
    b.close()
    return b.renderer


class Start(unittest.TestCase):
    def setUp(self):
        try:
            start(GOOD)
        except (ImportError, RuntimeError) as e:
            self.skipTest(f"no Playwright + Edge/Chrome: {e}")

    def test_a_failed_start_says_why_and_leaves_nothing_running(self):
        with mock.patch.object(Headless, "WAIT_S", 1):
            for html, why in (("<script>throw new Error('bad shader')</script>", "bad shader"), ("<p>no script</p>", "Timeout")):
                with self.assertRaisesRegex(RuntimeError, "the test page did not start: .*" + why):
                    start(html)
                self.assertEqual(start(GOOD), "a renderer")


if __name__ == "__main__":
    unittest.main()
