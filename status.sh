#!/usr/bin/env bash
set -euo pipefail

APP_ID="docker-control-panel"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_INSTALL_DIR="$DATA_HOME/$APP_ID"
BIN_PATH="$HOME/.local/bin/docker-control-panel"
DESKTOP_PATH="$DATA_HOME/applications/docker-control-panel.desktop"
DESKTOP_COPY="$HOME/Desktop/docker-control-panel.desktop"

echo "DPD Docker Console status"
echo

echo "Install dir:"
if [[ -d "$APP_INSTALL_DIR" ]]; then
  echo "  FOUND: $APP_INSTALL_DIR"
else
  echo "  missing: $APP_INSTALL_DIR"
fi

echo "Command:"
if [[ -x "$BIN_PATH" ]]; then
  echo "  FOUND: $BIN_PATH"
else
  echo "  missing: $BIN_PATH"
fi

echo "App menu launcher:"
if [[ -f "$DESKTOP_PATH" ]]; then
  echo "  FOUND: $DESKTOP_PATH"
else
  echo "  missing: $DESKTOP_PATH"
fi

echo "Desktop launcher:"
if [[ -f "$DESKTOP_COPY" ]]; then
  echo "  FOUND: $DESKTOP_COPY"
else
  echo "  missing: $DESKTOP_COPY"
fi

echo
echo "Docker:"
if command -v docker >/dev/null 2>&1; then
  docker --version || true
else
  echo "  docker command not found"
fi

echo
echo "Python Tkinter:"
if python3 - <<'PYTK' >/dev/null 2>&1
import tkinter
PYTK
then
  echo "  OK"
else
  echo "  missing"
fi
