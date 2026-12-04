#!/usr/bin/env python3
"""OpenCode status adapter (scaffold).

Primary source: OpenCode local HTTP API (user directive). Fallback: file/JSON.
TODO: discover API base URL, auth, endpoints, and map fields to:
  {state, doing, model, session?, message?, ts?}
"""
import argparse
import json
from pathlib import Path


def fetch_from_file(path: str) -> dict:
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8"))


def fetch_from_opencode_http(api_base: str) -> dict:
    """TODO: implement HTTP calls to OpenCode local API."""
    raise NotImplementedError("OpenCode local HTTP API not wired yet. Set api_base and implement.")


def normalize(raw: dict) -> dict:
    """Normalize raw API/file data into PulseScreen schema."""
    # Minimal passthrough for now; refine after API inspection.
    return {
        "state": raw.get("state", "idle"),
        "doing": raw.get("doing", raw.get("title", "Unknown")),
        "model": raw.get("model", raw.get("modelName", "unknown")),
        "session": raw.get("session", raw.get("sessionId", "")),
        "message": raw.get("message", ""),
        "ts": raw.get("ts"),
    }


def main():
    parser = argparse.ArgumentParser(description="PulseScreen OpenCode adapter (scaffold)")
    parser.add_argument("--from-file", type=str, help="Read status JSON from file")
    parser.add_argument("--api-base", type=str, help="OpenCode local HTTP API base URL (TBD)")
    args = parser.parse_args()

    if args.from_file:
        raw = fetch_from_file(args.from_file)
    elif args.api_base:
        raw = fetch_from_opencode_http(args.api_base)
    else:
        print("Provide --from-file <path> or --api-base <url> (API not implemented yet).")
        return

    out = normalize(raw)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
