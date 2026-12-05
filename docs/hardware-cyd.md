# Hardware — ESP32-2432S028 (CYD)

## Board
- Common name: **Cheap Yellow Display (CYD)**, model often listed as **ESP32-2432S028R** (2.8", 320×240, resistive touch).
- MCU: ESP32 (Wi‑Fi/BLE). MicroPython firmware must include BLE support.

## Baseline pinout (verify on your revision)
Sources: Random Nerd Tutorials CYD pinout, witnessmenow/ESP32-Cheap-Yellow-Display PINS.md. Record final confirmed pins in `firmware/config.py`.

### TFT (ILI9341, HSPI)
- MISO (TFT_SDO): GPIO12
- MOSI (TFT_SDI): GPIO13
- SCK: GPIO14
- CS: GPIO15
- DC (RS): GPIO2
- RST: often `-1` (wired/reset behavior varies) — **make configurable**
- Backlight: GPIO21 (note: also referenced near P3 in some docs; treat as backlight pin, configurable)

### Touch (XPT2046, VSPI)
- IRQ: GPIO36
- MOSI: GPIO32
- MISO: GPIO39
- CLK: GPIO25
- CS: GPIO33

### Other (reference)
- RGB LED (active-low): R GPIO4, G GPIO16, B GPIO17
- SD (VSPI): CS GPIO5, SCK GPIO18, MISO GPIO19, MOSI GPIO23
- LDR: GPIO34
- Speaker amp: GPIO26
- Boot button: GPIO0

## MicroPython notes (verified on unit)
- **MicroPython v1.26.1 (2025-09-11), Generic ESP32 module** — has `bluetooth` (BLE) and `framebuf`.
- **Display driver:** vendored minimal ILI9341 driver at `firmware/lib/ili9341.py` (no external dependency).
- **Confirmed boot log:** `[display] ILI9341 initialized (320x240)` and `[ble] advertising as PulseScreen`.
- **Orientation:** rotation 1 (MADCTL `0x28`) → 320×240 landscape.
- **Backlight:** GPIO21, driven high at display init.
- **RST:** not wired on this unit (`PIN_TFT_RST = -1`); driver issues a software reset.

## Deploy with mpremote
On the device the `firmware/` **contents** live at the filesystem root (so `main.py`
auto-runs): `main.py`, `config.py`, `app/`, `ble/`, `drivers/`, `ui/`, and
`lib/ili9341.py`.

```sh
# host setup (once)
python3 -m venv .venv-mpremote
.venv-mpremote/bin/pip install mpremote

# deploy (script lives in tools/)
MPREMOTE=.venv-mpremote/bin/mpremote tools/deploy_cyd.sh /dev/ttyUSB0
```

The script creates the device directories, removes the old WiFi-only
`net/` + `secrets.py`, copies only `.py` files (skips `__pycache__`), and
resets the board. Then open the serial console at 115200 to see boot logs.
`mpremote connect /dev/ttyUSB0 repl` works for an interactive REPL.

## Auto-connect / always-on

The CYD is a BLE peripheral: it advertises and waits for the host to connect.
For hands-off operation, install the host bridge as a systemd user service:

```sh
tools/install_autostart.sh          # enable + start now and at login
tools/install_autostart.sh --linger # optional: also run before login
journalctl --user -u pulsescreen-bridge.service -f
```

The service stays running, scans until `PulseScreen` appears, connects, and
reconnects after a display reset. If you move the checkout or change the Python
environment, re-run the installer so the unit paths are refreshed.
Remove it with `tools/install_autostart.sh --uninstall`.

## Verified on the unit (2026-12-05)
- Boot log: `[display] ILI9341 initialized (320x240)`.
- Boot log: `[ble] advertising as PulseScreen`.
- Host scan finds `PulseScreen` at `78:1C:3C:E1:2A:DE` (address is unit-specific).
- `tools/ble_sender_sim.py` and `tools/opencode_bridge.py` both connect and push.
- Device reset while the bridge is running: the bridge reconnects and resumes.

## Troubleshooting: display is not advertising
The CYD only advertises while nothing is connected. If a bridge crashes or is
killed, BlueZ can keep the link open and the display stops advertising; a
restarted bridge then scans forever. `opencode_bridge.py` handles this at
startup by disconnecting the last known address (`~/.cache/pulsescreen/last_address`)
and any BlueZ device named `PulseScreen`. To do it by hand:

```sh
bluetoothctl disconnect 78:1C:3C:E1:2A:DE
```

## Troubleshooting: stale BLE bond
Pairing/bonding is **not required** for PulseScreen. If you paired the CYD from
the OS/Bluetooth settings once, the host may keep an old key. After a device
reset the host then tries to encrypt with that key and disconnects with
`Authentication Failure` / `PIN or Key Missing`.

Fix (Linux):
```sh
bluetoothctl remove 78:1C:3C:E1:2A:DE
```
Then run the bridge again; it will connect without bonding. The firmware sets
`gap_name` so the connected device is also named `PulseScreen`.

## Open items
- Validate color order (MADCTL BGR bit) and rotation on other CYD revisions.
- Confirm touch controller pins if/when touch is added (not used in MVP).