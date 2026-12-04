"""PulseScreen entrypoint (MicroPython).
Scaffold only: real display/BLE init to be implemented.
"""
from config import DEVICE_NAME


def main():
    print(f"[PulseScreen] booting as {DEVICE_NAME} (scaffold)")
    # TODO: init display, show WAITING screen
    # TODO: init BLE peripheral, advertise, handle writes
    while True:
        # TODO: main loop / idle
        pass


if __name__ == "__main__":
    main()
