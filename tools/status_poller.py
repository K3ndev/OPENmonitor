#!/usr/bin/env python3
"""Poll status from adapter sources and push to PulseScreen over BLE (loop).

This is the recommended "run alongside OpenCode" bridge:
- It gets normalized JSON via opencode_status_adapter.py logic (or a command)
- It writes to BLE when changed (or always if --always)

Examples:
  # From file (manual/testing)
  python tools/status_poller.py --address XX:XX:XX:XX:XX:XX --from-file /tmp/pulsescreen_status.json --interval 2

  # From a command that prints normalized JSON
  python tools/status_poller.py --address XX:XX:XX:XX:XX:XX --cmd "python tools/opencode_status_adapter.py --from-file examples/status_running.json" --interval 2
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import signal
import subprocess
import sys
import time
from pathlib import Path

try:
    from bleak import BleakClient, BleakScanner
except Exception as e:
    print(f"bleak is required: pip install bleak ({e})", file=sys.stderr)
    raise

DEFAULT_CHAR_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
CHUNK = 20  # conservative ATT payload size; firmware reassembles chunks


def load_json_from_file(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_json_from_cmd(cmd: str) -> dict:
    proc = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"cmd failed ({proc.returncode}): {proc.stderr.strip()[:200]}")
    out = proc.stdout.strip()
    if not out:
        raise RuntimeError("cmd produced no output")
    return json.loads(out)


def fingerprint(obj: dict) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


async def connect(address: str):
    """Connect, scanning once if BlueZ does not know the address yet."""
    client = BleakClient(address, timeout=10.0)
    try:
        await client.connect()
        return client
    except Exception as first:
        try:
            await client.disconnect()
        except Exception:
            pass
        device = await BleakScanner.find_device_by_address(address, timeout=10.0)
        if device is None:
            raise first
        client = BleakClient(device, timeout=10.0)
        await client.connect()
        return client


async def push_loop(address: str, char_uuid: str, get_obj, interval: float, always: bool):
    last_fp = None
    while True:
        try:
            obj = get_obj()
            fp = fingerprint(obj)
            if always or fp != last_fp:
                payload = json.dumps(obj, separators=(",", ":")).encode("utf-8")
                try:
                    client = await connect(address)
                    try:
                        if client.is_connected:
                            for i in range(0, len(payload), CHUNK):
                                await client.write_gatt_char(
                                    char_uuid, payload[i : i + CHUNK], response=False
                                )
                                await asyncio.sleep(0.01)
                            print(f"[{time.strftime('%H:%M:%S')}] pushed state={obj.get('state')} doing={str(obj.get('doing'))[:40]!r}")
                            last_fp = fp
                        else:
                            print(f"[{time.strftime('%H:%M:%S')}] not connected")
                    finally:
                        try:
                            await client.disconnect()
                        except Exception:
                            pass
                except Exception as e:
                    print(f"[{time.strftime('%H:%M:%S')}] BLE push failed: {e}", file=sys.stderr)
            else:
                print(f"[{time.strftime('%H:%M:%S')}] unchanged, skip")
        except Exception as e:
            print(f"[{time.strftime('%H:%M:%S')}] get/publish error: {e}", file=sys.stderr)
        await asyncio.sleep(interval)


def main() -> int:
    parser = argparse.ArgumentParser(description="PulseScreen status poller -> BLE")
    parser.add_argument("--address", required=True, help="BLE address of PulseScreen")
    parser.add_argument("--char", default=DEFAULT_CHAR_UUID, help="Status characteristic UUID")
    parser.add_argument("--from-file", dest="from_file", help="Read status JSON from file each cycle")
    parser.add_argument("--cmd", dest="cmd", help="Shell command that prints status JSON each cycle")
    parser.add_argument("--interval", type=float, default=2.0, help="Poll interval seconds")
    parser.add_argument("--always", action="store_true", help="Push even if unchanged")
    args = parser.parse_args()

    if args.from_file:
        def get_obj():
            return load_json_from_file(args.from_file)
    elif args.cmd:
        def get_obj():
            return load_json_from_cmd(args.cmd)
    else:
        print("Provide --from-file or --cmd", file=sys.stderr)
        return 2

    try:
        def _sigterm(_signum, _frame):
            raise KeyboardInterrupt

        signal.signal(signal.SIGTERM, _sigterm)
        asyncio.run(push_loop(args.address, args.char, get_obj, args.interval, args.always))
    except KeyboardInterrupt:
        print("\nStopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
