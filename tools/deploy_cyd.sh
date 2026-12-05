#!/usr/bin/env sh
# Deploy firmware/ contents to a MicroPython ESP32 (CYD) over mpremote.
#
# Usage:
#   tools/deploy_cyd.sh [/dev/ttyUSB0]
#
# Environment:
#   MPREMOTE   path to mpremote (default: mpremote)
#
# The device layout puts firmware/ contents at the filesystem root so
# main.py auto-runs on boot. Existing config.py/main.py are overwritten.
set -eu

PORT="${1:-/dev/ttyUSB0}"
MP="${MPREMOTE:-mpremote}"
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
FW="$ROOT/firmware"

if ! command -v "$MP" >/dev/null 2>&1; then
    echo "error: mpremote not found." >&2
    echo "Install it (python3 -m pip install mpremote) or set MPREMOTE=/path/to/mpremote." >&2
    exit 1
fi

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
cp "$FW/config.py" "$FW/main.py" "$STAGE/"
for d in app ble drivers ui lib; do
    cp -r "$FW/$d" "$STAGE/$d"
done
find "$STAGE" -name '__pycache__' -type d -prune -exec rm -rf {} +
find "$STAGE" -name '*.pyc' -delete

echo "Deploying $FW -> $PORT"

# Remove files from the abandoned WiFi build so stale modules cannot shadow
# the BLE implementation. Missing paths are fine.
"$MP" connect "$PORT" fs rm -r :net >/dev/null 2>&1 || true
"$MP" connect "$PORT" fs rm :secrets.py >/dev/null 2>&1 || true
"$MP" connect "$PORT" fs rm :app/protocol.py >/dev/null 2>&1 || true

for d in app ble drivers ui lib; do
    "$MP" connect "$PORT" fs mkdir ":$d" >/dev/null 2>&1 || true
done

"$MP" connect "$PORT" \
    cp "$STAGE/config.py" :config.py + \
    cp "$STAGE/main.py" :main.py + \
    cp -r "$STAGE/app/." :app/ + \
    cp -r "$STAGE/ble/." :ble/ + \
    cp -r "$STAGE/drivers/." :drivers/ + \
    cp -r "$STAGE/ui/." :ui/ + \
    cp -r "$STAGE/lib/." :lib/

echo "Resetting device..."
"$MP" connect "$PORT" reset
echo "Done. Serial console: 115200 baud (e.g. mpremote connect $PORT repl)."
