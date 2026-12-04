#!/usr/bin/env python3
"""Generate a normalized-ish PulseScreen status JSON from local environment hints.

This is a best-effort helper (no OpenCode HTTP API dependency). It uses:
- OPENCODE_SESSION_ID if present
- optional --model, --doing, --state overrides

Useful to quickly test the full chain while API mapping is TBD.
"""
from __future__ import annotations

import argparse
import json
import os
import time


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", default="running")
    parser.add_argument("--doing", default="OpenCode session active")
    parser.add_argument("--model", default="unknown")
    parser.add_argument("--session", default=os.environ.get("OPENCODE_SESSION_ID", ""))
    parser.add_argument("--message", default="")
    parser.add_argument("--out", default="", help="Write to file instead of stdout")
    args = parser.parse_args()

    obj = {
        "state": args.state,
        "doing": args.doing,
        "model": args.model,
        "session": args.session,
        "message": args.message,
        "ts": int(time.time()),
    }
    s = json.dumps(obj, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(s + "\n")
        print(f"wrote {args.out}")
    else:
        print(s)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
