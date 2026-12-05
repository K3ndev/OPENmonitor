"""Headless smoke tests for the firmware UI renderer.

The display adapter falls back to log mode when no ILI9341 is present, so we
can exercise every screen layout on the host without hardware.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "firmware"))

import ui.renderer as renderer  # noqa: E402


class TestRendererHeadless(unittest.TestCase):
    def setUp(self):
        renderer._state_obj = None

    def _apply(self, **frame):
        frame.setdefault("doing", "Editing firmware/main.py")
        frame.setdefault("model", "opencode/deepseek-v4.1-flash-free")
        renderer.apply_status(frame)
        return renderer.get_state()

    def test_waiting_screen(self):
        st = self._apply(state="waiting", message="Waiting for adapter")
        self.assertEqual(st.state, "waiting")

    def test_running_screen(self):
        st = self._apply(state="running", session="dbdca2ec", message="thinking...")
        self.assertEqual(st.state, "running")
        self.assertEqual(st.session, "dbdca2ec")

    def test_idle_screen(self):
        self.assertEqual(self._apply(state="idle").state, "idle")

    def test_error_screen(self):
        self.assertEqual(self._apply(state="error", message="bad payload").state, "error")

    def test_disconnected_uses_waiting_layout(self):
        self.assertEqual(self._apply(state="disconnected").state, "disconnected")

    def test_unknown_fields_ignored(self):
        st = self._apply(state="running", extra="ignored")
        self.assertFalse(hasattr(st, "extra"))

    def test_apply_status_without_redraw(self):
        renderer.apply_status(
            {"state": "running", "doing": "quiet update", "model": "m"},
            redraw=False,
        )
        st = renderer.get_state()
        self.assertEqual(st.state, "running")
        self.assertEqual(st.doing, "quiet update")


if __name__ == "__main__":
    unittest.main()
