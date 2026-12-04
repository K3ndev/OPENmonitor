# CONTEXT — PulseScreen (working name)

## Current goal / status
- **Goal:** Build a MicroPython program for **ESP32-2432S028 (Cheap Yellow Display / CYD)** that displays the **current OpenCode session status** on screen over a **Bluetooth (BLE)** connection.
- **Status:** Planning approved by user (this file is the living context). Implementation not started beyond scaffold (branch `chore/scaffold-pulsescreen`).

## Decisions made (dated)
- **2026-12-04:** Project name proposed as **PulseScreen** (final name to be confirmed by user later if desired).
- **2026-12-04:** UI rules (hard): **NO dark blue themes**; **NO rounded corners**. Sharp rectangles only; palette light/neutral/warm bases with high-contrast text and accents (green/amber/red/teal/charcoal/orange) — never dark/navy/indigo as theme base.
- **2026-12-04:** On-screen must show (primary): **Status/State**, **What it’s currently doing** (`doing`), **Model name** (`model`). Also recommended: `Session`, `Last update`, short `message`/error.
- **2026-12-04:** Hardware baseline (CYD ESP32-2432S028R-class, to verify on device): TFT ILI9341 over HSPI (MISO=12, MOSI=13, SCK=14, CS=15, DC=2, RST configurable/-1, BL=21), Touch XPT2046 over VSPI (IRQ=36, MOSI=32, MISO=39, CLK=25, CS=33). See `docs/hardware-cyd.md`.
- **2026-12-04:** BLE: ESP32 acts as **BLE peripheral (GATT server)** named **PulseScreen** (draft). Host/companion writes UTF-8 JSON status to a status characteristic (details in `docs/protocol.md`).
- **2026-12-04:** Companion/sender lives in this repo under `tools/`. **Primary status source:** OpenCode **local HTTP API** (user directive). Adapter now supports `--from-file`, `--json`, `--cmd` (to wrap `opencode api ...` or custom scripts), and `--api-base` reserved (TODO). Example payloads in `examples/`.
- **2026-12-04:** Git workflow: feature branches off `main`; small focused commits; I (lead) review and may request changes before merge. Subagents (if used) must update this file and docs before marking ready.

## Assumptions
- MicroPython on ESP32 with BLE support (version to be recorded in `docs/hardware-cyd.md` / `README.md`).
- Display is 320×240. Touch not required for MVP.
- Sender is a companion tool (Python) using a BLE central library (e.g. `bleak`) plus an OpenCode status fetcher via local HTTP API.
- “What it’s currently doing” is mapped from available OpenCode API fields into `doing` (string). Exact mapping TBD after API inspection.

## Open questions / blockers
- Confirm final product name (**PulseScreen** vs another).
- OpenCode local HTTP API: base URL, auth (if any), endpoints that expose current session/status, fields for state/doing/model/session. **Action:** inspect local OpenCode runtime/docs and record in `docs/protocol.md` and `tools/README.md`.
- Exact BLE UUIDs (service/characteristic) — draft now, finalize in `docs/protocol.md`.
- CYD board revision specifics (some variants differ). Validate pins on hardware.
- MicroPython ILI9341 driver choice (library/file to vendor under `firmware/lib/` or approach). Document in `docs/hardware-cyd.md`.

## Work log index
- `chore/scaffold-pulsescreen`: scaffold + tools + examples + host tests (`ab6e181` etc.)
- `feat/autonomous-impl` (current): added `tools/status_poller.py`, `tools/make_status_from_env.py`; implemented MicroPython firmware stubs toward runnable flow (`drivers/display.py`, `ui/*`, `ble/ble_service.py`, `main.py`) with best-effort ILI9341 + BLE GATT; compiled key firmware modules on host.

## Next steps
1. Finalize BLE UUIDs/name if desired; verify pins on real CYD hardware and adjust `firmware/config.py`.
2. Provide OpenCode local HTTP API mapping or a `--cmd` producer; use `tools/status_poller.py` to push to device.
3. Vendor/configure a known-good MicroPython ILI9341 driver for your CYD board (driver import in `drivers/display.py` may need tweaking).
4. Flash firmware to ESP32, run `tools/ble_sender_sim.py --scan` / send test payloads, validate `tests/DEVICE_CHECKLIST.md`.
5. Add more host tests (state transitions) and document flash/deploy commands in `docs/hardware-cyd.md`.