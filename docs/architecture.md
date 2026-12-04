# Architecture (PulseScreen)

## Overview
- **Device:** ESP32-2432S028 (CYD), MicroPython.
- **Role:** BLE peripheral (GATT server) that receives OpenCode session status as JSON and renders it on a 320×240 ILI9341 TFT.

## Components (firmware)
- `main.py` — boot, init display/BLE/app loop.
- `config.py` — pins, BLE identifiers, theme constants, timings.
- `drivers/display.py` — display init and drawing primitives/wrapper.
- `ui/theme.py` — palette + style rules (no dark blue, no rounded corners).
- `ui/widgets.py` — sharp rectangles, text, badges.
- `ui/screens.py` — screen layouts for states.
- `ui/renderer.py` — maps app state/model to UI rendering.
- `ble/ble_service.py` — BLE advertising + GATT server + write handling.
- `ble/protocol.py` — JSON parsing/validation into internal status model.
- `app/state.py` — state machine and data store.

## Components (host/tools)
- `tools/ble_sender_sim.py` — manual BLE sender for testing (writes JSON to device).
- `tools/opencode_status_adapter.py` — fetches status from OpenCode **local HTTP API** (primary) with fallbacks (file/manual) and emits normalized JSON for the sender.

## Data flow
1. OpenCode (or fallback source) provides status → adapter normalizes to `{state, doing, model, session?, message?, ts?}` JSON.
2. Sender writes JSON to PulseScreen BLE characteristic.
3. Firmware parses/validates → updates app state → renderer updates screen.

## Notes
- Touch is not used in MVP.
- Keep BLE and UI updates non-blocking where practical (simple loop + redraw on change).