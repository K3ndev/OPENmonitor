"""Sharp-corner widgets only."""
from ui import theme
from drivers import display


def draw_bar(x, y, w, h, color):
    display.rect(x, y, w, h, color, fill_rect=True)


def draw_border(x, y, w, h, color=None):
    if color is None:
        color = theme.BORDER
    display.rect(x, y, w, h, color, fill_rect=False)


def draw_text_line(s, x, y, color=None):
    if color is None:
        color = theme.TEXT
    display.text(str(s)[:40], x, y, color)
