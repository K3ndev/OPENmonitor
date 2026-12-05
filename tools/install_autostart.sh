#!/usr/bin/env bash
# Install (or remove) the PulseScreen bridge as a systemd --user service.
#
# Once installed, the bridge starts with your session and keeps running in the
# background. It scans for the CYD named "PulseScreen", connects as soon as the
# display is powered on, pushes status changes, and reconnects automatically
# after a display reboot or an OpenCode restart.
#
# The CYD is the BLE peripheral: it advertises, and this host connects to it.
# "Auto-connect" therefore means the host service waits for the display.
#
# Usage:
#   tools/install_autostart.sh              # install + start
#   tools/install_autostart.sh --linger     # also run without an active login
#   tools/install_autostart.sh --uninstall  # disable + remove
#   tools/install_autostart.sh --python /path/to/python
#
# Logs:
#   journalctl --user -u pulsescreen-bridge.service -f

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UNIT_NAME="pulsescreen-bridge.service"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
UNIT_PATH="$UNIT_DIR/$UNIT_NAME"
TEMPLATE="$REPO_DIR/tools/systemd/pulsescreen-bridge.service.in"

PYTHON="${PYTHON:-$REPO_DIR/.venv-tools/bin/python}"
ENABLE_LINGER=0
UNINSTALL=0

usage() {
    cat <<'EOF'
Install (or remove) the PulseScreen bridge as a systemd --user service.

Once installed, the bridge starts with your session and keeps running in the
background. It scans for the CYD named "PulseScreen", connects as soon as the
display is powered on, pushes status changes, and reconnects automatically
after a display reboot or an OpenCode restart.

The CYD is the BLE peripheral: it advertises, and this host connects to it.
"Auto-connect" therefore means the host service waits for the display.

Usage:
  tools/install_autostart.sh              # install + start
  tools/install_autostart.sh --linger     # also run without an active login
  tools/install_autostart.sh --uninstall  # disable + remove
  tools/install_autostart.sh --python /path/to/python

Logs:
  journalctl --user -u pulsescreen-bridge.service -f
EOF
}

while [ $# -gt 0 ]; do
    case "$1" in
        --uninstall)
            UNINSTALL=1
            shift
            ;;
        --linger)
            ENABLE_LINGER=1
            shift
            ;;
        --python)
            if [ $# -lt 2 ]; then
                echo "error: --python needs a path" >&2
                exit 2
            fi
            PYTHON="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "error: unknown option: $1" >&2
            usage >&2
            exit 2
            ;;
    esac
done

if ! systemctl --user list-units >/dev/null 2>&1; then
    echo "error: systemd --user is not available in this shell." >&2
    echo "       Run this from your desktop session (not sudo/ssh without a bus)." >&2
    exit 1
fi

if [ "$UNINSTALL" = 1 ]; then
    systemctl --user disable --now "$UNIT_NAME" 2>/dev/null || true
    rm -f "$UNIT_PATH"
    systemctl --user daemon-reload
    echo "Removed $UNIT_NAME."
    echo "The PulseScreen bridge is no longer started automatically."
    exit 0
fi

if [ ! -f "$TEMPLATE" ]; then
    echo "error: missing unit template: $TEMPLATE" >&2
    exit 1
fi

if [ ! -x "$PYTHON" ]; then
    echo "error: python not found or not executable: $PYTHON" >&2
    echo "       Create the tools venv first:" >&2
    echo "         python3 -m venv .venv-tools" >&2
    echo "         .venv-tools/bin/pip install -r requirements.txt" >&2
    echo "       Or pass --python /path/to/python." >&2
    exit 1
fi

if ! "$PYTHON" -c "import bleak" >/dev/null 2>&1; then
    echo "error: bleak is not installed for $PYTHON" >&2
    echo "       $PYTHON -m pip install -r \"$REPO_DIR/requirements.txt\"" >&2
    exit 1
fi

escape_sed() {
    printf '%s' "$1" | sed -e 's/[\/&|]/\\&/g'
}

mkdir -p "$UNIT_DIR"
sed \
    -e "s|@REPO@|$(escape_sed "$REPO_DIR")|g" \
    -e "s|@PYTHON@|$(escape_sed "$PYTHON")|g" \
    "$TEMPLATE" > "$UNIT_PATH"

systemctl --user daemon-reload
systemctl --user enable "$UNIT_NAME" >/dev/null
systemctl --user restart "$UNIT_NAME"

if [ "$ENABLE_LINGER" = 1 ]; then
    if loginctl enable-linger "$USER"; then
        echo "Enabled lingering: the bridge also runs when you are not logged in."
    else
        echo "warning: could not enable lingering (needs polkit/sudo)." >&2
        echo "         Try: sudo loginctl enable-linger $USER" >&2
    fi
fi

echo "Installed and started $UNIT_NAME."
echo "  Unit:   $UNIT_PATH"
echo "  Python: $PYTHON"
echo
echo "The bridge is now waiting for the CYD. Power it on and it will connect"
echo "automatically and start receiving OpenCode status."
echo
echo "  Status: systemctl --user status $UNIT_NAME"
echo "  Logs:   journalctl --user -u $UNIT_NAME -f"
echo "  Stop:   systemctl --user stop $UNIT_NAME"
echo "  Remove: $REPO_DIR/tools/install_autostart.sh --uninstall"
