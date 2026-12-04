#!/usr/bin/env python3
"""PulseScreen OpenCode status adapter.

Primary intent (per project): fetch status from OpenCode local HTTP API.
This scaffold provides multiple input modes so you can wire it to your setup:

Modes:
  1) --from-file status.json        Read normalized (or raw) JSON from a file
  2) --json '{"state":...}'         Read JSON from a string
  3) --cmd "..."                    Run a shell command that prints JSON to stdout
  4) --api-base URL                 Reserved for direct HTTP calls (TODO: implement once endpoints known)

Normalized output schema (PulseScreen):
  {
    "state": "waiting|idle|running|error|disconnected",
    "doing": "string (what it's doing)",
    "model": "string",
    "session": "string (optional)",
    "message": "string (optional)",
    "ts": number|string (optional)
  }
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict


ALLOWED_STATES = {"waiting", "idle", "running", "error", "disconnected"}


def normalize(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize various possible shapes into PulseScreen schema."""
    # If already in target shape, lightly validate/fill
    state = str(raw.get("state", "")).lower().strip()
    if state not in ALLOWED_STATES:
        # Try to infer
        status = str(raw.get("status", raw.get("phase", ""))).lower()
        if "run" in status or "busy" in status or "active" in status:
            state = "running"
        elif "error" in status or "fail" in status:
            state = "error"
        elif "idle" in status or "done" in status or "complete" in status:
            state = "idle"
        else:
            state = "waiting"

    doing = (
        raw.get("doing")
        or raw.get("title")
        or raw.get("current")
        or raw.get("activity")
        or raw.get("task")
        or raw.get("summary")
        or "Unknown"
    )
    model = raw.get("model") or raw.get("modelName") or raw.get("model_id") or raw.get("modelID") or "unknown"
    session = raw.get("session") or raw.get("sessionId") or raw.get("session_id") or ""
    message = raw.get("message") or raw.get("detail") or raw.get("error") or ""
    ts = raw.get("ts")
    if ts is None:
        ts = int(time.time())

    return {
        "state": state,
        "doing": str(doing)[:256],
        "model": str(model)[:128],
        "session": str(session)[:128],
        "message": str(message)[:256],
        "ts": ts,
    }


def load_from_file(path: str) -> Dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_from_json_str(s: str) -> Dict[str, Any]:
    return json.loads(s)


def load_from_cmd(cmd: str) -> Dict[str, Any]:
    proc = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed (exit {proc.returncode}): {proc.stderr.strip()}")
    out = proc.stdout.strip()
    if not out:
        raise RuntimeError("Command produced no output")
    return json.loads(out)


def load_from_api_base(api_base: str) -> Dict[str, Any]:
    """TODO: implement once OpenCode local HTTP API endpoints/fields are known."""
    raise NotImplementedError(
        "Direct --api-base HTTP fetch not implemented yet. "
        "Use --from-file, --json, or --cmd with 'opencode api ...' output for now."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="PulseScreen OpenCode adapter")
    parser.add_argument("--from-file", dest="from_file", type=str, help="Read JSON status from file")
    parser.add_argument("--json", dest="json_str", type=str, help="Read JSON status from string")
    parser.add_argument("--cmd", dest="cmd", type=str, help="Shell command that prints JSON to stdout")
    parser.add_argument("--api-base", dest="api_base", type=str, help="OpenCode local HTTP API base (TODO)")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print output JSON")
    parser.add_argument("--raw", action="store_true", help="Do not normalize; print input as-is (validated JSON)")
    args = parser.parse_args()

    try:
        if args.from_file:
            raw = load_from_file(args.from_file)
        elif args.json_str:
            raw = load_from_json_str(args.json_str)
        elif args.cmd:
            raw = load_from_cmd(args.cmd)
        elif args.api_base:
            raw = load_from_api_base(args.api_base)
        else:
            env_file = os.environ.get("OPENCODE_STATUS_FILE")
            if env_file and Path(env_file).exists():
                raw = load_from_file(env_file)
            else:
                print(
                    "No input provided. Use --from-file, --json, --cmd, or set OPENCODE_STATUS_FILE.\n"
                    "Example: python tools/opencode_status_adapter.py --from-file examples/status_running.json",
                    file=sys.stderr,
                )
                return 2

        out = raw if args.raw else normalize(raw)
        if args.pretty:
            print(json.dumps(out, indent=2))
        else:
            print(json.dumps(out))
        return 0
    except Exception as e:
        print(f"adapter error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
