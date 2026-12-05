"""Sharp-corner widgets only."""
from ui import theme
from drivers import display


def draw_bar(x, y, w, h, color):
    display.rect(x, y, w, h, color, fill_rect=True)


def draw_border(x, y, w, h, color=None):
    if color is None:
        color = theme.BORDER
    display.rect(x, y, w, h, color, fill_rect=False)


def draw_text_line(s, x, y, color=None, bg=None):
    if color is None:
        color = theme.TEXT
    if bg is None:
        bg = theme.BG
    display.text(str(s)[:40], x, y, color, bg)


def draw_big_line(s, x, y, color, bg=None, scale=2):
    if bg is None:
        bg = theme.BG
    display.big_text(str(s), x, y, color, bg, scale)


def draw_indicator(x, y, connected):
    """Three sharp BLE bars: filled green when connected, gray outline when not."""
    color = theme.ACCENT_CONNECTED if connected else theme.BORDER
    for i in range(3):
        draw_bar(x + i * 8, y, 5, 5, color)


def draw_label_value(label, value, y, x=10):
    draw_text_line(label, x, y, theme.MUTED, theme.BG)
    draw_text_line(value, x, y + 12, theme.TEXT, theme.BG)
