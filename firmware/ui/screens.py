"""Screen renderers (sharp corners only)."""
from ui import theme
from ui import widgets
from drivers import display


def _right_text(s, y, color=None):
    if color is None:
        color = theme.MUTED
    s = str(s)[:20]
    x = display.width() - len(s) * 8 - 10
    if x < 10:
        x = 10
    widgets.draw_text_line(s, x, y, color, theme.BG_ALT)


def _chrome(app_state, accent):
    display.fill(theme.BG)
    # Top bar: light surface + colored accent stripe (sharp edges).
    widgets.draw_bar(0, 0, display.width(), 30, theme.BG_ALT)
    widgets.draw_bar(0, 0, display.width(), 4, accent)
    widgets.draw_text_line("PulseScreen", 10, 12, theme.TEXT, theme.BG_ALT)
    widgets.draw_indicator(display.width() - 31, 13, getattr(app_state, "ble_connected", False))
    widgets.draw_bar(0, 30, display.width(), 1, theme.BORDER)


def _footer(left, right=""):
    widgets.draw_bar(0, 214, display.width(), 1, theme.BORDER)
    widgets.draw_bar(0, 215, display.width(), 25, theme.BG_ALT)
    widgets.draw_text_line(left, 10, 224, theme.MUTED, theme.BG_ALT)
    if right:
        _right_text(right, 224)


def render_waiting(app_state):
    accent = theme.ACCENT_WAITING
    _chrome(app_state, accent)
    widgets.draw_big_line("WAITING", 10, 42, accent, theme.BG, 2)
    widgets.draw_bar(0, 68, display.width(), 1, theme.BORDER)
    widgets.draw_label_value("DOING", app_state.doing, 78)
    widgets.draw_label_value("MODEL", app_state.model, 112)
    if app_state.session:
        widgets.draw_label_value("SESSION", app_state.session, 146)
    if app_state.message:
        widgets.draw_text_line(app_state.message, 10, 180, theme.MUTED, theme.BG)
    if getattr(app_state, "ble_connected", False):
        _footer("BLE: connected", "waiting")
    else:
        _footer("BLE: advertising...", "no adapter")
    display.show()


def render_status(app_state):
    accent = theme.accent_for_state(app_state.state)
    _chrome(app_state, accent)
    widgets.draw_big_line(str(app_state.state).upper(), 10, 42, accent, theme.BG, 2)
    widgets.draw_bar(0, 68, display.width(), 1, theme.BORDER)
    widgets.draw_label_value("DOING", app_state.doing, 78)
    widgets.draw_label_value("MODEL", app_state.model, 112)
    if app_state.session:
        widgets.draw_label_value("SESSION", app_state.session, 146)
    if app_state.message:
        widgets.draw_text_line(app_state.message, 10, 180, theme.MUTED, theme.BG)
    ts = app_state.ts if app_state.ts is not None else "-"
    left = "BLE: connected" if getattr(app_state, "ble_connected", False) else "BLE: waiting"
    _footer(left, "upd {}".format(ts))
    display.show()
