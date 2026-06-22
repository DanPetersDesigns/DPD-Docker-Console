#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Tuple


def run_cmd(cmd: List[str], timeout: float = 12.0) -> Tuple[int, str, str]:
    try:
        proc = subprocess.run(cmd, text=True, capture_output=True, timeout=timeout)
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except FileNotFoundError:
        return 127, "", f"{cmd[0]} command not found"
    except subprocess.TimeoutExpired:
        return 124, "", f"{' '.join(cmd)} timed out"


def port_access(network_settings: Dict[str, Any]) -> str:
    ports = network_settings.get("Ports") or {}
    entries = []
    for container_port, bindings in sorted(ports.items()):
        if not bindings:
            entries.append(container_port)
            continue
        for binding in bindings:
            host_ip = binding.get("HostIp") or ""
            host_port = binding.get("HostPort") or ""
            host = f"{host_ip}:{host_port}" if host_ip not in {"", "0.0.0.0", "::"} else host_port
            entries.append(f"{host} -> {container_port.split('/')[0]}")
    return ", ".join(entries)


def data_locations(mounts: List[Dict[str, Any]]) -> str:
    locations = []
    for mount in mounts:
        source = str(mount.get("Source") or "")
        destination = str(mount.get("Destination") or "")
        if source and destination:
            locations.append(f"{source} -> {destination}")
        elif source:
            locations.append(source)
    return "; ".join(locations)


def discover() -> Dict[str, Any]:
    result: Dict[str, Any] = {"containers": {}, "error": ""}
    if not shutil.which("docker"):
        result["error"] = "docker command not installed"
        return result

    rc, ids, err = run_cmd(["docker", "ps", "-aq"], timeout=8.0)
    if rc != 0:
        result["error"] = err or "docker unavailable"
        return result
    if not ids:
        return result

    rc, out, err = run_cmd(["docker", "inspect", *ids.splitlines()], timeout=15.0)
    if rc != 0:
        result["error"] = err or "docker inspect failed"
        return result

    try:
        inspected = json.loads(out)
    except json.JSONDecodeError as exc:
        result["error"] = f"docker inspect returned invalid JSON: {exc}"
        return result

    for item in inspected:
        name = str(item.get("Name") or "").lstrip("/")
        if not name:
            continue
        config = item.get("Config") or {}
        network_settings = item.get("NetworkSettings") or {}
        result["containers"][name] = {
            "image": str(config.get("Image") or item.get("Image") or ""),
            "access": port_access(network_settings),
            "data": data_locations(item.get("Mounts") or []),
        }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Discover local Docker containers for Docker Control Panel")
    parser.add_argument("--output", default=str(Path(__file__).with_name("containers.json")), help="Output JSON path")
    args = parser.parse_args()

    output = Path(args.output).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(discover(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
