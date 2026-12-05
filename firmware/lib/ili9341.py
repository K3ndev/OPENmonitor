"""Minimal ILI9341 driver for MicroPython (CYD / ESP32-2432S028).

Vendored for PulseScreen. Small API used by ``firmware/drivers/display.py``:

    ILI9341(spi, cs, dc, rst=None, width=240, height=320, rotation=0)
    .fill(color)
    .fill_rectangle(x, y, w, h, color)
    .rectangle(x, y, w, h, color)
    .text(s, x, y, color, bg=0)
    .show()

Colors are RGB565. Text uses the built-in ``framebuf`` 8x8 font, so no font
table is needed on the device.
"""

import struct
import time

import framebuf
from machine import Pin

# Controller commands
_SWRESET = 0x01
_SLPOUT = 0x11
_DISPON = 0x29
_CASET = 0x2A
_RASET = 0x2B
_RAMWR = 0x2C
_MADCTL = 0x36
_COLMOD = 0x3A

# MADCTL base values for rotations 0..3 (MX, MV, MY, MX|MV|MY)
_MADCTL_BASE = (0x40, 0x20, 0x80, 0xE0)
_MADCTL_BGR = 0x08


class ILI9341:
    def __init__(self, spi, cs, dc, rst=None, width=240, height=320, rotation=0, bgr=True):
        self.spi = spi
        self.cs = cs
        self.dc = dc
        self.rst = rst
        self.bgr = bgr
        self._native_w = width
        self._native_h = height
        self.width = width
        self.height = height
        self.rotation = 0

        self.cs.init(Pin.OUT, value=1)
        self.dc.init(Pin.OUT, value=1)

        if rst is not None:
            rst.init(Pin.OUT, value=1)
            rst.value(0)
            time.sleep_ms(20)
            rst.value(1)
            time.sleep_ms(120)
        else:
            # No reset GPIO on many CYD revisions: use a software reset.
            # Datasheet requires ~120 ms after SWRESET before more commands.
            self._cmd(_SWRESET)
            time.sleep_ms(120)

        self._init()
        self.set_rotation(rotation)
        self.fill(0)

    # -- low level ---------------------------------------------------------
    def _cmd(self, cmd, data=None):
        self.cs.value(0)
        self.dc.value(0)
        self.spi.write(bytes((cmd,)))
        if data:
            self.dc.value(1)
            self.spi.write(data)
        self.cs.value(1)

    def _set_window(self, x0, y0, x1, y1):
        self._cmd(_CASET, struct.pack(">HH", x0, x1))
        self._cmd(_RASET, struct.pack(">HH", y0, y1))
        self._cmd(_RAMWR)

    def _init(self):
        self._cmd(0xCF, b"\x00\xC1\x30")  # power control B
        self._cmd(0xED, b"\x64\x03\x12\x81")  # power on sequence
        self._cmd(0xE8, b"\x85\x00\x78")  # driver timing control A
        self._cmd(0xCB, b"\x39\x2C\x00\x34\x02")  # power control A
        self._cmd(0xF7, b"\x20")  # pump ratio
        self._cmd(0xEA, b"\x00\x00")  # driver timing control B
        self._cmd(0xC0, b"\x23")  # power control 1
        self._cmd(0xC1, b"\x10")  # power control 2
        self._cmd(0xC5, b"\x3E\x28")  # VCOM control 1
        self._cmd(0xC7, b"\x86")  # VCOM control 2
        self._cmd(_MADCTL, bytes((_MADCTL_BASE[0] | _MADCTL_BGR,)))
        self._cmd(_COLMOD, b"\x55")  # 16-bit RGB565
        self._cmd(0xB1, b"\x00\x18")  # frame rate
        self._cmd(0xB6, b"\x08\x82\x27")  # display function control
        self._cmd(0xF2, b"\x00")  # 3-gamma off
        self._cmd(0x26, b"\x01")  # gamma curve 1
        self._cmd(
            0xE0,
            b"\x0F\x31\x2B\x0C\x0E\x08\x4E\xF1\x37\x07\x10\x03\x0E\x09\x00",
        )
        self._cmd(
            0xE1,
            b"\x00\x0E\x14\x03\x11\x07\x31\xC1\x48\x08\x0F\x0C\x31\x36\x0F",
        )
        self._cmd(_SLPOUT)
        time.sleep_ms(120)
        self._cmd(_DISPON)

    # -- orientation -------------------------------------------------------
    def _madctl(self):
        value = _MADCTL_BASE[self.rotation & 3]
        if self.bgr:
            value |= _MADCTL_BGR
        return value

    def set_rotation(self, rotation):
        rotation &= 3
        self.rotation = rotation
        if rotation in (1, 3):
            self.width = self._native_h
            self.height = self._native_w
        else:
            self.width = self._native_w
            self.height = self._native_h
        self._cmd(_MADCTL, bytes((self._madctl(),)))

    # -- drawing -----------------------------------------------------------
    def fill(self, color):
        self.fill_rectangle(0, 0, self.width, self.height, color)

    def fill_rectangle(self, x, y, w, h, color):
        if w <= 0 or h <= 0:
            return
        if x < 0:
            w += x
            x = 0
        if y < 0:
            h += y
            y = 0
        if x + w > self.width:
            w = self.width - x
        if y + h > self.height:
            h = self.height - y
        if w <= 0 or h <= 0:
            return

        self._set_window(x, y, x + w - 1, y + h - 1)
        chunk = bytes((color >> 8, color & 0xFF)) * 64
        pixels = w * h
        self.dc.value(1)
        self.cs.value(0)
        while pixels > 0:
            n = 64 if pixels >= 64 else pixels
            self.spi.write(chunk if n == 64 else chunk[: n * 2])
            pixels -= n
        self.cs.value(1)

    def rectangle(self, x, y, w, h, color):
        if w <= 0 or h <= 0:
            return
        self.fill_rectangle(x, y, w, 1, color)
        self.fill_rectangle(x, y + h - 1, w, 1, color)
        self.fill_rectangle(x, y, 1, h, color)
        self.fill_rectangle(x + w - 1, y, 1, h, color)

    def text(self, s, x, y, color, bg=0):
        s = str(s)
        max_chars = (self.width - x) // 8
        if max_chars <= 0:
            return
        s = s[:max_chars]
        if not s:
            return

        w = len(s) * 8
        h = 8
        buf = bytearray(w * h * 2)
        fb = framebuf.FrameBuffer(buf, w, h, framebuf.RGB565)
        fb.fill(bg)
        fb.text(s, 0, 0, color)

        # framebuf RGB565 is little-endian; ILI9341 expects big-endian.
        for i in range(0, len(buf), 2):
            buf[i], buf[i + 1] = buf[i + 1], buf[i]

        self._set_window(x, y, x + w - 1, y + h - 1)
        self.dc.value(1)
        self.cs.value(0)
        self.spi.write(buf)
        self.cs.value(1)

    def text_scaled(self, s, x, y, color, bg=0, scale=1):
        """Draw 8x8 framebuf text scaled by an integer factor (1, 2, 3...).

        Used for the big STATUS line. Keeps sharp pixel edges (no smoothing),
        which matches the "no rounded corners" UI rule.
        """
        scale = int(scale)
        if scale <= 1:
            return self.text(s, x, y, color, bg)

        s = str(s)
        max_chars = (self.width - x) // (8 * scale)
        if max_chars <= 0:
            return
        s = s[:max_chars]
        if not s:
            return

        w = len(s) * 8
        h = 8
        small = bytearray(w * h * 2)
        fb = framebuf.FrameBuffer(small, w, h, framebuf.RGB565)
        fb.fill(bg)
        fb.text(s, 0, 0, color)

        # framebuf RGB565 is little-endian; ILI9341 expects big-endian.
        for i in range(0, len(small), 2):
            small[i], small[i + 1] = small[i + 1], small[i]

        sw = w * scale
        sh = h * scale
        out = bytearray(sw * sh * 2)
        for row in range(h):
            for col in range(w):
                idx = (row * w + col) * 2
                hi = small[idx]
                lo = small[idx + 1]
                for dy in range(scale):
                    base = ((row * scale + dy) * sw + col * scale) * 2
                    for dx in range(scale):
                        o = base + dx * 2
                        out[o] = hi
                        out[o + 1] = lo

        self._set_window(x, y, x + sw - 1, y + sh - 1)
        self.dc.value(1)
        self.cs.value(0)
        self.spi.write(out)
        self.cs.value(1)

    def draw_text(self, x, y, s, color, bg=0):
        self.text(s, x, y, color, bg)

    def show(self):
        # Direct-to-GRAM driver: nothing to flush.
        pass
