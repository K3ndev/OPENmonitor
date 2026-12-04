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

## Quick start (once implemented)
1. Flash MicroPython to ESP32 and copy `firmware/` contents to the device (details in `docs/hardware-cyd.md`).
2. Power the CYD; it will advertise BLE as **PulseScreen** (name draft) and show WAITING screen.
3. Run a companion sender from `tools/` that reads OpenCode status via **local HTTP API** (preferred) or from a JSON file and writes it to the device over BLE.

## Documentation
- `CONTEXT.md` — living project context (decisions, open questions, work log)
- `docs/hardware-cyd.md` — pins, flashing, MicroPython notes
- `docs/protocol.md` — BLE + JSON status schema + adapter contract
- `docs/ui-design.md` — layout and strict theme rules
- `docs/testing.md` — host tests and device checklist pointers

## License
MIT (see `LICENSE`).