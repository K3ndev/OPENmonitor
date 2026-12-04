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

## MicroPython notes (to be filled during implementation)
- Recommended flash tool: `esptool.py`
- Recommended deploy/copy tool: `mpremote` (preferred) or `ampy`
- Record exact MicroPython build/version used (e.g. from `os.uname()` output) here after first flash.

## Flashing (placeholder)
1. Install tools (example): `pip install esptool mpremote`
2. Erase + flash MicroPython ESP32 image (command TBD, record final command).
3. Copy `firmware/` contents to device filesystem (e.g. into root or a package layout) — document final method.
4. Reset device; observe serial output.

## Open items
- Confirm ILI9341 driver strategy (vendored library under `firmware/lib/` vs installed package) and exact init sequence.
- Confirm RST and backlight behavior on the physical unit.