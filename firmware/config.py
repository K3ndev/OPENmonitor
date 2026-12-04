"""PulseScreen firmware configuration.
Adjust pins/UUIDs/name here after hardware validation.
"""

# Device
DEVICE_NAME = "PulseScreen"

# BLE (draft UUIDs — must match docs/protocol.md and tools)
BLE_SERVICE_UUID = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
BLE_CHAR_STATUS_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"

# Display (CYD ESP32-2432S028R baseline) — verify on hardware
PIN_TFT_MISO = 12
PIN_TFT_MOSI = 13
PIN_TFT_SCK = 14
PIN_TFT_CS = 15
PIN_TFT_DC = 2
PIN_TFT_RST = -1  # set to a GPIO if wired, else -1
PIN_TFT_BL = 21

# Touch (XPT2046) — not used in MVP but documented
PIN_TOUCH_IRQ = 36
PIN_TOUCH_MOSI = 32
PIN_TOUCH_MISO = 39
PIN_TOUCH_CLK = 25
PIN_TOUCH_CS = 33

# UI
SCREEN_W = 320
SCREEN_H = 240

# Timing
BLE_STATUS_TIMEOUT_S = 10  # seconds without update before showing waiting/disconnected hint (tune)
