"""Host tests for tools/opencode_bridge.py mapping (no BLE, no network)."""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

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


class TestServiceAuth(unittest.TestCase):
    def test_defaults_when_service_file_missing(self):
        with tempfile.TemporaryDirectory() as d:
            api = bridge.OpenCodeAPI(Path(d) / "missing.json")
            api.refresh()
            self.assertEqual(api.url, bridge.DEFAULT_OPENCODE)
            self.assertIsNone(api.password)

    def test_picks_up_restarted_service(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "service.json"
            path.write_text(
                json.dumps({"url": "http://127.0.0.1:1111", "password": "one"}),
                encoding="utf-8",
            )
            api = bridge.OpenCodeAPI(path)
            api.refresh()
            self.assertEqual(api.url, "http://127.0.0.1:1111")
            self.assertEqual(api.password, "one")

            # OpenCode restarted: new port and password, same file path.
            path.write_text(
                json.dumps({"url": "http://127.0.0.1:2222", "password": "two"}),
                encoding="utf-8",
            )
            future = time.time() + 5
            os.utime(path, (future, future))
            api.refresh()
            self.assertEqual(api.url, "http://127.0.0.1:2222")
            self.assertEqual(api.password, "two")


class TestStaleLink(unittest.TestCase):
    def test_parses_bluetoothctl_devices(self):
        fake = mock.Mock(
            returncode=0,
            stdout=(
                "Device 78:1C:3C:E1:2A:DE PulseScreen\n"
                "Device AA:BB:CC:DD:EE:FF Some Speaker\n"
            ),
            stderr="",
        )
        with mock.patch.object(bridge, "_bluetoothctl", return_value=fake):
            self.assertEqual(
                bridge.known_addresses("pulsescreen"), ["78:1C:3C:E1:2A:DE"]
            )

    def test_no_bluetoothctl(self):
        with mock.patch.object(bridge, "_bluetoothctl", return_value=None):
            self.assertEqual(bridge.known_addresses("pulsescreen"), [])

    def test_cached_address_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            address_file = Path(d) / "last_address"
            with mock.patch.object(bridge, "CACHE_DIR", Path(d)), mock.patch.object(
                bridge, "ADDRESS_FILE", address_file
            ):
                self.assertIsNone(bridge.load_cached_address())
                bridge.save_cached_address("AA:BB:CC:DD:EE:FF")
                self.assertEqual(
                    bridge.load_cached_address(), "AA:BB:CC:DD:EE:FF"
                )


if __name__ == "__main__":
    unittest.main()
