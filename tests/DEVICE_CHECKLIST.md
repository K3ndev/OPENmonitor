# Device Checklist — PulseScreen (ESP32-2432S028 CYD)

Record each test run with date, firmware commit, and results in `CONTEXT.md` (Work log / notes).

**Last run: 2026-12-05** on the unit at `/dev/ttyUSB0` (firmware `231dbfa`+):
boot, advertising, running/idle/error/long/malformed frames, live bridge,
reset + reconnect all passed.

## Preconditions
- MicroPython v1.26.x flashed to ESP32 (BLE + `framebuf` required).
- `firmware/` deployed with `tools/deploy_cyd.sh`.
- Host has Python + `bleak` installed (`python3 -m pip install bleak`).

## 1) Flash and boot
- [ ] Flash MicroPython (see `docs/hardware-cyd.md`).
- [ ] Deploy: `MPREMOTE=… tools/deploy_cyd.sh /dev/ttyUSB0`.
- [ ] Open serial console at **115200** and reset.
- [ ] Boot log shows `[display] ILI9341 initialized (320x240)`.
- [ ] Boot log shows `[ble] advertising as PulseScreen`.
- [ ] Screen shows **WAITING** UI with **PulseScreen** branding. UI has **no dark blue**, **no rounded corners**.

## 2) BLE advertising
- [ ] `python3 tools/ble_sender_sim.py --scan` lists **PulseScreen**.
- [ ] Note the address for the next steps.

## 3) Connection and payloads
1. Power CYD, open serial monitor. Confirm advertising log.
2. Send a test frame:
   ```sh
   python3 tools/ble_sender_sim.py --address <MAC> --from-file examples/status_running.json
   ```
3. Verify the screen shows state / doing / model / session / last update.
4. Disconnect BLE (close sender / disable Bluetooth). Verify the device shows
   **WAITING** with `BLE disconnected`.
5. Reconnect and send again. Verify recovery and the connection indicator.

## 4) Payload cases
Send via `tools/ble_sender_sim.py`:
- [ ] Normal RUNNING: `{ "state":"running","doing":"...","model":"..." }`
- [ ] IDLE
- [ ] ERROR with `message`
- [ ] Long `doing`/`model` strings (truncation behavior)
- [ ] Missing required field (expect error state on device)
- [ ] Malformed JSON (expect error state on device)
- [ ] Multi-chunk payload (> 20 bytes) parses correctly.

## 5) Live OpenCode bridge
- [ ] Start `python3 tools/opencode_bridge.py --scan` with OpenCode running.
- [ ] Confirm it finds the device and prints `pushed state=… doing=… model=…`.
- [ ] While OpenCode works, confirm the `doing` line tracks the current tool.
- [ ] Stop OpenCode; confirm the bridge reports an API error without crashing.
- [ ] Restart the device while the bridge runs; confirm it reconnects.

## 6) Stability (optional)
- [ ] Run for 5–10 minutes; check for crashes, memory issues, or UI glitches.

## Troubleshooting
- `Authentication Failure` / `PIN or Key Missing` after a reset: a stale host
  bond. Pairing is not required; run `bluetoothctl remove <MAC>` and retry.
- Device not advertising: the host may still hold the BLE connection. Close the
  bridge with Ctrl-C (it disconnects cleanly) or `bluetoothctl disconnect <MAC>`.

## Example payloads
```json
{"state":"waiting","doing":"No active session","model":"-","session":"","message":"Waiting for OpenCode","ts":1730000000}
```
```json
{"state":"running","doing":"Refactoring tools/opencode_status_adapter.py","model":"opencode/deepseek-v4.1-flash-free","session":"dbdca2ec","message":"thinking...","ts":1730000100}
```
```json
{"state":"error","doing":"-","model":"-","session":"","message":"bad payload","ts":1730000200}
```
