"""App state model."""


class AppState:
    def __init__(self):
        self.state = "waiting"  # waiting|idle|running|error|disconnected
        self.doing = "No active session"
        self.model = "-"
        self.session = ""
        self.message = "Waiting for OpenCode"
        self.ts = None
        self.ble_connected = False
