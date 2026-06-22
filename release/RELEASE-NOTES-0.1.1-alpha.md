# DPD Docker Console 0.1.1-alpha

Public alpha release of DPD Docker Console.

DPD Docker Console is a lightweight Linux desktop control panel for local Docker containers.

## Highlights

- Simple Tkinter desktop interface
- Discovers local Docker containers
- Shows container status, uptime, image, ports, and data location
- Starts and stops selected containers
- Includes install, status, uninstall, and build scripts
- Includes promo copy and screenshots
- Installs per-user without system-wide files

## Requirements

- Linux
- Docker
- Python 3
- Python Tkinter

On Debian, Ubuntu, or Linux Mint:

    sudo apt install python3 python3-tk

The current user must be allowed to run Docker commands.

## Install

    ./install.sh

Then run:

    docker-control-panel

## Uninstall

    ./uninstall.sh

## Known limitations

- Alpha release.
- Intended for local workstation/lab Docker containers.
- Not a replacement for Docker, Portainer, or full orchestration dashboards.

## Version

0.1.1-alpha
