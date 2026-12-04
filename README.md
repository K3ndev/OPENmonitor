# PulseScreen

PulseScreen is a MicroPython app for the **ESP32-2432S028 (Cheap Yellow Display / CYD)** that shows the **current OpenCode session status** on a 320×240 TFT over **Bluetooth (BLE)**.

> Status: **early scaffold** (in progress). See `CONTEXT.md` for current state and decisions.

## What it shows (MVP)
- **Status / State** (e.g. WAITING, CONNECTED, RUNNING, IDLE, ERROR)
- **What it’s currently doing** (`doing`)
- **Model name** (`model`)
- Plus: session, last update time, short message/error when available

## Hard UI rules
- **No dark blue themes.** Palette uses light/neutral/warm backgrounds with high-contrast text; accents allowed: green, amber, red, teal (non-dark-blue), charcoal, orange.
- **No rounded corners.** All UI uses sharp rectangles and straight lines.

## Repo layout (planned)
- `firmware/` — MicroPython firmware flashed to the CYD
- `tools/` — host companion tools (BLE sender, OpenCode status adapter)
- `docs/` — architecture, protocol, hardware, UI, testing docs
- `tests/host/` — CPython host tests (protocol/state)

## Quick start (current tools-ready parts)
1. **Host tests (CPython):** `python3 -m unittest tests/host/test_protocol.py`
2. **Generate/normalize status JSON:** `python3 tools/opencode_status_adapter.py --from-file examples/status_running.json --pretty` (see `tools/README.md`)
3. **BLE sender (needs `bleak`, device firmware running):**
   - `python3 tools/ble_sender_sim.py --scan`
   - `python3 tools/ble_sender_sim.py --address <MAC> --from-file examples/status_running.json`
4. **Auto-push loop:** `python3 tools/status_poller.py --address <MAC> --from-file /tmp/status.json --interval 2`
5. **Firmware:** copy `firmware/` to the CYD (MicroPython) and run `main.py` (display/driver may need a compatible ILI9341 library on-device; see `docs/hardware-cyd.md` and `firmware/drivers/display.py` notes).

## Documentation
- `CONTEXT.md` — living project context (decisions, open questions, work log)
- `docs/hardware-cyd.md` — pins, flashing, MicroPython notes
- `docs/protocol.md` — BLE + JSON status schema + adapter contract
- `docs/ui-design.md` — layout and strict theme rules
- `docs/testing.md` — host tests and device checklist pointers

## License
MIT (see `LICENSE`).