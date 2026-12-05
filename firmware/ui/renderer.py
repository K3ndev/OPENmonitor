"""Renderer entrypoint."""
from app.state import AppState
from ui import screens


_state_obj = None


def get_state():
    global _state_obj
    if _state_obj is None:
        _state_obj = AppState()
    return _state_obj


def render():
    st = get_state()
    if st.state in ("waiting", "disconnected"):
        screens.render_waiting(st)
    else:
        screens.render_status(st)


def apply_status(data: dict, redraw: bool = True):
    st = get_state()
    st.state = data.get("state", st.state)
    st.doing = data.get("doing", st.doing)
    st.model = data.get("model", st.model)
    st.session = data.get("session", st.session)
    st.message = data.get("message", st.message)
    st.ts = data.get("ts", st.ts)
    if redraw:
        render()
