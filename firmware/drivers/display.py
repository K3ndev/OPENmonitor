"""Display adapter for CYD (ESP32-2432S028).

Uses the vendored ILI9341 driver in ``lib/ili9341.py``. If the driver or SPI
setup is unavailable, falls back to headless/log mode so BLE and UI logic can
still be exercised over the serial console.
"""
from config import (
    PIN_TFT_MISO,
    PIN_TFT_MOSI,
    PIN_TFT_SCK,
    PIN_TFT_CS,
    PIN_TFT_DC,
    PIN_TFT_RST,
    PIN_TFT_BL,
    SCREEN_W,
    SCREEN_H,
)

_display = None


def init_display():
    global _display
    try:
        from machine import Pin, SPI
        import ili9341

        # Turn the backlight on before init so failures are visible, not dark.
        if PIN_TFT_BL >= 0:
            Pin(PIN_TFT_BL, Pin.OUT, value=1)

        spi = SPI(
            1,
            baudrate=40000000,
            polarity=0,
            phase=0,
            sck=Pin(PIN_TFT_SCK),
            mosi=Pin(PIN_TFT_MOSI),
            miso=Pin(PIN_TFT_MISO),
        )
        rst = None if PIN_TFT_RST < 0 else Pin(PIN_TFT_RST, Pin.OUT)

        # Panel is 240x320 native; rotation 1 gives the 320x240 landscape UI.
        _display = ili9341.ILI9341(
            spi,
            cs=Pin(PIN_TFT_CS, Pin.OUT),
            dc=Pin(PIN_TFT_DC, Pin.OUT),
            rst=rst,
            width=240,
            height=320,
            rotation=1,
        )
        print(
            "[display] ILI9341 initialized ({}x{})".format(
                _display.width, _display.height
            )
        )
        return True
    except Exception as e:
        print(
            "[display] WARNING: could not init ILI9341 driver ({}). "
            "Running in headless/log mode.".format(e)
        )
        _display = None
        return False


def get_display():
    return _display


def width():
    return SCREEN_W


def height():
    return SCREEN_H


def fill(color):
    if _display is None:
        return
    try:
        _display.fill(color)
    except Exception as e:
        print("[display] fill error:", e)


def rect(x, y, w, h, color, fill_rect=False):
    if _display is None:
        return
    try:
        if fill_rect:
            _display.fill_rectangle(x, y, w, h, color)
        else:
            _display.rectangle(x, y, w, h, color)
    except Exception as e:
        print("[display] rect error:", e)


def text(s, x, y, color, bg=0):
    if _display is None:
        print(f"[display:text] ({x},{y}) {s!r}")
        return
    try:
        _display.text(s, x, y, color, bg)
    except Exception as e:
        print("[display] text error:", e)


def big_text(s, x, y, color, bg=0, scale=2):
    """Scaled text for the big status line (sharp pixels, no smoothing)."""
    if _display is None:
        print(f"[display:big_text] ({x},{y})x{scale} {s!r}")
        return
    try:
        if hasattr(_display, "text_scaled"):
            _display.text_scaled(s, x, y, color, bg, scale)
        else:
            _display.text(s, x, y, color, bg)
    except Exception as e:
        print("[display] big_text error:", e)


def show():
    if _display is None:
        return
    try:
        _display.show()
    except Exception as e:
        print("[display] show error:", e)
