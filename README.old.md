# Docker Control Panel

Standalone Tkinter desktop control panel for local Docker containers.

## Run

```bash
cd /home/dan/docker-control-panel
python3 docker_control_panel.py
```

The app uses the local `docker` CLI. Your user must already be allowed to run Docker commands.

On startup, the app runs:

```bash
python3 discover_containers.py --output containers.json
```

That discovers local Docker containers, ports, images, and mounted data paths. The GUI then loads `containers.json` and adds discovered containers to the panel.

## View

- Container name
- State
- Uptime / last status timing
- Health
- Image
- Port / access
- Main data location
- Inline controls

## Expected Containers

The panel always shows these configured containers first, even if one is missing:

| Container | Port / access | Main data location |
| --- | --- | --- |
| `kokoro-tts` | `8880 -> 8880` | No persistent mount shown |
| `searxng` | `127.0.0.1:8080 -> 8080` | `/media/user/WORK/docker-stack/searxng` |
| `pgadmin` | `5050 -> 80` | `/media/user/WORK/docker-stack/pgadmin_data` |
| `postgres` | `5432 -> 5432` | `/media/user/WORK/docker-stack/postgres_data` |
| `sillytavern` | `8000 -> 8000` | `/media/user/WORK/docker-stack/sillytavern_data` |
| `open-webui` | `3000 -> 8080` | `/media/user/WORK/docker-stack/open-webui_data` |

## Controls

- `START`
- `STOP`
- `RESTART`
- `PAUSE`
- `UNPAUSE`
- `LOGS`
- `DETAILS`

The layout follows the Atoll-style dark green terminal dashboard: compact rows, monospace text, thin green borders, and small status pills.

Auto-refresh is intentionally quiet: rows are only rebuilt when Docker data changes, so the screen should not flash or blink on every refresh.
