# Tools (host)

## Files
- `opencode_bridge.py` — **main companion**: reads the OpenCode local HTTP API
  and pushes live status frames to PulseScreen over BLE (`bleak`).
- `ble_sender_sim.py` — scan/connect and write JSON status payloads manually
  (testing).
- `demo_show.py` — cycle the CYD through every UI state (WAITING/RUNNING/IDLE/
  ERROR) so you can watch the screen react.
- `status_poller.py` — push a JSON file or command output over BLE in a loop.
- `opencode_status_adapter.py` — normalize arbitrary status JSON
  (file/json/cmd) into the PulseScreen schema.
- `make_status_from_env.py` — generate a demo frame from environment values.
- `deploy_cyd.sh` — copy `firmware/` to a MicroPython CYD with `mpremote`.

## Setup
```bash
cd /home/sadmin/Projects/OPENmonitor
python3 -m venv .venv
source .venv/bin/activate
pip install bleak
```

## Examples
```bash
# Live bridge: scan for PulseScreen and run forever
python3 tools/opencode_bridge.py

# Print the mapped frame without BLE (no device needed)
python3 tools/opencode_bridge.py --dry-run --once

# Adapter: normalize from example file
python3 tools/opencode_status_adapter.py --from-file examples/status_running.json --pretty

# Sender: scan for device
python3 tools/ble_sender_sim.py --scan

# Watch the screen cycle through every state (2 cycles, ~25s)
python3 tools/demo_show.py --cycles 2

# Sender: send file payload to a known address (replace XX...)
python3 tools/ble_sender_sim.py --address XX:XX:XX:XX:XX:XX --from-file examples/status_running.json
```

## Notes
- Source of truth is the OpenCode **local HTTP API**; see `docs/protocol.md` for
  the confirmed endpoints and field mapping.
- All BLE writers chunk payloads at 20 bytes; the firmware reassembles them.
- Until the CYD is connected, use `--dry-run` to validate API mapping.
