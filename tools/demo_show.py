#!/usr/bin/env python3
"""Cycle PulseScreen through every UI state so you can see it in action.

This is a hardware demo, not the OpenCode bridge. It connects over BLE and
writes a sequence of frames: WAITING -> RUNNING -> IDLE -> ERROR -> RUNNING.

Examples:
  # Auto-scan for PulseScreen, play two full cycles (about 25s)
  python3 tools/demo_show.py --cycles 2

  # Use a known address and hold each frame for 2s
  python3 tools/demo_show.py --address AA:BB:CC:DD:EE:FF --interval 2
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys

try:
    from bleak import BleakClient, BleakScanner
except Exception as e:  # pragma: no cover - only needed for live BLE
    print(f"bleak is required: pip install bleak ({e})", file=sys.stderr)
    raise

DEFAULT_NAME = "PulseScreen"
DEFAULT_CHAR_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
CHUNK = 20

MODEL = "opencode/deepseek-v4.1-flash-free"
SESSION = "demo"

# Each cycle makes the state accent and the big STATUS line change visibly.
FRAMES = [
    {
        "state": "waiting",
        "doing": "No active session",
        "model": "-",
        "session": "",
        "message": "gray = waiting",
        "ts": 1730000000,
    },
    {
        "state": "running",
        "doing": "Running demo: drawing the status screen",
        "model": MODEL,
        "session": SESSION,
        "message": "green = running",
        "ts": 1730000001,
    },
    {
        "state": "idle",
        "doing": "Finished the demo task",
        "model": MODEL,
        "session": SESSION,
        "message": "amber = idle",
        "ts": 1730000002,
    },
    {
        "state": "error",
        "doing": "Demo error state",
        "model": MODEL,
        "session": SESSION,
        "message": "red = error",
        "ts": 1730000003,
    },
    {
        "state": "running",
        "doing": "Editing firmware/ui/screens.py",
        "model": MODEL,
        "session": SESSION,
        "message": "back to running",
        "ts": 1730000004,
    },
]


async def scan_for(name, timeout=8.0):
    devices = await BleakScanner.discover(timeout=timeout)
    for d in devices:
        if d.name and name.lower() in d.name.lower():
            return d
    return None


async def connect(address, name):
    device = None
    if address:
        try:
            client = BleakClient(address, timeout=15.0)
            await client.connect()
            return client
        except Exception:
            device = await BleakScanner.find_device_by_address(address, timeout=8.0)
    else:
        device = await scan_for(name)
    if device is None:
        raise RuntimeError("PulseScreen not found; power it on and retry")
    client = BleakClient(device, timeout=15.0)
    await client.connect()
    return client


async def write_frame(client, char_uuid, frame):
    payload = json.dumps(frame, separators=(",", ":")).encode("utf-8")
    for i in range(0, len(payload), CHUNK):
        await client.write_gatt_char(char_uuid, payload[i : i + CHUNK], response=False)
        await asyncio.sleep(0.01)


async def run(args):
    client = await connect(args.address, args.name)
    print(f"connected; playing {args.cycles or 'infinite'} cycle(s)")
    try:
        cycle = 0
        while args.cycles == 0 or cycle < args.cycles:
            for frame in FRAMES:
                await write_frame(client, args.char, frame)
                print(f"  {frame['state']:<8} {frame['message']}")
                await asyncio.sleep(args.interval)
            cycle += 1
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="PulseScreen state demo")
    parser.add_argument("--address", help="BLE address (skips scan)")
    parser.add_argument("--name", default=DEFAULT_NAME, help="BLE name to scan for")
    parser.add_argument("--char", default=DEFAULT_CHAR_UUID, help="status characteristic UUID")
    parser.add_argument("--interval", type=float, default=2.5, help="seconds per state")
    parser.add_argument("--cycles", type=int, default=2, help="cycles to play (0 = forever)")
    args = parser.parse_args()
    try:
        return asyncio.run(run(args))
    except KeyboardInterrupt:
        print("\nStopped.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
