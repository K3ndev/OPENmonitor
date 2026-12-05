"""BLE GATT server for PulseScreen (MicroPython).

Advertises as ``PulseScreen`` with one custom service that exposes a writable
status characteristic. The host companion writes UTF-8 JSON (see
``docs/protocol.md``); this module parses it and updates the UI.

Notes:
- Writes may arrive in chunks (default ATT MTU is small), so payloads are
  accumulated until they parse as JSON.
- On disconnect the screen switches to the WAITING screen and advertising
  restarts, so the companion can reconnect.
"""
import bluetooth
import time
from ble import protocol
from ui import renderer
import config

_IRQ_CENTRAL_CONNECT = 1
_IRQ_CENTRAL_DISCONNECT = 2
_IRQ_GATTS_WRITE = 3

_FLAG_WRITE = 0x0008
_FLAG_WRITE_NO_RESPONSE = 0x0004

_MAX_PAYLOAD = 1024
_BUF_TIMEOUT_MS = 2000  # drop a partial frame that never completes


class BLEStatusService:
    def __init__(self, name=config.DEVICE_NAME):
        self._ble = bluetooth.BLE()
        self._ble.active(True)
        self._ble.irq(self._irq)
        self._name = name
        self._conn_handle = None
        self._buf = b""
        self._buf_ms = 0

        service_uuid = bluetooth.UUID(config.BLE_SERVICE_UUID)
        char_uuid = bluetooth.UUID(config.BLE_CHAR_STATUS_UUID)

        service = (
            service_uuid,
            (
                (char_uuid, _FLAG_WRITE | _FLAG_WRITE_NO_RESPONSE),
            ),
        )
        ((self._char_handle,),) = self._ble.gatts_register_services((service,))
        self._advertise()

    # -- advertising -------------------------------------------------------
    def _advertise(self):
        try:
            name = self._name.encode()
            # Flags (LE general discoverable, BR/EDR not supported) + name.
            adv = bytearray(b"\x02\x01\x06")
            adv += bytes((len(name) + 1, 0x09)) + name
            self._ble.gap_advertise(100_000, adv_data=adv)
            print("[ble] advertising as {}".format(self._name))
        except Exception as e:
            print("[ble] advertise error:", e)

    def _set_connected(self, connected):
        try:
            renderer.get_state().ble_connected = connected
            renderer.render()
        except Exception as e:
            print("[ble] state update error:", e)

    # -- IRQ ---------------------------------------------------------------
    def _irq(self, event, data):
        if event == _IRQ_CENTRAL_CONNECT:
            self._conn_handle, _, _ = data
            print("[ble] central connected")
            self._buf = b""
            self._set_connected(True)

        elif event == _IRQ_CENTRAL_DISCONNECT:
            self._conn_handle = None
            print("[ble] central disconnected")
            self._buf = b""
            try:
                renderer.apply_status({
                    "state": "waiting",
                    "doing": "Waiting for adapter",
                    "model": renderer.get_state().model or "-",
                    "session": renderer.get_state().session or "",
                    "message": "BLE disconnected",
                    "ts": None,
                })
            except Exception as e:
                print("[ble] state update error:", e)
            self._set_connected(False)
            self._advertise()

        elif event == _IRQ_GATTS_WRITE:
            _conn_handle, value_handle = data
            try:
                chunk = bytes(self._ble.gatts_read(value_handle))
                if not chunk:
                    return
                self._buf += chunk
                self._buf_ms = time.ticks_ms()
                if len(self._buf) > _MAX_PAYLOAD:
                    print("[ble] payload too large, dropping")
                    self._buf = b""
                    return

                ok, result = protocol.parse_status(self._buf)
                if ok:
                    self._buf = b""
                    print("[ble] status updated: {}".format(result.get("state")))
                    renderer.apply_status(result)
                elif result != "bad payload":
                    # Valid JSON but wrong/missing fields: report and clear.
                    self._buf = b""
                    print("[ble] bad status: {}".format(result))
                    renderer.apply_status({
                        "state": "error",
                        "doing": renderer.get_state().doing or "-",
                        "model": renderer.get_state().model or "-",
                        "message": result,
                        "ts": None,
                    })
                elif self._looks_complete(self._buf):
                    # A frame boundary was reached but it is not valid JSON.
                    self._buf = b""
                    print("[ble] bad payload")
                    renderer.apply_status({
                        "state": "error",
                        "doing": renderer.get_state().doing or "-",
                        "model": renderer.get_state().model or "-",
                        "message": "bad payload",
                        "ts": None,
                    })
                # else: incomplete JSON so far -> wait for the next chunk.
            except Exception as e:
                print("[ble] write handler error:", e)

    @staticmethod
    def _looks_complete(buf):
        tail = buf.rstrip()
        return tail.endswith(b"}") or tail.endswith(b"]")

    def step(self):
        # Drop a partial frame if the host stopped mid-message.
        if self._buf and time.ticks_diff(time.ticks_ms(), self._buf_ms) > _BUF_TIMEOUT_MS:
            print("[ble] dropping stale partial frame")
            self._buf = b""
