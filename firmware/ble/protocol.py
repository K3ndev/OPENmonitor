"""Parse and validate incoming status JSON (scaffold)."""
import json


REQUIRED = ("state", "doing", "model")
ALLOWED_STATES = ("waiting", "idle", "running", "error", "disconnected")


def parse_status(payload: bytes):
    """Return (ok, data_or_error_message)."""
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
