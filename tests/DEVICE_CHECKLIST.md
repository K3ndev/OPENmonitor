# Device Checklist — PulseScreen (ESP32-2432S028 CYD)

Record each test run with date, firmware commit, and results in `CONTEXT.md` (Work log / notes).

## Preconditions
- MicroPython flashed to ESP32 (record version).
- `firmware/` deployed to device.
- Host has Python + `bleak` (for tools) installed.

## 1) Flash and boot
- [ ] Flash MicroPython (commands recorded in `docs/hardware-cyd.md`).
- [ ] Copy firmware files to device.
- [ ] Reset and open serial monitor (baud TBD). Confirm boot logs show startup.
- [ ] Screen shows **WAITING/DISCONNECTED** UI with **PulseScreen** branding. UI has **no dark blue**, **no rounded corners**.

## 2) BLE advertising
- [ ] On host, scan for BLE devices. Confirm device name **PulseScreen** (or configured name) appears.
- [ ] Note advertised service UUID(s) from `docs/protocol.md`.

## 3) Test the ESP32 connection (explicit)
1. Power CYD, open serial monitor. Confirm ready/advertising logs.
2. Run BLE scanner or `tools/ble_sender_sim.py --scan` (once implemented) to confirm device visible.
3. Connect and send a test JSON payload (see examples below). Verify screen updates:
   - State shown correctly
   - `Doing` shown
   - `Model` shown
   - `Session`/`Last update` shown if provided
4. Disconnect BLE (close sender / disable Bluetooth). Verify device shows WAITING/DISCONNECTED within reasonable time.
5. Reconnect and send again. Verify recovery.

## 4) Payload cases
Send via `tools/ble_sender_sim.py`:
- [ ] Normal RUNNING: `{ "state":"running","doing":"...","model":"..." }`
- [ ] IDLE
- [ ] ERROR with `message`
- [ ] Long `doing`/`model` strings (truncation/wrapping behavior)
- [ ] Missing required field (expect error state on device)
- [ ] Malformed JSON (expect error state on device)

## 5) Stability (optional)
- [ ] Send updates repeatedly for 2–5 minutes; check for crashes, memory issues, or UI glitches.

## Example payloads
```json
{"state":"waiting","doing":"No active session","model":"-","session":"","message":"Waiting for OpenCode","ts":1730000000}
```
```json
{"state":"running","doing":"Refactoring tools/opencode_status_adapter.py","model":"gpt-4.1","session":"sess_demo","message":"","ts":1730000100}
```
```json
{"state":"error","doing":"-","model":"-","session":"","message":"bad payload","ts":1730000200}
```