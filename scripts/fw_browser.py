"""One page in a headless browser: the part that the explorer, the 3D page and the deep page share.

Standard library; Playwright is imported when a page starts.
"""
import contextlib
import tempfile
from pathlib import Path

BROWSER_ARGS = ["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"]


class Headless:
    """System Edge (or Chrome) through Playwright with one page loaded; reuse it for many renders. The page answers on
    window.<api>. A start that fails closes what it opened: a Playwright left running makes every later start in the
    process fail as well, and with another reason ("inside the asyncio loop")."""

    WAIT_S = 60  # compiling a shader took 20 s on a busy GPU

    def __init__(self, what, html, api, fragment=""):
        from playwright.sync_api import sync_playwright
        self.b = self.tmp = None
        errors = []
        self.pw = sync_playwright().start()
        try:
            for ch in ("msedge", "chrome"):
                try:
                    self.b = self.pw.chromium.launch(channel=ch, headless=True, args=BROWSER_ARGS)
                    self.channel = ch
                    break
                except Exception as e:  # noqa: BLE001
                    errors.append(str(e))
            else:
                raise RuntimeError("no msedge or chrome channel: " + errors[-1])
            errors.clear()
            self.tmp = tempfile.TemporaryDirectory()
            p = Path(self.tmp.name) / "page.html"
            p.write_text(html, encoding="utf-8")
            self.page = self.b.new_page()
            self.page.on("pageerror", lambda e: errors.append(str(e)))
            self.page.goto(p.as_uri() + fragment)
            self.page.wait_for_function(f"window.{api} !== undefined", timeout=self.WAIT_S * 1000)
            self.renderer = self.page.evaluate(f"{api}.renderer()")
        except Exception as e:
            with contextlib.suppress(Exception):  # the first reason is the one to show
                self.close()
            if not self.b:
                raise
            raise RuntimeError(f"the {what} page did not start: " + ("; ".join(errors) or str(e))[:400]) from e

    def close(self):
        try:
            if self.b:
                self.b.close()
        finally:
            self.pw.stop()
            if self.tmp:
                self.tmp.cleanup()
