"""Display adapter for CYD (ESP32-2432S028).
Tries to use a common ILI9341 driver if available; otherwise falls back to a no-op/logger mode
so the rest of the firmware logic can be tested on desktop-like checks? No, this runs on MicroPython.
On-device without a driver: it will log and do nothing (so you can still test BLE/protocol separately).
"""
from config import PIN_TFT_MISO, PIN_TFT_MOSI, PIN_TFT_SCK, PIN_TFT_CS, PIN_TFT_DC, PIN_TFT_RST, PIN_TFT_BL, SCREEN_W, SCREEN_H

_display = None


def init_display():
    global _display
    # Try common import patterns (user may need to install/copy a driver)
    try:
        from machine import Pin, SPI
        import ili9341  # type: ignore

        spi = SPI(1, baudrate=40000000, sck=Pin(PIN_TFT_SCK), mosi=Pin(PIN_TFT_MOSI), miso=Pin(PIN_TFT_MISO))
        # Many ili9341 libs differ; this is a best-effort placeholder.
        _display = ili9341.ILI9341(spi, cs=Pin(PIN_TFT_CS), dc=Pin(PIN_TFT_DC), rst=None if PIN_TFT_RST < 0 else Pin(PIN_TFT_RST))
        if PIN_TFT_BL >= 0:
            bl = Pin(PIN_TFT_BL, Pin.OUT)
            bl.value(1)
        print("[display] ili9341 driver initialized (best-effort)")
        return True
    except Exception as e:
        print(f"[display] WARNING: could not init ILI9341 driver ({e}). Running in headless/log mode.")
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
    except Exception:
        try:
            _display.fill_rectangle(0, 0, SCREEN_W, SCREEN_H, color)
        except Exception as e:
            print("[display] fill error:", e)


def rect(x, y, w, h, color, fill_rect=False):
    if _display is None:
        return
    try:
        if fill_rect:
            try:
                _display.fill_rectangle(x, y, w, h, color)
            except Exception:
                _display.fill_rect(x, y, w, h, color)
        else:
            try:
                _display.rectangle(x, y, w, h, color)
            except Exception:
                _display.rect(x, y, w, h, color)
    except Exception as e:
        print("[display] rect error:", e)


def text(s, x, y, color, bg=None):
    if _display is None:
        print(f"[display:text] ({x},{y}) {s!r}")
        return
    try:
        # Try common APIs
        if bg is not None and hasattr(_display, "text"):
            _display.text(s, x, y, color)  # some drivers ignore bg
        elif hasattr(_display, "draw_text"):
            _display.draw_text(x, y, s, color)
        elif hasattr(_display, "text"):
            _display.text(s, x, y, color)
        else:
            print("[display] no text method available")
    except Exception as e:
        print("[display] text error:", e)


def show():
    if _display is None:
        return
    try:
        if hasattr(_display, "show"):
            _display.show()
    except Exception as e:
        print("[display] show error:", e)
