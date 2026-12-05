# CONTEXT — PulseScreen

## Current goal / status
- **Goal:** MicroPython app for the **ESP32-2432S028 (Cheap Yellow Display / CYD)** that shows the **current OpenCode session status** on its 320×240 TFT over **Bluetooth LE**.
- **Status:** BLE version implemented end-to-end on the host side; firmware + bridge ready for device testing. WiFi experiment reverted (see decisions).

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

## Assumptions
- MicroPython with `bluetooth` (BLE) and `framebuf` (verified: v1.26.1 on the unit).
- Display is 320×240 landscape; touch not used in MVP.
- Host companion runs on the same machine as OpenCode (local API on 127.0.0.1).

## Open questions / blockers
- None blocking. Optional: confirm color order/rotation on other CYD revisions; touch support is future work.
- The `doing` line depends on OpenCode’s message content shape; if it changes, update `describe_activity()` in `tools/opencode_bridge.py`.

## Work log index
- `chore/scaffold-pulsescreen`: repo scaffold, docs, firmware skeleton, tools, examples, host tests.
- `feat/autonomous-impl`: firmware UI/BLE skeletons, status poller, helper tools.
- `main` merge: baseline BLE project.
- **WiFi experiment (uncommitted, reverted 2026-12-05):** HTTP server + discovery + secrets + WiFi poller; removed. Screen driver kept.
- **2026-12-05:** BLE bridge + final UI layout + driver scaled text + docs updated.
- **2026-12-05:** Test suite expanded to 21 host tests (protocol, bridge mapping, headless UI). Device checklist and testing docs rewritten for the BLE workflow.

## Next steps
1. Deploy to the CYD: `MPREMOTE=… tools/deploy_cyd.sh /dev/ttyUSB0`; confirm `[display] ILI9341 initialized (320x240)` and `[ble] advertising as PulseScreen`.
2. Run `python3 tools/opencode_bridge.py` while using OpenCode; confirm the screen tracks state/doing/model.
3. Validate `tests/DEVICE_CHECKLIST.md` (payloads, disconnect/reconnect, long strings).
4. Optional polish: auto-dim backlight via LDR; touch gestures; BLE notify characteristic.
