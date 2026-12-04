# Tools (host)

## Files (planned)
- `ble_sender_sim.py` — Connect to the PulseScreen BLE device and write JSON status payloads (for testing).
- `opencode_status_adapter.py` — Fetch status from OpenCode **local HTTP API** (primary) and/or fallback sources, output normalized JSON.

## Setup (planned)
```bash
cd /home/sadmin/Projects/OPENmonitor
python -m venv .venv
source .venv/bin/activate
pip install bleak
```

## Notes
- The adapter must target OpenCode **local HTTP API** per project decision. Endpoints and field mapping will be documented in `docs/protocol.md` once discovered.
- Until the API is wired, use file/manual mode for testing:
  - write a JSON file matching `docs/protocol.md`, then send it with the simulator (once implemented).