# CONTEXT — PulseScreen

## Current goal / status
- **Goal:** MicroPython app for the **ESP32-2432S028 (Cheap Yellow Display / CYD)** that shows the **current OpenCode session status** on its 320×240 TFT over **Bluetooth LE**.
- **Status:** **Hardware-validated on the CYD** at `/dev/ttyUSB0` (2026-12-05): display boots, BLE advertises as `PulseScreen`, host bridge pushes live OpenCode state, and the device recovers after reset/reconnect. WiFi experiment reverted (see decisions).

## Decisions made (dated)
- **2026-12-04:** Project name **PulseScreen**.
- **2026-12-04:** UI rules (hard): **NO dark blue themes**; **NO rounded corners**. Sharp rectangles only; warm off-white base, charcoal text, muted gray labels, non-dark-blue accents (green/amber/red/gray).
- **2026-12-04:** On-screen primary fields: **State**, **doing** (what it’s currently doing), **model**. Also session, message, last update.
- **2026-12-04:** Hardware baseline (verified on the unit): CYD ESP32-2432S028R, TFT ILI9341 over HSPI (MISO=12, MOSI=13, SCK=14, CS=15, DC=2, RST=-1 software reset, BL=21), rotation 1 → 320×240 landscape. Touch XPT2046 pins documented but unused.
- **2026-12-04:** BLE: ESP32 = **BLE peripheral (GATT server)**, name `PulseScreen`, service `6E400001-…`, writable status characteristic `6E400002-…`; host writes UTF-8 JSON.
- **2026-12-04:** Companion/sender lives in this repo under `tools/`. **Source of truth:** OpenCode **local HTTP API** (basic auth from `~/.local/state/opencode/service.json`). Transport to the device is **BLE**.
- **2026-12-05:** **WiFi/HTTP experiment reverted** (user directive: “WiFi was bad”). Removed `firmware/net/`, WiFi secrets, HTTP poller/demo. **Kept the screen driver work**: vendored `firmware/lib/ili9341.py`, `drivers/display.py`, `ui/widgets.py`/`ui/screens.py` improvements (text backgrounds, scaled status line).
- **2026-12-05:** Implemented `tools/opencode_bridge.py` for BLE using the discovered OpenCode API:
  - `GET /api/session/active` → `{"data": {sid: {"type": "running"|...}}}`
  - `GET /api/session/{sid}` → detail (title, model, outcome, time)
  - `GET /api/session/{sid}/message?limit=1` → latest message (tool/reasoning) for the `doing` line
  - Basic auth: user `opencode`, password from `service.json`.
- **2026-12-05:** Git workflow: feature branches; small focused commits; review before merge.
- **2026-12-05:** Finalized docs: `docs/protocol.md` now records the confirmed OpenCode endpoints, basic-auth flow, and field mapping. Added `tests/host/test_bridge.py` (mapping/activity) and `tests/host/test_ui_headless.py` (all screens render in log mode). BLE senders now chunk at 20 bytes; firmware reassembles. Vendored driver waits 120 ms after software reset.
- **2026-12-05:** Hardware validation on the connected CYD:
  - Boot log: `[display] ILI9341 initialized (320x240)` and `[ble] advertising as PulseScreen`.
  - BLE address: `78:1C:3C:E1:2A:DE`; GAP name set to `PulseScreen` (was `MPY ESP32`).
  - `ble_sender_sim.py` sent running/idle/error/long/malformed/missing frames; firmware accepted valid frames and recovered from bad ones.
  - `opencode_bridge.py --once` and `--scan` pushed the live session over BLE.
  - Device reset while the bridge ran: bridge reconnected and resumed pushes.
- **2026-12-05:** BLE callbacks no longer render on the IRQ; they mark dirty and `main.py`/`step()` redraws. This avoids slow SPI work inside the BLE interrupt. Firmware resyncs frames that start with `{`/`[` and caps payloads at 4 KiB.
- **2026-12-05:** If a host has paired/bonded with the CYD, a stale key can block reconnects after a device reset (`Authentication Failure`). Pairing is **not required**; remove the host bond with `bluetoothctl remove <MAC>` if this happens. Documented in `docs/hardware-cyd.md`.
- **2026-12-05:** **Always-on auto-connect** implemented host-side, because the CYD is the BLE peripheral and cannot dial the machine itself. Added `tools/install_autostart.sh` + `tools/systemd/pulsescreen-bridge.service.in` to run the bridge as a systemd `--user` service (enabled at login, `Restart=always`, linger optional). The bridge now waits for `PulseScreen` to advertise instead of exiting, and re-reads `service.json` when OpenCode restarts (new port/password). On startup it clears any BlueZ link left behind by a crashed bridge (cached address + `bluetoothctl`), otherwise the CYD would not advertise and a restarted service would wait forever.

## Assumptions
- MicroPython with `bluetooth` (BLE) and `framebuf` (verified: v1.26.1 on the unit).
- Display is 320×240 landscape; touch not used in MVP.
- Host companion runs on the same machine as OpenCode (local API on 127.0.0.1).

## Open questions / blockers
- None blocking; the project runs end-to-end on the connected unit.
- The `doing` line depends on OpenCode’s message content shape; if it changes, update `describe_activity()` in `tools/opencode_bridge.py`.
- Pairing/bonding is not required and may leave a stale host bond after a device reset; see the troubleshooting note in `docs/hardware-cyd.md`.

## Work log index
- `chore/scaffold-pulsescreen`: repo scaffold, docs, firmware skeleton, tools, examples, host tests.
- `feat/autonomous-impl`: firmware UI/BLE skeletons, status poller, helper tools.
- `main` merge: baseline BLE project.
- **WiFi experiment (uncommitted, reverted 2026-12-05):** HTTP server + discovery + secrets + WiFi poller; removed. Screen driver kept.
- **2026-12-05:** BLE bridge + final UI layout + driver scaled text + docs updated.
- **2026-12-05:** Test suite expanded to 28 host tests (protocol, bridge mapping, service-file refresh, stale-link helpers, headless UI). Device checklist and testing docs rewritten for the BLE workflow.
- **2026-12-05:** End-to-end hardware validation (see decisions above): deploy, BLE frames, live bridge, reset/reconnect.
- **2026-12-05:** Added `tools/demo_show.py` to cycle the CYD through all UI states for a visible demo.
- **2026-12-05:** Installed `pulsescreen-bridge.service` as a systemd user service; verified it connects on startup and reconnects after a CYD reset.

## Next steps
1. Optional polish: auto-dim backlight via LDR; touch gestures; BLE notify characteristic.
2. Re-run `tests/DEVICE_CHECKLIST.md` after any firmware change; keep the bond troubleshooting note handy.
3. The auto-start unit embeds absolute paths; re-run `tools/install_autostart.sh` after moving the checkout or changing the tools venv.
