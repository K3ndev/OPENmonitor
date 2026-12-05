# Testing

## Principles
- “TEST EVERYTHING”: no feature is done without relevant host tests or a documented manual device test recorded in `tests/DEVICE_CHECKLIST.md` and referenced in `CONTEXT.md`.

## Host tests (CPython)
Location: `tests/host/`

Run:
```bash
cd /home/sadmin/Projects/OPENmonitor
python3 -m unittest discover -s tests/host -v
```

Covered:
- `test_protocol.py`: JSON parse/validate, missing required fields, bad JSON, unknown state.
- `test_bridge.py`: OpenCode API → PulseScreen mapping, activity extraction, truncation, re-reading `service.json` after an OpenCode restart, and stale-link/address-cache helpers.
- `test_ui_headless.py`: every screen layout renders without a display (log mode).

Expected: 28 tests, all passing, no hardware required.

## Auto-start service
```bash
systemctl --user status pulsescreen-bridge.service
journalctl --user -u pulsescreen-bridge.service -f
```
Install/remove with `tools/install_autostart.sh` and `--uninstall`. After a
display reset the service log should show a new `[ble] connected` line and
pushes should resume.

## Bridge dry run (no hardware)
```bash
python3 tools/opencode_bridge.py --dry-run --once
```
Prints the frame that would be written over BLE. Use it to verify the OpenCode
API mapping after changing `tools/opencode_bridge.py`.

## Device/manual tests
See `tests/DEVICE_CHECKLIST.md` for step-by-step procedures (flash, boot, BLE
discover/connect, send payloads, disconnect/reconnect).

## Tools
- `tools/opencode_bridge.py`: OpenCode local HTTP API → BLE (main companion).
- `tools/ble_sender_sim.py`: sends test JSON payloads to the device over BLE.
- `tools/status_poller.py`: pushes a JSON file/command over BLE in a loop.
- `tools/opencode_status_adapter.py`: normalizes arbitrary status JSON.
