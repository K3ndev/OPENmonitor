# PulseScreen

PulseScreen is a MicroPython app for the **ESP32-2432S028 (Cheap Yellow Display / CYD)**
that shows the **current OpenCode session status** on its 320×240 TFT over
**Bluetooth LE**.

It shows:
- **Status / State** (WAITING, RUNNING, IDLE, ERROR)
- **What it’s currently doing** (latest tool/command/thinking, from the OpenCode API)
- **Model name** (e.g. `opencode/deepseek-v4.1-flash-free`)
- Session id, short message, last update time

## Hard UI rules
- **No dark blue themes.** Warm off-white base, charcoal text, muted gray labels,
  non-dark-blue state accents (green / amber / red / gray).
- **No rounded corners.** Every panel, bar and indicator is a sharp rectangle.

## How it works
```
OpenCode local HTTP API  ──►  tools/opencode_bridge.py  ──BLE──►  CYD (MicroPython)
   (source of truth)              (host companion)                  ILI9341 UI
```
- The bridge reads the active session from the OpenCode local API
  (basic auth from `~/.local/state/opencode/service.json`), maps it to a small
  JSON frame, and writes it to the CYD’s BLE characteristic.
- The CYD advertises as **PulseScreen** and renders the frame immediately.

## Repo layout
- `firmware/` — MicroPython firmware for the CYD
  - `lib/ili9341.py` — vendored ILI9341 driver (sharp text, scaled status line)
  - `drivers/display.py` — display adapter (pins from `config.py`)
  - `ui/` — theme, widgets, screens, renderer (no dark blue, no rounded corners)
  - `ble/` — GATT server + JSON protocol
  - `app/` — state model
- `tools/` — host companions
  - `opencode_bridge.py` — **main bridge**: OpenCode API → BLE
  - `install_autostart.sh` — install the bridge as a systemd user service
  - `ble_sender_sim.py` — send arbitrary JSON frames (testing)
  - `demo_show.py` — cycle the CYD through WAITING/RUNNING/IDLE/ERROR
  - `status_poller.py` — push a JSON file/command over BLE in a loop
  - `opencode_status_adapter.py` — normalize status JSON from file/json/cmd
  - `make_status_from_env.py` — quick demo frame generator
  - `deploy_cyd.sh` — copy firmware to the device with `mpremote`
- `docs/` — protocol, hardware, UI, testing docs
- `tests/` — host tests + device checklist

## Quick start
1. **Flash MicroPython** to the CYD (BLE + `framebuf` required).
2. **Deploy firmware:**
   ```sh
   python3 -m venv .venv-mpremote
   .venv-mpremote/bin/pip install mpremote
   MPREMOTE=.venv-mpremote/bin/mpremote tools/deploy_cyd.sh /dev/ttyUSB0
   ```
   The screen should show `WAITING` with `BLE: advertising...`.
3. **Install host deps:**
   ```sh
   python3 -m pip install -r requirements.txt
   ```
4. **Test the link:**
   ```sh
   python3 tools/ble_sender_sim.py --scan
   python3 tools/ble_sender_sim.py --address <MAC> --from-file examples/status_running.json
   ```
5. **Run the real bridge** (OpenCode → BLE):
   ```sh
   python3 tools/opencode_bridge.py            # scans for PulseScreen, runs forever
   ```
   Options: `--address <MAC>`, `--interval 2`, `--always`, `--dry-run --once`,
   `--scan`, `--no-wait`.

## Auto-start (recommended)

The CYD is the BLE **peripheral**: it advertises as `PulseScreen` and this
machine connects to it. Install the host bridge as a systemd user service so it
always runs, waits for the display, connects automatically when the CYD is
powered on, and reconnects after a display reboot:

```sh
# once: create the tools venv if you have not already
python3 -m venv .venv-tools
.venv-tools/bin/pip install -r requirements.txt

# install + start now, and at every login
tools/install_autostart.sh

# optional: also run before login (needs polkit/sudo once)
tools/install_autostart.sh --linger
```

Then just power on the CYD. The bridge re-scans until it appears, connects,
and pushes status. It also survives OpenCode restarts (the API port/password in
`~/.local/state/opencode/service.json` are re-read when they change).

```sh
systemctl --user status pulsescreen-bridge.service
journalctl --user -u pulsescreen-bridge.service -f
tools/install_autostart.sh --uninstall
```

The bridge is installed from `tools/systemd/pulsescreen-bridge.service.in` with
absolute paths for this checkout, so run the installer again if you move the
repo or change Python environments.

The CYD accepts one BLE connection at a time. To run the demo or a manual
sender, stop the service first and start it again afterwards:

```sh
systemctl --user stop pulsescreen-bridge.service
.venv-tools/bin/python tools/demo_show.py --cycles 2
systemctl --user start pulsescreen-bridge.service
```

## Testing
- Host unit tests: `python3 -m unittest discover -s tests/host -v`
- Device checklist: `tests/DEVICE_CHECKLIST.md`
- Bridge dry run (no hardware): `python3 tools/opencode_bridge.py --dry-run --once`

## Documentation
- `CONTEXT.md` — living project context (decisions, work log, next steps)
- `docs/protocol.md` — BLE transport, JSON schema, OpenCode API mapping
- `docs/hardware-cyd.md` — pins, verified MicroPython build, deploy notes
- `docs/ui-design.md` — layout + strict theme rules
- `docs/testing.md` — test strategy and commands

## License
MIT (see `LICENSE`).
