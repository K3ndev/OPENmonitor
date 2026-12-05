#!/usr/bin/env python3
"""PulseScreen BLE sender (scaffold -> usable).

Requires: pip install bleak

Examples:
  python tools/ble_sender_sim.py --scan
  python tools/ble_sender_sim.py --address AA:BB:CC:DD:EE:FF --payload '{"state":"running","doing":"x","model":"y"}'
  python tools/ble_sender_sim.py --name PulseScreen --from-file examples/status_running.json
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

try:
    from bleak import BleakClient, BleakScanner
except Exception as e:
    print(f"bleak is required: pip install bleak ({e})", file=sys.stderr)
    raise

# Must match firmware/config.py and docs/protocol.md (draft)
DEFAULT_DEVICE_NAME = "PulseScreen"
DEFAULT_CHAR_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
CHUNK = 20  # conservative ATT payload size; firmware reassembles chunks


async def scan_for(name: str, timeout: float = 8.0):
    print(f"Scanning for BLE devices (timeout={timeout}s)...")
    devices = await BleakScanner.discover(timeout=timeout)
    found = []
    for d in devices:
        dname = d.name or ""
        if name.lower() in dname.lower():
            found.append(d)
    if not found:
        print("No devices matched. Found devices:")
        for d in devices:
            print(f"  - {d.name!r} [{d.address}]")
        return None
    print("Matched devices:")
    for d in found:
        print(f"  - {d.name!r} [{d.address}]")
    return found[0].address


async def send(address: str, char_uuid: str, payload: bytes):
    client = BleakClient(address, timeout=15.0)
    try:
        await client.connect()
    except Exception as first:
        # BlueZ may not know the address after a reboot; scan to populate it.
        try:
            await client.disconnect()
        except Exception:
            pass
        device = await BleakScanner.find_device_by_address(address, timeout=10.0)
        if device is None:
            raise first
        client = BleakClient(device, timeout=15.0)
        await client.connect()
    try:
        if not client.is_connected:
            print("Failed to connect", file=sys.stderr)
            return 1
        print(f"Connected to {address}. Writing to {char_uuid} ...")
        for i in range(0, len(payload), CHUNK):
            await client.write_gatt_char(
                char_uuid, payload[i : i + CHUNK], response=False
            )
            await asyncio.sleep(0.01)
        print(f"Wrote payload ({len(payload)} bytes in {-(-len(payload) // CHUNK)} chunks).")
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="PulseScreen BLE sender")
    parser.add_argument("--scan", action="store_true", help="Scan for device by --name")
    parser.add_argument("--name", type=str, default=DEFAULT_DEVICE_NAME, help="Device name substring to scan for")
    parser.add_argument("--address", type=str, help="BLE device address (MAC on Linux)")
    parser.add_argument("--char", type=str, default=DEFAULT_CHAR_UUID, help="Characteristic UUID to write")
    parser.add_argument("--payload", type=str, help="JSON payload string")
    parser.add_argument("--from-file", type=str, help="Read JSON payload from file")
    args = parser.parse_args()

    if args.scan:
        addr = asyncio.run(scan_for(args.name))
        if not addr:
            return 2
        print(f"\nUse: --address {addr}")
        return 0

    if not args.address:
        print("Provide --address or use --scan first.", file=sys.stderr)
        return 2

    if args.from_file:
        data = Path(args.from_file).read_text(encoding="utf-8")
    elif args.payload:
        data = args.payload
    else:
        print("Provide --payload or --from-file.", file=sys.stderr)
        return 2

    # Validate JSON
    try:
        obj = json.loads(data)
    except Exception as e:
        print(f"Invalid JSON: {e}", file=sys.stderr)
        return 2
    payload = json.dumps(obj, separators=(",", ":")).encode("utf-8")

    return asyncio.run(send(args.address, args.char, payload))


if __name__ == "__main__":
    raise SystemExit(main())
