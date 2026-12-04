"""Theme — strict rules:
- NO dark blue themes (no dark/navy/indigo as base).
- NO rounded corners (sharp rectangles only).
"""


class Theme:
    # Light/neutral warm base
    BG = 0xF5F0E8  # warm off-white (RGB565-friendly value placeholder; adapt to driver)
    TEXT = 0x1A1A1A
    MUTED = 0x4A4A4A
    BORDER = 0x2A2A2A

    # State accents (no dark blue)
    ACCENT_WAITING = 0x6B6B6B  # charcoal/gray
    ACCENT_RUNNING = 0x2E8B57  # sea green
    ACCENT_IDLE = 0xC27C2C  # amber/orange-brown
    ACCENT_ERROR = 0xB23A3A  # red
    ACCENT_CONNECTED = 0x2E8B57
