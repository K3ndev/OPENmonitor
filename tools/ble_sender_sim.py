#!/usr/bin/env python3
"""BLE sender simulator for PulseScreen (scaffold).

TODO:
- Scan/connect to device named 'PulseScreen'
- Write JSON payloads to the status characteristic UUID from docs/protocol.md
"""
import argparse
import json


def main():
    parser = argparse.ArgumentParser(description="PulseScreen BLE sender (scaffold)")
    parser.add_argument("--scan", action="store_true", help="Scan for PulseScreen device")
    parser.add_argument("--payload", type=str, help="JSON payload string to send")
    args = parser.parse_args()

    if args.scan:
        print("TODO: implement BLE scan with bleak")
        return

    if args.payload:
        # Validate JSON locally
        obj = json.loads(args.payload)
        print("TODO: send to device:", obj)
        return

    print("No action. Use --scan or --payload '<json>'.")


if __name__ == "__main__":
    main()
