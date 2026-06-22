#!/usr/bin/env bash
set -euo pipefail

PROJECT_NAME="DPD-Docker-Console"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VERSION="$(tr -d '[:space:]' < "$PROJECT_DIR/VERSION")"

BUILD_ROOT="$PROJECT_DIR/packaging/build"
RELEASE_DIR="$PROJECT_DIR/packaging/releases"
STAGE="$BUILD_ROOT/$PROJECT_NAME-$VERSION"
ARCHIVE="$RELEASE_DIR/$PROJECT_NAME-$VERSION.tar.gz"

mkdir -p "$BUILD_ROOT" "$RELEASE_DIR"
rm -rf "$STAGE"

mkdir -p "$STAGE/desktop"
mkdir -p "$STAGE/assets" "$STAGE/promo" "$STAGE/release" "$STAGE/docs"

cp "$PROJECT_DIR/README.md" "$STAGE/"
cp "$PROJECT_DIR/INSTALL.txt" "$STAGE/"
cp "$PROJECT_DIR/VERSION" "$STAGE/"
cp "$PROJECT_DIR/LICENSE" "$STAGE/"
[ -f "$PROJECT_DIR/CHANGELOG.md" ] && cp "$PROJECT_DIR/CHANGELOG.md" "$STAGE/"

cp "$PROJECT_DIR/install.sh" "$STAGE/"
cp "$PROJECT_DIR/status.sh" "$STAGE/"
cp "$PROJECT_DIR/uninstall.sh" "$STAGE/"
cp "$PROJECT_DIR/build-release.sh" "$STAGE/"
cp "$PROJECT_DIR/launch_docker_control_panel.sh" "$STAGE/"

cp "$PROJECT_DIR/docker_control_panel.py" "$STAGE/"
cp "$PROJECT_DIR/discover_containers.py" "$STAGE/"
cp "$PROJECT_DIR/desktop/docker-control-panel.desktop" "$STAGE/desktop/"
[ -d "$PROJECT_DIR/assets" ] && cp -a "$PROJECT_DIR/assets/." "$STAGE/assets/"
[ -d "$PROJECT_DIR/promo" ] && cp -a "$PROJECT_DIR/promo/." "$STAGE/promo/"
[ -d "$PROJECT_DIR/release" ] && cp -a "$PROJECT_DIR/release/." "$STAGE/release/"
[ -d "$PROJECT_DIR/docs" ] && cp -a "$PROJECT_DIR/docs/." "$STAGE/docs/"

chmod +x "$STAGE/install.sh"
chmod +x "$STAGE/status.sh"
chmod +x "$STAGE/uninstall.sh"
chmod +x "$STAGE/build-release.sh"
chmod +x "$STAGE/launch_docker_control_panel.sh"
chmod +x "$STAGE/docker_control_panel.py"
chmod +x "$STAGE/discover_containers.py"

tar -C "$BUILD_ROOT" -czf "$ARCHIVE" "$PROJECT_NAME-$VERSION"

echo "Built release archive:"
echo "  $ARCHIVE"
