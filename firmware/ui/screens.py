"""Screen renderers (sharp corners only)."""
from ui import theme
from ui import widgets
from drivers import display


def render_waiting(app_state):
    display.fill(theme.BG)
    widgets.draw_bar(0, 0, display.width(), 28, theme.ACCENT_WAITING)
    widgets.draw_text_line("PulseScreen", 8, 8, theme.TEXT)
    widgets.draw_text_line("STATUS: WAITING", 8, 50, theme.TEXT)
    widgets.draw_text_line(f"Doing: {app_state.doing}", 8, 90, theme.TEXT)
    widgets.draw_text_line(f"Model: {app_state.model}", 8, 120, theme.TEXT)
    if app_state.session:
        widgets.draw_text_line(f"Session: {app_state.session}", 8, 150, theme.TEXT)
    widgets.draw_text_line("BLE: advertising...", 8, 200, theme.MUTED)
    display.show()


def render_status(app_state):
    accent = theme.accent_for_state(app_state.state)
    display.fill(theme.BG)
    widgets.draw_bar(0, 0, display.width(), 28, accent)
    widgets.draw_text_line("PulseScreen", 8, 8, theme.TEXT)
    widgets.draw_text_line(f"STATUS: {str(app_state.state).upper()}", 8, 50, theme.TEXT)
    widgets.draw_text_line(f"Doing: {app_state.doing}", 8, 80, theme.TEXT)
    widgets.draw_text_line(f"Model: {app_state.model}", 8, 110, theme.TEXT)
    if app_state.session:
        widgets.draw_text_line(f"Session: {app_state.session}", 8, 140, theme.TEXT)
    if app_state.message:
        widgets.draw_text_line(f"Msg: {app_state.message}", 8, 170, theme.MUTED)
    ts = app_state.ts if app_state.ts is not None else "-"
    widgets.draw_text_line(f"Last: {ts}", 8, 210, theme.MUTED)
    display.show()
