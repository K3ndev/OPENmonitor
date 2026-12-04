# Testing

## Principles
- “TEST EVERYTHING”: no feature is done without relevant host tests or a documented manual device test recorded in `tests/DEVICE_CHECKLIST.md` and referenced in `CONTEXT.md`.

## Host tests (CPython)
Location: `tests/host/`

Run (once tests exist):
```bash
cd /home/sadmin/Projects/OPENmonitor
python -m pytest tests/host -v
```

Planned tests:
- `test_protocol.py`: JSON parse/validate, missing required fields, unknown fields ignored, bad JSON.
- `test_state_machine.py`: state transitions, disconnect handling, redraw/rate-limit logic (as applicable).

## Device/manual tests
- See `tests/DEVICE_CHECKLIST.md` for step-by-step procedures (flash, boot, BLE discover/connect, send payloads, disconnect/reconnect, “Test the ESP32 connection” section).

## Tools
- `tools/ble_sender_sim.py`: sends test JSON payloads to the device over BLE.
- `tools/opencode_status_adapter.py`: produces normalized JSON from OpenCode local HTTP API or file fallback.