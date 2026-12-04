"""PulseScreen entrypoint (MicroPython)."""
import time
from drivers import display
from ui import renderer
from ble.ble_service import BLEStatusService


def main():
    print("[PulseScreen] booting...")
    ok = display.init_display()
    if not ok:
        print("[PulseScreen] display init failed; continuing with logs only.")
    # Show initial waiting screen
    renderer.apply_status({
        "state": "waiting",
        "doing": "No active session",
        "model": "-",
        "session": "",
        "message": "Waiting for BLE/adapter",
        "ts": None,
    })

    ble = None
    try:
        ble = BLEStatusService()
    except Exception as e:
        print("[PulseScreen] BLE init failed:", e)

    while True:
        try:
            if ble:
                ble.step()
        except Exception as e:
            print("[PulseScreen] loop error:", e)
        time.sleep_ms(200)


if __name__ == "__main__":
    main()
