# Tools (host)

## Files
- `ble_sender_sim.py` — Scan for/connect to PulseScreen over BLE and write JSON status payloads (uses `bleak`).
- `opencode_status_adapter.py` — Produce normalized PulseScreen JSON from file/json/cmd (and reserved `--api-base`).

## Setup
```bash
cd /home/sadmin/Projects/OPENmonitor
python -m venv .venv
source .venv/bin/activate
pip install bleak
```

## Examples
```bash
# Adapter: normalize from example file
python tools/opencode_status_adapter.py --from-file examples/status_running.json --pretty

# Sender: scan for device
python tools/ble_sender_sim.py --scan

# Sender: send file payload to a known address (replace XX...)
python tools/ble_sender_sim.py --address XX:XX:XX:XX:XX:XX --from-file examples/status_running.json
```

## Notes
- Primary intended source is OpenCode **local HTTP API**; see `docs/protocol.md`. If direct HTTP is awkward in your version, use `--cmd` to wrap `opencode api ...` output into normalized JSON.
- Until BLE firmware is ready, you can still validate adapter output and JSON schema via `examples/*.json`.