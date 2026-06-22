#!/usr/bin/env bash
set -euo pipefail

APP_SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_ID="docker-control-panel"
APP_NAME="Docker Control Panel"
BIN_DIR="$HOME/.local/bin"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_INSTALL_DIR="$DATA_HOME/$APP_ID"
APP_DESKTOP_DIR="$DATA_HOME/applications"
APP_ICON_DIR="$DATA_HOME/icons/hicolor/256x256/apps"
DESKTOP_DIR="$HOME/Desktop"

mkdir -p "$BIN_DIR" "$APP_INSTALL_DIR" "$APP_DESKTOP_DIR" "$APP_ICON_DIR"

if ! command -v python3 >/dev/null 2>&1; then
  echo "$APP_NAME needs python3." >&2
  exit 1
fi

if ! python3 - <<'PYTK' >/dev/null 2>&1
import tkinter
PYTK
then
  echo "$APP_NAME needs Tkinter." >&2
  echo "On Debian/Ubuntu/Mint: sudo apt install python3-tk" >&2
  exit 1
fi

rsync -a \
  --exclude '__pycache__' \
  --exclude 'containers.json' \
  "$APP_SRC_DIR/" "$APP_INSTALL_DIR/" 2>/dev/null || {
    cp -a "$APP_SRC_DIR/." "$APP_INSTALL_DIR/"
    rm -rf "$APP_INSTALL_DIR/__pycache__"
    rm -f "$APP_INSTALL_DIR/containers.json"
  }

chmod +x "$APP_INSTALL_DIR/docker_control_panel.py" "$APP_INSTALL_DIR/discover_containers.py" "$APP_INSTALL_DIR/launch_docker_control_panel.sh"

if [[ -f "$APP_INSTALL_DIR/assets/icons/docker-control-panel.png" ]]; then
  cp "$APP_INSTALL_DIR/assets/icons/docker-control-panel.png" "$APP_ICON_DIR/docker-control-panel.png"
fi


cat > "$BIN_DIR/docker-control-panel" <<EOF_BIN
#!/usr/bin/env bash
set -euo pipefail
cd "$APP_INSTALL_DIR"
exec python3 "$APP_INSTALL_DIR/docker_control_panel.py" "\$@"
EOF_BIN
chmod +x "$BIN_DIR/docker-control-panel"

cat > "$APP_DESKTOP_DIR/docker-control-panel.desktop" <<EOF_DESKTOP
[Desktop Entry]
Type=Application
Name=$APP_NAME
Icon=docker-control-panel
Comment=Local Docker container control panel
Exec=$BIN_DIR/docker-control-panel
Path=$APP_INSTALL_DIR
Terminal=false
Categories=System;Monitor;
StartupNotify=false
EOF_DESKTOP
chmod +x "$APP_DESKTOP_DIR/docker-control-panel.desktop"

if [[ -d "$DESKTOP_DIR" ]]; then
  cp "$APP_DESKTOP_DIR/docker-control-panel.desktop" "$DESKTOP_DIR/docker-control-panel.desktop"
  chmod +x "$DESKTOP_DIR/docker-control-panel.desktop"
fi

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APP_DESKTOP_DIR" >/dev/null 2>&1 || true
fi

echo "Installed $APP_NAME."
echo
echo "Run from terminal:"
echo "  docker-control-panel"
echo
echo "Installed app files:"
echo "  $APP_INSTALL_DIR"
echo
echo "App menu launcher:"
echo "  $APP_DESKTOP_DIR/docker-control-panel.desktop"
echo
if [[ -d "$DESKTOP_DIR" ]]; then
  echo "Desktop launcher:"
  echo "  $DESKTOP_DIR/docker-control-panel.desktop"
  echo
fi
