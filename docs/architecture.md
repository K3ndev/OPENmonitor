# Architecture (PulseScreen)

## Overview
- **Device:** ESP32-2432S028 (CYD), MicroPython.
- **Role:** BLE peripheral (GATT server) that receives OpenCode session status as
  JSON and renders it on a 320×240 ILI9341 TFT.

## Components (firmware)
- `main.py` — boot, init display/BLE, idle loop.
- `config.py` — pins, BLE identifiers, screen size, timings.
- `lib/ili9341.py` — vendored minimal ILI9341 driver (framebuf text, RGB565,
  scaled status text, rotation).
- `drivers/display.py` — display init and drawing adapter (headless fallback).
- `ui/theme.py` — palette + style rules (no dark blue, no rounded corners).
- `ui/widgets.py` — sharp rectangles, text, bars, BLE indicator.
- `ui/screens.py` — screen layouts for waiting/status states.
- `ui/renderer.py` — maps app state to UI rendering.
- `ble/ble_service.py` — BLE advertising + GATT server + chunked write handling.
- `ble/protocol.py` — JSON parsing/validation into internal status model.
- `app/state.py` — data store for the current frame.

## Components (host/tools)
- `tools/opencode_bridge.py` — **primary companion**: reads the OpenCode local
  HTTP API (basic auth), maps live session state/activity/model, and writes JSON
  over BLE. It waits for the CYD to advertise, reconnects automatically, and
  re-reads the API service file when OpenCode restarts.
- `tools/install_autostart.sh` + `tools/systemd/pulsescreen-bridge.service.in` —
  install the bridge as a systemd user service so it runs at login/boot.
- `tools/ble_sender_sim.py` — manual BLE sender for testing.
- `tools/status_poller.py` — loops a JSON file/command into BLE.
- `tools/opencode_status_adapter.py` — normalizes arbitrary JSON to the schema.
- `tools/deploy_cyd.sh` — deploys `firmware/` with `mpremote`.

## Data flow
1. OpenCode local HTTP API provides the active session + latest message.
2. `opencode_bridge.py` maps it to `{state, doing, model, session?, message?, ts?}`
   JSON and writes it to the PulseScreen BLE characteristic (20-byte chunks).
3. Firmware reassembles/parses the frame → updates app state → renderer redraws.
4. On disconnect the firmware shows WAITING and restarts advertising.
5. A systemd user service keeps the bridge running: it waits for `PulseScreen`
   to advertise, connects, and reconnects after a display reset or when the
   OpenCode API restarts with a new port/password.

## Connection ownership
The CYD is the BLE **peripheral**, so it cannot dial the host by itself.
"Auto-connect" is implemented on the host: the always-on bridge scans for the
advertising display and connects as soon as it appears. This is equivalent from
the user's point of view (power on the CYD → it starts updating) and avoids
requiring a GATT server on the Linux host.

## Notes
- Touch is not used in MVP.
- The BLE stack is IRQ-driven; `main.py` only services a small timeout in `step()`.
- Redraws happen on status change, so the UI does not flicker while idle.
