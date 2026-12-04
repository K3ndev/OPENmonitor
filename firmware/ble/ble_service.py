"""BLE GATT server for PulseScreen (MicroPython).
Implements a custom service with a writable characteristic that receives JSON status.
This is a best-effort implementation using micropython bluetooth (BLE). API varies by firmware;
if it fails, logs will show what to adjust.
"""
import bluetooth
from ble import protocol
from ui import renderer
import config

_IRQ_CENTRAL_CONNECT = 1
_IRQ_CENTRAL_DISCONNECT = 2
_IRQ_GATTS_WRITE = 3

_FLAG_WRITE = 0x0008
_FLAG_WRITE_NO_RESPONSE = 0x0004


class BLEStatusService:
    def __init__(self, name=config.DEVICE_NAME):
        self._ble = bluetooth.BLE()
        self._ble.active(True)
        self._ble.irq(self._irq)
        self._name = name
        self._conn_handle = None
        self._payload_buf = bytearray()

        # Build UUIDs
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

    def _advertise(self):
        try:
            name = self._name.encode()
            # Simple advertising payload: flags + name
            adv = bytearray(b"\x02\x01\x06")
            adv += bytes((len(name) + 1, 0x09)) + name
            self._ble.gap_advertise(100_000, adv_data=adv)
            print(f"[ble] advertising as {self._name}")
        except Exception as e:
            print("[ble] advertise error:", e)

    def _irq(self, event, data):
        if event == _IRQ_CENTRAL_CONNECT:
            self._conn_handle, _, _ = data
            print("[ble] central connected")
        elif event == _IRQ_CENTRAL_DISCONNECT:
            self._conn_handle = None
            print("[ble] central disconnected")
            # show waiting
            try:
                renderer.apply_status({
                    "state": "disconnected",
                    "doing": "Waiting for connection",
                    "model": renderer.get_state().model or "-",
                    "message": "BLE disconnected",
                    "ts": None,
                })
            except Exception as e:
                print("[ble] state update error:", e)
            self._advertise()
        elif event == _IRQ_GATTS_WRITE:
            conn_handle, value_handle = data
            try:
                val = self._ble.gatts_read(value_handle)
                ok, result = protocol.parse_status(bytes(val))
                if ok:
                    print("[ble] status updated:", result.get("state"))
                    renderer.apply_status(result)
                else:
                    print("[ble] bad status:", result)
                    renderer.apply_status({
                        "state": "error",
                        "doing": renderer.get_state().doing or "-",
                        "model": renderer.get_state().model or "-",
                        "message": result,
                        "ts": None,
                    })
            except Exception as e:
                print("[ble] write handler error:", e)

    def step(self):
        # placeholder for any polling needs
        pass
