#!/usr/bin/env bash
set -euo pipefail

APP_ID="docker-control-panel"
APP_NAME="Docker Control Panel"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_INSTALL_DIR="$DATA_HOME/$APP_ID"
BIN_PATH="$HOME/.local/bin/docker-control-panel"
DESKTOP_PATH="$DATA_HOME/applications/docker-control-panel.desktop"
DESKTOP_COPY="$HOME/Desktop/docker-control-panel.desktop"

echo "Uninstalling $APP_NAME..."

rm -f "$BIN_PATH"
rm -f "$DESKTOP_PATH"
rm -f "$DESKTOP_COPY"
rm -rf "$APP_INSTALL_DIR"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$DATA_HOME/applications" >/dev/null 2>&1 || true
fi

echo "Uninstalled $APP_NAME."
