"""Host tests for firmware.ble.protocol.parse_status (mirrored logic)."""
import json


# Mirror of firmware/ble/protocol.py logic for host testing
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


def test_valid_running():
    payload = json.dumps({
        "state": "running",
        "doing": "Editing file",
        "model": "gpt-4.1",
        "session": "s1",
    }).encode("utf-8")
    ok, data = parse_status(payload)
    assert ok is True
    assert data["state"] == "running"
    assert data["doing"] == "Editing file"
    assert data["model"] == "gpt-4.1"


def test_bad_json():
    ok, msg = parse_status(b"not json")
    assert ok is False
    assert msg == "bad payload"


def test_missing_required():
    payload = json.dumps({"state": "running", "doing": "x"}).encode("utf-8")
    ok, msg = parse_status(payload)
    assert ok is False
    assert msg == "incomplete status"
