"""Theme — strict rules:
- NO dark blue themes (no dark/navy/indigo as base).
- NO rounded corners (sharp rectangles only).
"""
from drivers.display import init_display

# RGB565 colors (common). These are chosen to be non-dark-blue.
BG = 0xF7BE        # approx warm off-white
BG_ALT = 0xEF5D    # light gray-warm
TEXT = 0x2104      # near black
MUTED = 0x630C     # dark gray
BORDER = 0x3186    # medium gray

ACCENT_WAITING = 0x6B4D  # gray
ACCENT_RUNNING = 0x2D24  # green-ish (approx) - safe non-blue
ACCENT_IDLE = 0xFD20     # amber/orange
ACCENT_ERROR = 0xD8A7    # red-ish
ACCENT_CONNECTED = 0x2D24


def accent_for_state(state: str):
    s = (state or "").lower()
    if s == "running":
        return ACCENT_RUNNING
    if s == "idle":
        return ACCENT_IDLE
    if s == "error":
        return ACCENT_ERROR
    if s == "disconnected":
        return ACCENT_WAITING
    return ACCENT_WAITING  # waiting/unknown
