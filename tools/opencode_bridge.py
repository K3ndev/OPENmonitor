#!/usr/bin/env python3
"""PulseScreen <-> OpenCode local HTTP API bridge (BLE transport).

Reads the active OpenCode session from the local server API and pushes a
normalized status frame to the PulseScreen CYD over **Bluetooth LE**.

The OpenCode API is the source of truth (basic auth from
``~/.local/state/opencode/service.json``); BLE is only the transport to the
display. The firmware renders state / doing / model / session.

Mapping:
  state   : running/busy -> running ; idle/succeeded -> idle ; failed/error -> error
  doing   : latest activity (tool command / file / search / thinking) or session title
  model   : providerID/model-id
  session : short session id
  message : short hint (thinking / last outcome / idle)
  ts      : last updated (ms -> s)

Examples:
  # Find the device and run forever (default interval 2s). If the device is
  # not powered on yet, keep scanning until it appears.
  python3 tools/opencode_bridge.py

  # Use a known address, push every 2s even if unchanged
  python3 tools/opencode_bridge.py --address AA:BB:CC:DD:EE:FF --interval 2 --always

  # Print the mapped frame without touching BLE (no device needed)
  python3 tools/opencode_bridge.py --dry-run --once

  # Just list nearby PulseScreen devices
  python3 tools/opencode_bridge.py --scan

The bridge re-reads ``~/.local/state/opencode/service.json`` when it changes,
so it survives OpenCode restarts (the port and password change each time).
Install it as a systemd user service with ``tools/install_autostart.sh``.

Env:
  OPENCODE_SESSION_ID   stick to this session instead of the active one
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

try:
    from bleak import BleakClient, BleakScanner
except Exception:  # pragma: no cover - only needed for live BLE
    BleakClient = None
    BleakScanner = None

SERVICE_STATE = Path(os.path.expanduser("~/.local/state/opencode/service.json"))
CACHE_DIR = Path(
    os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache"))
) / "pulsescreen"
ADDRESS_FILE = CACHE_DIR / "last_address"
DEFAULT_OPENCODE = "http://127.0.0.1:49374"
DEFAULT_USER = "opencode"
DEFAULT_INTERVAL = 2.0
DEFAULT_NAME = "PulseScreen"
# Must match firmware/config.py and docs/protocol.md.
DEFAULT_CHAR_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
CHUNK = 20  # conservative ATT payload size


# ---------------------------------------------------------------------------
# OpenCode API
# ---------------------------------------------------------------------------
class OpenCodeAPI:
    """Client for the local OpenCode HTTP API.

    OpenCode picks a new port and password each time it starts, so
    ``service.json`` is re-read whenever it changes. That is what lets the
    bridge run as a long-lived service across OpenCode restarts.
    """

    def __init__(self, state_path=None):
        self.state_path = Path(state_path or SERVICE_STATE)
        self.url = DEFAULT_OPENCODE
        self.password = None
        self._mtime = None
        self._missing_logged = False

    def refresh(self):
        """Reload the service file if it changed (or appeared) since last time."""
        try:
            st = self.state_path.stat()
        except OSError:
            if not self._missing_logged:
                print(
                    f"[opencode] {self.state_path} not found; "
                    f"using {self.url}",
                    file=sys.stderr,
                )
                self._missing_logged = True
            return
        self._missing_logged = False
        if st.st_mtime_ns == self._mtime:
            return
        try:
            cfg = json.loads(self.state_path.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[opencode] cannot read {self.state_path}: {e}", file=sys.stderr)
            return
        url = (cfg.get("url") or DEFAULT_OPENCODE).rstrip("/")
        password = cfg.get("password")
        changed = url != self.url or password != self.password
        self.url = url
        self.password = password
        self._mtime = st.st_mtime_ns
        if changed:
            print(f"[opencode] API at {self.url}")

    def get(self, path):
        self.refresh()
        req = urllib.request.Request(f"{self.url}{path}")
        if self.password:
            token = base64.b64encode(
                f"{DEFAULT_USER}:{self.password}".encode()
            ).decode()
            req.add_header("Authorization", f"Basic {token}")
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode())


def fetch_active_session(api, prefer_id=None):
    """Return (session_id, session_detail) for the active session."""
    body = api.get("/api/session/active")
    active = body.get("data", {})
    if prefer_id and prefer_id in active:
        sid = prefer_id
    elif active:
        sid = next(iter(active))
    else:
        return None, None
    detail = api.get(f"/api/session/{sid}")
    data = detail.get("data", {})
    # The detail payload has no live status; the active map carries it.
    entry = active[sid]
    data["activeType"] = entry.get("type") if isinstance(entry, dict) else entry
    return sid, data


def fetch_latest_message(api, sid):
    body = api.get(f"/api/session/{sid}/message?limit=1")
    data = body.get("data") or []
    return data[-1] if data else None


def _short(s, n=64):
    s = " ".join(str(s or "").split())
    return s[:n]


def describe_activity(message):
    """Turn the latest assistant message into a short 'doing' line."""
    if not message:
        return None
    contents = message.get("content") or []
    for c in reversed(contents):
        if c.get("type") != "tool":
            continue
        name = (c.get("name") or "tool").lower()
        state = c.get("state") or {}
        inp = state.get("input") or {}
        if name == "shell":
            return "shell: " + _short(inp.get("command"), 64)
        if name in ("edit", "write", "patch", "multiedit", "apply_patch"):
            return name + ": " + _short(inp.get("path") or inp.get("filePath"), 64)
        if name in ("read", "view"):
            return "read: " + _short(inp.get("path") or inp.get("filePath"), 64)
        if name in ("grep", "search", "glob", "find"):
            return name + ": " + _short(inp.get("pattern") or inp.get("query"), 56)
        if name in ("webfetch", "websearch", "fetch"):
            return name + ": " + _short(inp.get("url") or inp.get("query"), 56)
        if name in ("task", "agent"):
            return "agent: " + _short(inp.get("description") or inp.get("prompt"), 56)
        return name
    for c in reversed(contents):
        if c.get("type") == "reasoning":
            text = _short(c.get("text"), 64)
            if text:
                return "thinking: " + text
        if c.get("type") == "text":
            text = _short(c.get("text"), 80)
            if text:
                return text
    return None


def map_to_pulsescreen(session, activity=None, activity_fresh=False):
    """Map an OpenCode session dict to a PulseScreen status frame."""
    if not session:
        return {
            "state": "waiting",
            "doing": "No OpenCode session",
            "model": "-",
            "session": "",
            "message": "No active session on OpenCode API",
            "ts": int(time.time()),
        }

    state_type = (session.get("activeType") or session.get("type") or "").lower()
    outcome = (session.get("outcome") or "").lower()
    title = session.get("title") or "Untitled session"
    model_obj = session.get("model") or {}
    model_id = model_obj.get("id") or "-"
    provider = model_obj.get("providerID") or ""
    model = f"{provider}/{model_id}" if provider else str(model_id)
    sid = session.get("id") or ""
    updated_ms = ((session.get("time") or {}).get("updated")) or 0
    busy_ms = ((session.get("time") or {}).get("busy")) or 0
    now_ms = time.time() * 1000

    # Live status wins: if the active map says running, it is running even if
    # the last completed run failed.
    if state_type in ("running", "busy"):
        state = "running"
    elif state_type in ("idle",) or outcome in ("succeeded", "idle"):
        state = "idle"
    elif outcome in ("failed", "error") or state_type in ("error",):
        state = "error"
    else:
        state = "waiting"

    if state == "running":
        doing = activity or title
        if activity_fresh:
            message = "thinking..."
        elif outcome:
            message = f"last: {outcome}"
        else:
            message = "working"
    elif state == "idle":
        doing = activity or title
        message = f"last: {outcome}" if outcome else "idle"
    elif state == "error":
        doing = title
        message = outcome or "error"
    else:
        doing = title
        message = "waiting"

    short_sid = sid.split("_")[-1][:8] if "_" in sid else sid[:8]

    return {
        "state": state,
        "doing": doing[:256],
        "model": model[:128],
        "session": short_sid,
        "message": message[:256],
        "ts": int(updated_ms // 1000) if updated_ms else int(time.time()),
    }


def build_frame(api, prefer_id=None):
    sid, session = fetch_active_session(api, prefer_id)
    activity = None
    fresh = False
    if sid and session and (session.get("activeType") or "").lower() in ("running", "busy"):
        try:
            latest = fetch_latest_message(api, sid)
            activity = describe_activity(latest)
            created = ((latest or {}).get("time") or {}).get("created") or 0
            fresh = bool(created) and (time.time() * 1000 - created) < 30000
        except Exception as e:
            print(f"  (activity fetch failed: {e})", file=sys.stderr)
    return map_to_pulsescreen(session, activity, fresh)


# ---------------------------------------------------------------------------
# BLE transport
# ---------------------------------------------------------------------------
def load_cached_address():
    try:
        return ADDRESS_FILE.read_text(encoding="utf-8").strip() or None
    except OSError:
        return None


def save_cached_address(address):
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        ADDRESS_FILE.write_text(address + "\n", encoding="utf-8")
    except OSError as e:
        print(f"[ble] could not save address: {e}", file=sys.stderr)


def _bluetoothctl(*args):
    exe = shutil.which("bluetoothctl")
    if not exe:
        return None
    try:
        return subprocess.run(
            [exe, *args], capture_output=True, text=True, timeout=10
        )
    except Exception:
        return None


def known_addresses(name):
    """Addresses BlueZ remembers whose name/alias matches (Linux only)."""
    proc = _bluetoothctl("devices")
    if not proc or proc.returncode != 0:
        return []
    found = []
    for line in proc.stdout.splitlines():
        # Format: "Device AA:BB:CC:DD:EE:FF Some Alias"
        parts = line.split(None, 2)
        if len(parts) >= 2 and parts[0] == "Device":
            alias = parts[2] if len(parts) >= 3 else ""
            if name.lower() in alias.lower():
                found.append(parts[1])
    return found


def clear_stale_link(name, extra=None):
    """Disconnect a BlueZ link left behind by a crashed bridge.

    The CYD is a peripheral: while BlueZ still holds a connection it does not
    advertise, so a restarted bridge would otherwise scan forever. Best effort
    only; harmless when nothing is connected.
    """
    addresses = set(known_addresses(name))
    cached = load_cached_address()
    if cached:
        addresses.add(cached)
    if extra:
        addresses.add(extra)
    for address in sorted(addresses):
        proc = _bluetoothctl("disconnect", address)
        if proc and "successful" in (proc.stdout + proc.stderr).lower():
            print(f"[ble] cleared stale link to {address}")


async def scan_for(name, timeout=8.0, verbose=True):
    devices = await BleakScanner.discover(timeout=timeout)
    matches = [d for d in devices if d.name and name.lower() in d.name.lower()]
    if matches:
        for d in matches:
            print(f"  found {d.name!r} [{d.address}]")
        return matches[0].address
    if verbose:
        print("No matching device. Nearby devices:")
        for d in devices:
            print(f"  - {d.name!r} [{d.address}]")
    return None


class BleLink:
    """Persistent BLE connection with automatic reconnect."""

    def __init__(self, address, char_uuid):
        self.address = address
        self.char_uuid = char_uuid
        self.client = None

    async def _connect(self):
        if BleakClient is None:
            raise RuntimeError("bleak is not installed: pip install bleak")
        self.client = BleakClient(self.address, timeout=10.0)
        try:
            await self.client.connect()
        except Exception as first:
            # BlueZ may not know the address after a reboot or `remove`.
            # Scan once to populate its cache, then retry.
            try:
                await self.client.disconnect()
            except Exception:
                pass
            device = await BleakScanner.find_device_by_address(
                self.address, timeout=10.0
            )
            if device is None:
                raise first
            self.client = BleakClient(device, timeout=10.0)
            await self.client.connect()
        print(f"[ble] connected to {self.address}")

    async def _disconnect(self):
        if self.client is not None:
            try:
                await self.client.disconnect()
            except Exception:
                pass
            self.client = None

    async def push(self, payload):
        if self.client is None or not self.client.is_connected:
            await self._connect()
        try:
            for i in range(0, len(payload), CHUNK):
                await self.client.write_gatt_char(
                    self.char_uuid, payload[i : i + CHUNK], response=False
                )
                await asyncio.sleep(0.01)
        except Exception:
            await self._disconnect()
            raise


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def fingerprint(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


async def run(args):
    if args.scan:
        if BleakScanner is None:
            print("bleak is required for --scan: pip install bleak", file=sys.stderr)
            return 2
        await scan_for(args.name, args.scan_timeout)
        return 0

    if not args.dry_run and not args.once:
        # A previous bridge may have been killed and left a BlueZ connection
        # open; the CYD then never advertises and the scan would wait forever.
        clear_stale_link(args.name, extra=args.address)

    address = args.address
    if not args.dry_run and not address:
        if BleakScanner is None:
            print("bleak is required: pip install bleak", file=sys.stderr)
            return 2
        print(f"Scanning for BLE device {args.name!r} ...")
        address = await scan_for(args.name, args.scan_timeout)
        while not address:
            if args.once or args.no_wait:
                print("No PulseScreen found. Power it on and retry.", file=sys.stderr)
                return 2
            # Service mode: keep waiting until the CYD is powered on and
            # advertising. The firmware re-advertises after every disconnect,
            # so this also covers a display that was rebooted.
            print(f"Waiting for {args.name!r} ... (Ctrl-C to stop)")
            await asyncio.sleep(5)
            address = await scan_for(args.name, args.scan_timeout, verbose=False)

    api = OpenCodeAPI()
    api.refresh()
    print(f"OpenCode API: {api.url}")
    if address:
        save_cached_address(address)
        print(f"BLE device:   {address}")
    prefer_id = os.environ.get("OPENCODE_SESSION_ID")
    if prefer_id:
        print(f"Tracking:     {prefer_id}")

    link = None if args.dry_run else BleLink(address, args.char)
    last_fp = None
    last_ble_error = None
    last_api_error = None
    last_unchanged_log = 0.0
    pushes = 0

    try:
        while True:
            try:
                obj = build_frame(api, prefer_id)
                last_api_error = None
            except Exception as e:
                # OpenCode may not be running yet (e.g. the service starts at
                # boot before login); only log when the error changes.
                msg = str(e)
                if msg != last_api_error:
                    print(
                        f"[{time.strftime('%H:%M:%S')}] opencode api error: {msg}",
                        file=sys.stderr,
                    )
                    last_api_error = msg
                obj = None

            if obj is not None:
                fp = fingerprint(obj)
                if args.always or fp != last_fp:
                    line = (
                        f"state={obj.get('state'):<8} doing={obj.get('doing')!r} "
                        f"model={obj.get('model')!r} session={obj.get('session')!r}"
                    )
                    if args.dry_run:
                        print(json.dumps(obj))
                    else:
                        try:
                            payload = json.dumps(obj, separators=(",", ":")).encode("utf-8")
                            await link.push(payload)
                            last_fp = fp
                            last_ble_error = None
                            pushes += 1
                            print(f"[{time.strftime('%H:%M:%S')}] pushed {line}")
                        except Exception as e:
                            # The CYD may be off or out of range; keep trying
                            # quietly instead of logging every interval.
                            msg = str(e)
                            if msg != last_ble_error:
                                print(
                                    f"[{time.strftime('%H:%M:%S')}] waiting for device: {msg}",
                                    file=sys.stderr,
                                )
                                last_ble_error = msg
                else:
                    now = time.time()
                    if now - last_unchanged_log >= 30:
                        print(f"[{time.strftime('%H:%M:%S')}] unchanged (pushes={pushes})")
                        last_unchanged_log = now

            if args.once:
                return 0
            await asyncio.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped.")
        return 0
    finally:
        if link is not None:
            await link._disconnect()


def main() -> int:
    parser = argparse.ArgumentParser(description="OpenCode -> PulseScreen BLE bridge")
    parser.add_argument("--address", help="BLE address of PulseScreen (skips scan)")
    parser.add_argument("--name", default=DEFAULT_NAME, help="BLE device name to scan for")
    parser.add_argument("--char", default=DEFAULT_CHAR_UUID, help="status characteristic UUID")
    parser.add_argument("--interval", type=float, default=DEFAULT_INTERVAL, help="poll interval seconds")
    parser.add_argument("--always", action="store_true", help="push every interval even if unchanged")
    parser.add_argument("--once", action="store_true", help="push one frame and exit")
    parser.add_argument(
        "--no-wait",
        action="store_true",
        help="exit if no device is found instead of waiting for one",
    )
    parser.add_argument("--dry-run", action="store_true", help="print the mapped frame, no BLE")
    parser.add_argument("--scan", action="store_true", help="list nearby PulseScreen devices")
    parser.add_argument("--scan-timeout", type=float, default=8.0)
    args = parser.parse_args()

    # Let SIGTERM run the finally block so the BLE link is closed cleanly
    # (otherwise BlueZ keeps the connection open and the device stops
    # advertising after the bridge is killed).
    def _sigterm(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, _sigterm)
    try:
        return asyncio.run(run(args))
    except KeyboardInterrupt:
        # SIGTERM raises this from the event loop; cleanup already ran in run().
        print("\nStopped.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
