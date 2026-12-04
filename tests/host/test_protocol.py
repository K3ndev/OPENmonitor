"""Host tests for firmware.ble.protocol.parse_status (mirrored logic)."""
import json
import unittest


REQUIRED = ("state", "doing", "model")
ALLOWED_STATES = ("waiting", "idle", "running", "error", "disconnected")


def parse_status(payload: bytes):
    try:
        text = payload.decode("utf-8")
        obj = json.loads(text)
    except Exception:
        return False, "bad payload"
    if not isinstance(obj, dict):
        return False, "bad payload"
    for k in REQUIRED:
        if k not in obj:
            return False, "incomplete status"
    state = str(obj.get("state", "error")).lower()
    if state not in ALLOWED_STATES:
        state = "error"
    data = {
        "state": state,
        "doing": str(obj.get("doing", ""))[:256],
        "model": str(obj.get("model", ""))[:128],
        "session": str(obj.get("session", ""))[:128],
        "message": str(obj.get("message", ""))[:256],
        "ts": obj.get("ts"),
    }
    return True, data


class TestProtocol(unittest.TestCase):
    def test_valid_running(self):
        payload = json.dumps({
            "state": "running",
            "doing": "Editing file",
            "model": "gpt-4.1",
            "session": "s1",
        }).encode("utf-8")
        ok, data = parse_status(payload)
        self.assertTrue(ok)
        self.assertEqual(data["state"], "running")
        self.assertEqual(data["doing"], "Editing file")
        self.assertEqual(data["model"], "gpt-4.1")

    def test_bad_json(self):
        ok, msg = parse_status(b"not json")
        self.assertFalse(ok)
        self.assertEqual(msg, "bad payload")

    def test_missing_required(self):
        payload = json.dumps({"state": "running", "doing": "x"}).encode("utf-8")
        ok, msg = parse_status(payload)
        self.assertFalse(ok)
        self.assertEqual(msg, "incomplete status")

    def test_invalid_state_normalized(self):
        payload = json.dumps({
            "state": "weird",
            "doing": "x",
            "model": "m",
        }).encode("utf-8")
        ok, data = parse_status(payload)
        self.assertTrue(ok)
        self.assertEqual(data["state"], "error")


if __name__ == "__main__":
    unittest.main()
