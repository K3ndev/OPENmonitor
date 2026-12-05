"""Theme — strict rules:
- NO dark blue themes (no dark/navy/indigo as base).
- NO rounded corners (sharp rectangles only).

Palette: warm off-white base, charcoal text, muted gray labels, and
non-dark-blue state accents (green / amber / red / gray).
"""

# Base surfaces
BG = 0xF7BE        # warm off-white
BG_ALT = 0xEF5D    # light warm gray (bars)
TEXT = 0x2104      # near black
MUTED = 0x630C     # dark gray
BORDER = 0x3186    # medium gray

# State accents (deliberately NOT dark blue)
ACCENT_WAITING = 0x6B4D    # gray
ACCENT_RUNNING = 0x2D24    # green
ACCENT_IDLE = 0xFD20       # amber/orange
ACCENT_ERROR = 0xD8A7      # red
ACCENT_CONNECTED = 0x2D24  # green


def accent_for_state(state):
    s = (state or "").lower()
    if s == "running":
        return ACCENT_RUNNING
    if s == "idle":
        return ACCENT_IDLE
    if s == "error":
        return ACCENT_ERROR
    if s == "disconnected":
        return ACCENT_WAITING
    return ACCENT_WAITING  # waiting / unknown
