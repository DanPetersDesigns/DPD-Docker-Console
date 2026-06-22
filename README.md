# DPD Docker Console

DPD Docker Console is a small local desktop control panel for managing selected Docker containers.

It is intended for personal Linux workstations and small local lab machines where Docker containers are started and stopped manually as needed.

## Features

- Shows expected Docker containers
- Discovers local Docker containers
- Starts and stops containers
- Shows container status
- Uses a simple Tkinter desktop interface
- Installs per-user without requiring system-wide files

## Requirements

- Linux
- Docker
- Python 3
- Tkinter for Python

On Debian, Ubuntu, or Linux Mint:

    sudo apt install python3 python3-tk

The current user must be allowed to run Docker commands.

## Install

Run:

    ./install.sh

Then launch from the app menu, desktop launcher, or terminal:

    docker-control-panel

## Project status

Version: 0.1.1-alpha

This is an early DPD release candidate prepared for open-source distribution.


## Screenshots / promo

Promo copy and screenshots are included under:

    promo/

Included screenshots:

- `promo/screenshots/DPD-Docker-Console-01-main-window.png`
- `promo/screenshots/DPD-Docker-Console-02-details-popup.png`

## Release notes

### 0.1.1-alpha

- Added promo copy and screenshots.
- Added release packaging support for promo assets.
- Added desktop launcher icon support.
- Prepared for GitHub public alpha release.

