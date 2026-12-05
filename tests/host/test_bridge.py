"""Host tests for tools/opencode_bridge.py mapping (no BLE, no network)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import opencode_bridge as bridge  # noqa: E402


def session(**overrides):
    base = {
        "id": "ses_dbdca2ec4ffeMT6DEE0QTcZOgz",
        "title": "Plan ESP32 status display",
        "activeType": "running",
        "outcome": "failed",
        "model": {"id": "deepseek-v4.1-flash-free", "providerID": "opencode"},
        "time": {"updated": 1796471538000, "busy": 1796471538000},
    }
    base.update(overrides)
    return base


class TestMapping(unittest.TestCase):
    def test_running_wins_over_failed_outcome(self):
        out = bridge.map_to_pulsescreen(session())
        self.assertEqual(out["state"], "running")

    def test_running_uses_activity(self):
        out = bridge.map_to_pulsescreen(session(), "shell: make test", True)
        self.assertEqual(out["state"], "running")
        self.assertEqual(out["doing"], "shell: make test")
        self.assertEqual(out["message"], "thinking...")

    def test_idle(self):
        out = bridge.map_to_pulsescreen(session(activeType="idle", outcome="succeeded"))
        self.assertEqual(out["state"], "idle")
        self.assertEqual(out["message"], "last: succeeded")

    def test_error(self):
        out = bridge.map_to_pulsescreen(session(activeType=None, outcome="failed"))
        self.assertEqual(out["state"], "error")
        self.assertEqual(out["message"], "failed")

    def test_waiting_without_session(self):
        out = bridge.map_to_pulsescreen(None)
        self.assertEqual(out["state"], "waiting")
        self.assertEqual(out["doing"], "No OpenCode session")

    def test_model_and_short_session(self):
        out = bridge.map_to_pulsescreen(session())
        self.assertEqual(out["model"], "opencode/deepseek-v4.1-flash-free")
        self.assertEqual(out["session"], "dbdca2ec")
        self.assertEqual(out["ts"], 1796471538)

    def test_strings_are_bounded(self):
        out = bridge.map_to_pulsescreen(session(title="x" * 1000), "y" * 1000)
        self.assertLessEqual(len(out["doing"]), 256)
        self.assertLessEqual(len(out["message"]), 256)


class TestDescribeActivity(unittest.TestCase):
    def _msg(self, *content):
        return {"type": "assistant", "content": list(content)}

    def test_shell_tool(self):
        msg = self._msg(
            {"type": "reasoning", "text": "thinking"},
            {"type": "tool", "name": "shell", "state": {"input": {"command": "make test"}}},
        )
        self.assertEqual(bridge.describe_activity(msg), "shell: make test")

    def test_edit_tool(self):
        msg = self._msg(
            {"type": "tool", "name": "edit", "state": {"input": {"path": "firmware/main.py"}}}
        )
        self.assertEqual(bridge.describe_activity(msg), "edit: firmware/main.py")

    def test_reasoning_fallback(self):
        msg = self._msg({"type": "reasoning", "text": "weighing options"})
        self.assertEqual(bridge.describe_activity(msg), "thinking: weighing options")

    def test_empty_reasoning_falls_through(self):
        msg = self._msg({"type": "reasoning", "text": ""})
        self.assertIsNone(bridge.describe_activity(msg))

    def test_empty(self):
        self.assertIsNone(bridge.describe_activity(None))
        self.assertIsNone(bridge.describe_activity(self._msg()))


if __name__ == "__main__":
    unittest.main()
