#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, List, Optional, Tuple

try:
    import tkinter as tk
    from tkinter import messagebox, ttk
    from tkinter.scrolledtext import ScrolledText
except ModuleNotFoundError as exc:
    if exc.name == "tkinter":
        print("Docker Control Panel needs Tkinter. On Debian/Ubuntu/Mint: sudo apt install python3-tk")
    raise


APP_NAME = "Docker Control Panel"
APP_DIR = Path(__file__).resolve().parent
DISCOVERED_CONTAINERS_PATH = APP_DIR / "containers.json"
DISCOVER_SCRIPT_PATH = APP_DIR / "discover_containers.py"

EXPECTED_CONTAINERS = {
    "kokoro-tts": {
        "image": "ghcr.io/remsky/kokoro-fastapi-cpu:latest",
        "access": "8880 -> 8880",
        "data": "No persistent mount shown",
    },
    "searxng": {
        "image": "searxng/searxng:latest",
        "access": "127.0.0.1:8080 -> 8080",
        "data": "Configured on local system",
    },
    "pgadmin": {
        "image": "dpage/pgadmin4",
        "access": "5050 -> 80",
        "data": "Configured on local system",
    },
    "postgres": {
        "image": "pgvector/pgvector:pg16",
        "access": "5432 -> 5432",
        "data": "Configured on local system",
    },
    "sillytavern": {
        "image": "ghcr.io/sillytavern/sillytavern:latest",
        "access": "8000 -> 8000",
        "data": "Configured on local system",
    },
    "open-webui": {
        "image": "ghcr.io/open-webui/open-webui:main",
        "access": "3000 -> 8080",
        "data": "Configured on local system",
    },
}


def run_startup_discovery() -> None:
    if not DISCOVER_SCRIPT_PATH.exists():
        return
    run_cmd([sys.executable, str(DISCOVER_SCRIPT_PATH), "--output", str(DISCOVERED_CONTAINERS_PATH)], timeout=15.0)


def load_container_inventory() -> dict:
    inventory = dict(EXPECTED_CONTAINERS)
    try:
        with DISCOVERED_CONTAINERS_PATH.open("r", encoding="utf-8") as handle:
            discovered = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return inventory

    for name, meta in discovered.get("containers", {}).items():
        if not isinstance(meta, dict):
            continue
        inventory.setdefault(name, {})
        inventory[name].update(
            {
                "image": meta.get("image") or inventory[name].get("image", ""),
                "access": meta.get("access") or inventory[name].get("access", ""),
                "data": meta.get("data") or inventory[name].get("data", ""),
            }
        )
    return inventory


def dim_hex(hex_color: str, factor: float = 0.7) -> str:
    value = hex_color.lstrip("#")
    red = int(int(value[0:2], 16) * factor)
    green = int(int(value[2:4], 16) * factor)
    blue = int(int(value[4:6], 16) * factor)
    return f"#{red:02x}{green:02x}{blue:02x}"


BG = dim_hex("#000604")
PANEL = dim_hex("#020b08")
PANEL_ALT = dim_hex("#03100a")
LINE = dim_hex("#163f2e")
LINE_DIM = dim_hex("#0f2b1f")
TEXT = dim_hex("#95a89e")
MUTED = dim_hex("#63977c")
TITLE = dim_hex("#e4fff1")
VALUE = dim_hex("#f1fff8")
OK = dim_hex("#34af69")
WARN = dim_hex("#b6a839")
BAD = dim_hex("#bf5545")
INFO = dim_hex("#7aa78c")
BUTTON_BG = dim_hex("#020e09")
BUTTON_HOVER = dim_hex("#092217")

FONT_HEADER = ("DejaVu Sans Mono", 22, "bold")
FONT_TITLE = ("DejaVu Sans Mono", 12, "bold")
FONT_LABEL = ("DejaVu Sans Mono Condensed", 12)
FONT_VALUE = ("DejaVu Sans Mono", 11, "bold")
FONT_SMALL = ("DejaVu Sans Mono Condensed", 10)
FONT_BUTTON = ("DejaVu Sans Mono", 8, "bold")


@dataclass
class Container:
    container_id: str
    name: str
    image: str
    state: str
    status_text: str
    health: str
    uptime: str
    ports: str
    access: str = ""
    data_location: str = ""
    expected: bool = False

    @property
    def status(self) -> str:
        state = self.state.lower()
        health = self.health.lower()
        if state == "missing":
            return "BAD"
        if state == "running" and health in {"healthy", "n/a", ""}:
            return "OK"
        if state == "running" and health in {"starting"}:
            return "WARN"
        if state in {"created", "paused", "restarting"}:
            return "WARN"
        return "BAD"

    @property
    def state_label(self) -> str:
        return self.state.upper() if self.state else "UNKNOWN"

    @property
    def health_label(self) -> str:
        return self.health.upper() if self.health else "N/A"


def run_cmd(cmd: List[str], timeout: float = 12.0) -> Tuple[int, str, str]:
    try:
        proc = subprocess.run(cmd, text=True, capture_output=True, timeout=timeout)
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except FileNotFoundError:
        return 127, "", f"{cmd[0]} command not found"
    except subprocess.TimeoutExpired:
        return 124, "", f"{' '.join(cmd)} timed out"


def parse_health(status_text: str) -> str:
    text = status_text or ""
    lowered = text.lower()
    match = re.search(r"\((healthy|unhealthy)\)", lowered)
    if match:
        return match.group(1)
    match = re.search(r"\(health:\s*([^)]+)\)", lowered)
    if match:
        return match.group(1).strip()
    return "N/A"


def format_duration(seconds: int) -> str:
    if seconds < 0:
        seconds = 0

    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)

    if days:
        return f"{days}d {hours}h"
    if hours:
        return f"{hours}h {minutes}m" if minutes else f"{hours}h"
    if minutes:
        return f"{minutes}m"
    return f"{secs}s"


def parse_started_at_uptime(started_at: str) -> str:
    if not started_at or started_at.startswith("0001-"):
        return ""

    try:
        from datetime import datetime, timezone

        text = started_at.strip().strip('"')
        text = re.sub(r"\.(\d{6})\d+", r".\1", text)

        if text.endswith("Z"):
            text = text[:-1] + "+00:00"

        started = datetime.fromisoformat(text)

        if started.tzinfo is None:
            started = started.replace(tzinfo=timezone.utc)

        seconds = int((datetime.now(timezone.utc) - started.astimezone(timezone.utc)).total_seconds())
        return format_duration(seconds)
    except Exception:
        return ""


def inspect_started_at(container_name: str) -> str:
    if not container_name:
        return ""

    rc, out, err = run_cmd(
        ["docker", "inspect", "--format", "{{json .State.StartedAt}}", container_name],
        timeout=3.0,
    )

    if rc != 0:
        return ""

    text = out.strip()

    try:
        return json.loads(text)
    except Exception:
        return text.strip('"')


def parse_uptime(state: str, status_text: str, started_at: str = "") -> str:
    state_l = (state or "").lower()
    text = status_text or ""

    if state_l == "running":
        exact = parse_started_at_uptime(started_at)
        if exact:
            return exact

        detail = re.sub(r"^Up\s+", "", text, flags=re.IGNORECASE)
        detail = re.sub(r"\s+\((healthy|unhealthy|health:[^)]+)\)", "", detail, flags=re.IGNORECASE)
        detail = detail.replace("About an hour", "1h")
        detail = detail.replace("about an hour", "1h")
        detail = re.sub(r"(\d+)\s+hours?", r"\1h", detail, flags=re.IGNORECASE)
        detail = re.sub(r"(\d+)\s+minutes?", r"\1m", detail, flags=re.IGNORECASE)
        return detail.strip() or "running"

    if state_l == "exited":
        match = re.search(r"\)\s*(.+)$", text)
        return match.group(1).strip() if match else "exited"

    if text:
        return text

    return state or "unknown"



def list_containers() -> Tuple[List[Container], Optional[str]]:
    if not shutil.which("docker"):
        return [], "docker command not installed"

    inventory = load_container_inventory()
    fmt = "{{json .}}"
    rc, out, err = run_cmd(["docker", "ps", "-a", "--no-trunc", "--format", fmt], timeout=8.0)
    if rc != 0:
        return [], err or "docker unavailable"

    containers_by_name = {}
    for line in out.splitlines():
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        status_text = str(item.get("Status") or "")
        state = str(item.get("State") or "")
        name = str(item.get("Names") or "")
        expected = inventory.get(name)
        containers_by_name[name] = Container(
            container_id=str(item.get("ID") or ""),
            name=name,
            image=str(item.get("Image") or (expected or {}).get("image") or ""),
            state=state,
            status_text=status_text,
            health=parse_health(status_text),
            uptime=parse_uptime(state, status_text, inspect_started_at(name)),
            ports=str(item.get("Ports") or ""),
            access=str((expected or {}).get("access") or item.get("Ports") or ""),
            data_location=str((expected or {}).get("data") or ""),
            expected=bool(expected),
        )

    for name, expected in inventory.items():
        if name in containers_by_name:
            continue
        containers_by_name[name] = Container(
            container_id="",
            name=name,
            image=expected["image"],
            state="missing",
            status_text="expected container not found",
            health="N/A",
            uptime="missing",
            ports="",
            access=expected["access"],
            data_location=expected["data"],
            expected=True,
        )

    expected_names = list(inventory)

    def sort_key(container: Container) -> Tuple[int, str]:
        if container.name in inventory:
            return expected_names.index(container.name), container.name.lower()
        return len(expected_names), container.name.lower()

    return sorted(containers_by_name.values(), key=sort_key), None


def docker_action(action: str, name: str) -> Tuple[int, str]:
    allowed = {"start", "stop", "restart", "pause", "unpause"}
    if action not in allowed:
        return 2, f"Unsupported action: {action}"
    rc, out, err = run_cmd(["docker", action, name], timeout=30.0)
    return rc, err or out or f"docker {action} {name}: rc={rc}"


def docker_logs(name: str, lines: int = 200) -> Tuple[int, str]:
    return_code, out, err = run_cmd(["docker", "logs", "--tail", str(lines), name], timeout=10.0)
    return return_code, out or err or "No log output."


def status_color(status: str) -> str:
    return {"OK": OK, "WARN": WARN, "BAD": BAD, "INFO": INFO}.get(status, INFO)


def compact(value: str, limit: int) -> str:
    value = value or ""
    return value if len(value) <= limit else value[: max(0, limit - 1)] + "…"


class RoundedButton(tk.Canvas):
    def __init__(self, parent: tk.Widget, text: str, command: Callable[[], None], width: Optional[int] = None) -> None:
        self.text = text
        self.command = command
        self.base_bg = parent.cget("bg")
        text_width = max(width or len(text), len(text))
        pixel_width = max(54, text_width * 9 + 18)
        super().__init__(
            parent,
            width=pixel_width,
            height=25,
            bg=self.base_bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.bind("<Configure>", lambda _event: self.draw(BUTTON_BG))
        self.bind("<Enter>", lambda _event: self.draw(BUTTON_HOVER))
        self.bind("<Leave>", lambda _event: self.draw(BUTTON_BG))
        self.bind("<Button-1>", lambda _event: self.command())
        self.draw(BUTTON_BG)

    def draw(self, fill: str) -> None:
        self.delete("all")
        w = max(int(self.winfo_width() or self["width"]), 1)
        h = max(int(self.winfo_height() or self["height"]), 1)
        r = min(8, h // 2)
        self.create_rectangle(1 + r, 2, w - r - 2, h - 3, outline="", fill=fill)
        self.create_oval(1, 2, 1 + r * 2, h - 3, outline="", fill=fill)
        self.create_oval(w - r * 2 - 2, 2, w - 2, h - 3, outline="", fill=fill)
        self.create_arc(1, 1, 1 + r * 2, h - 2, start=90, extent=180, outline=LINE, style="arc")
        self.create_arc(w - r * 2 - 2, 1, w - 2, h - 2, start=-90, extent=180, outline=LINE, style="arc")
        self.create_line(1 + r, 1, w - r - 2, 1, fill=LINE)
        self.create_line(1 + r, h - 2, w - r - 2, h - 2, fill=LINE)
        self.create_text(w // 2, h // 2, text=self.text, fill=TITLE, font=FONT_BUTTON)


class RoundedPill(tk.Canvas):
    def __init__(self, parent: tk.Widget, text: str, status: str, bg: str, width: int = 82) -> None:
        self.text = compact(text, 11)
        self.status = status
        self.fill = bg
        super().__init__(
            parent,
            width=width,
            height=22,
            bg=bg,
            highlightthickness=0,
            bd=0,
        )
        self.bind("<Configure>", lambda _event: self.draw())
        self.draw()

    def draw(self) -> None:
        self.delete("all")
        w = max(int(self.winfo_width() or self["width"]), 1)
        h = max(int(self.winfo_height() or self["height"]), 1)
        color = status_color(self.status)
        r = min(8, h // 2)
        self.create_arc(1, 1, 1 + r * 2, h - 2, start=90, extent=180, outline=color, style="arc")
        self.create_arc(w - r * 2 - 2, 1, w - 2, h - 2, start=-90, extent=180, outline=color, style="arc")
        self.create_line(1 + r, 1, w - r - 2, 1, fill=color)
        self.create_line(1 + r, h - 2, w - r - 2, h - 2, fill=color)
        self.create_text(w // 2, h // 2, text=self.text, fill=color, font=FONT_BUTTON)


class RoundedEntry(tk.Canvas):
    def __init__(self, parent: tk.Widget, textvariable: tk.StringVar, width: int = 210) -> None:
        self.fill = PANEL
        super().__init__(
            parent,
            width=width,
            height=30,
            bg=BG,
            highlightthickness=0,
            bd=0,
        )
        self.entry = tk.Entry(
            self,
            textvariable=textvariable,
            bg=self.fill,
            fg=VALUE,
            insertbackground=VALUE,
            relief="flat",
            bd=0,
            highlightthickness=0,
            font=FONT_VALUE,
        )
        self.window_id = self.create_window(12, 15, anchor="w", window=self.entry, width=width - 24, height=22)
        self.bind("<Configure>", lambda _event: self.draw())
        self.entry.bind("<FocusIn>", lambda _event: self.draw(OK))
        self.entry.bind("<FocusOut>", lambda _event: self.draw(LINE))
        self.draw()

    def draw(self, outline: str = LINE) -> None:
        self.delete("shape")
        w = max(int(self.winfo_width() or self["width"]), 1)
        h = max(int(self.winfo_height() or self["height"]), 1)
        r = min(10, h // 2)
        self.create_rectangle(1 + r, 2, w - r - 2, h - 3, outline="", fill=self.fill, tags="shape")
        self.create_oval(1, 2, 1 + r * 2, h - 3, outline="", fill=self.fill, tags="shape")
        self.create_oval(w - r * 2 - 2, 2, w - 2, h - 3, outline="", fill=self.fill, tags="shape")
        self.create_arc(1, 1, 1 + r * 2, h - 2, start=90, extent=180, outline=outline, style="arc", tags="shape")
        self.create_arc(w - r * 2 - 2, 1, w - 2, h - 2, start=-90, extent=180, outline=outline, style="arc", tags="shape")
        self.create_line(1 + r, 1, w - r - 2, 1, fill=outline, tags="shape")
        self.create_line(1 + r, h - 2, w - r - 2, h - 2, fill=outline, tags="shape")
        self.tag_lower("shape", self.window_id)

    def bind_entry(self, sequence: str, func: Callable) -> None:
        self.entry.bind(sequence, func)


class LargeCheck(tk.Canvas):
    def __init__(self, parent: tk.Widget, text: str, variable: tk.BooleanVar) -> None:
        self.text = text
        self.variable = variable
        super().__init__(
            parent,
            width=86,
            height=30,
            bg=BG,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.bind("<Button-1>", self.toggle)
        self.bind("<Configure>", lambda _event: self.draw())
        self.draw()

    def toggle(self, _event=None) -> None:
        self.variable.set(not self.variable.get())
        self.draw()

    def draw(self) -> None:
        self.delete("all")
        color = OK if self.variable.get() else LINE
        fill = BUTTON_HOVER if self.variable.get() else BUTTON_BG
        self.create_rectangle(1, 1, 29, 29, outline=color, fill=fill)
        if self.variable.get():
            self.create_line(8, 15, 13, 21, fill=OK, width=2)
            self.create_line(13, 21, 22, 8, fill=OK, width=2)
        self.create_text(57, 15, text=self.text, fill=TITLE if self.variable.get() else MUTED, font=FONT_BUTTON)


class DockerControlPanel:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title(APP_NAME)
        self.root.geometry("1320x760")
        self.root.minsize(1060, 640)
        self.root.configure(bg=BG)

        self.containers: List[Container] = []
        self.refreshing = False
        self.refresh_manual = True
        self.last_render_signature = ""
        self.auto_refresh = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value="Starting...")
        self.summary_var = tk.StringVar(value="")
        self.filter_var = tk.StringVar(value="")

        self._style()
        self._build()
        self.refresh()

    def _style(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Treeview", background=PANEL, foreground=TEXT, fieldbackground=PANEL, rowheight=25, bordercolor=LINE_DIM)
        style.configure("Treeview.Heading", background=PANEL_ALT, foreground=TITLE, font=("DejaVu Sans Mono", 10, "bold"))
        style.map("Treeview", background=[("selected", "#0e3324")], foreground=[("selected", VALUE)])

    def _build(self) -> None:
        shell = tk.Frame(self.root, bg=BG)
        shell.pack(fill="both", expand=True, padx=10, pady=10)

        header = tk.Frame(shell, bg=PANEL, highlightbackground=LINE, highlightthickness=1)
        header.pack(fill="x")
        tk.Label(header, text=APP_NAME.upper(), bg=PANEL, fg=TITLE, font=FONT_HEADER, anchor="w").pack(side="left", padx=14, pady=10)
        tk.Label(header, textvariable=self.summary_var, bg=PANEL, fg=MUTED, font=FONT_LABEL, anchor="e").pack(side="right", padx=14, pady=10)

        toolbar = tk.Frame(shell, bg=BG)
        toolbar.pack(fill="x", pady=(10, 8))
        tk.Label(toolbar, text="FILTER", bg=BG, fg=MUTED, font=FONT_BUTTON).pack(side="left")
        entry = RoundedEntry(toolbar, self.filter_var)
        entry.pack(side="left", padx=(8, 0), ipady=5)
        entry.bind_entry("<KeyRelease>", lambda _e: self.render_rows())
        tk.Label(toolbar, textvariable=self.status_var, bg=BG, fg=TEXT, font=FONT_SMALL, anchor="w").pack(side="left", padx=(12, 0))

        controls = tk.Frame(toolbar, bg=BG)
        controls.pack(side="right")
        LargeCheck(controls, "AUTO", self.auto_refresh).pack(side="left", padx=(0, 8))
        self._button(controls, "REFRESH", self.refresh).pack(side="left", padx=(0, 8))
        self._button(controls, "START ALL STOPPED", lambda: self.bulk_action("start", lambda c: c.state.lower() != "running")).pack(side="left", padx=(0, 8))
        self._button(controls, "STOP ALL RUNNING", lambda: self.bulk_action("stop", lambda c: c.state.lower() == "running")).pack(side="left")

        panel = tk.Frame(shell, bg=PANEL, highlightbackground=LINE, highlightthickness=1)
        panel.pack(fill="both", expand=True)
        panel.grid_columnconfigure(0, weight=1)
        self.rows_frame = tk.Frame(panel, bg=PANEL)
        self.rows_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        panel.grid_rowconfigure(1, weight=1)

        headings = tk.Frame(panel, bg=PANEL)
        headings.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 4))
        widths = [26, 10, 8, 11, 24, 24, 40, 34]
        labels = ["CONTAINER", "STATE", "UPTIME", "HEALTH", "IMAGE", "PORT / ACCESS", "MAIN DATA LOCATION", "ACTIONS"]
        for idx, (label, width) in enumerate(zip(labels, widths)):
            headings.grid_columnconfigure(idx, weight=1 if idx in {0, 4, 6, 7} else 0)
            tk.Label(headings, text=label, width=width, bg=PANEL, fg=MUTED, font=FONT_BUTTON, anchor=("center" if idx == 3 else "w")).grid(row=0, column=idx, sticky="ew", padx=(0, 8))

    def _button(self, parent: tk.Widget, text: str, command: Callable[[], None], width: Optional[int] = None) -> RoundedButton:
        return RoundedButton(parent, text, command, width)

    def refresh(self, manual: bool = True) -> None:
        if self.refreshing:
            return
        self.refreshing = True
        self.refresh_manual = manual
        if manual:
            self.status_var.set("Refreshing Docker containers...")

        def worker() -> None:
            containers, error = list_containers()
            self.root.after(0, lambda: self.finish_refresh(containers, error))

        threading.Thread(target=worker, daemon=True).start()

    def finish_refresh(self, containers: List[Container], error: Optional[str]) -> None:
        self.refreshing = False
        self.containers = containers
        if error:
            self.status_var.set(error)
        elif self.refresh_manual:
            self.status_var.set("Ready")
        self.render_rows()
        if self.auto_refresh.get():
            self.root.after(5000, lambda: self.refresh(False))

    def filtered_containers(self) -> List[Container]:
        needle = self.filter_var.get().strip().lower()
        if not needle:
            return self.containers
        return [c for c in self.containers if needle in c.name.lower() or needle in c.image.lower() or needle in c.state.lower()]

    def render_rows(self) -> None:
        signature = json.dumps(
            [
                {
                    "name": c.name,
                    "state": c.state,
                    "health": c.health,
                    "image": c.image,
                    "access": c.access,
                    "data_location": c.data_location,
                }
                for c in self.filtered_containers()
            ],
            sort_keys=True,
        )
        if signature == self.last_render_signature:
            running = sum(1 for c in self.containers if c.state.lower() == "running")
            unhealthy = sum(1 for c in self.containers if c.health.lower() == "unhealthy")
            self.summary_var.set(f"{len(self.containers)} containers  {running} running  {unhealthy} unhealthy")
            return
        self.last_render_signature = signature

        for child in self.rows_frame.winfo_children():
            child.destroy()

        running = sum(1 for c in self.containers if c.state.lower() == "running")
        unhealthy = sum(1 for c in self.containers if c.health.lower() == "unhealthy")
        self.summary_var.set(f"{len(self.containers)} containers  {running} running  {unhealthy} unhealthy")

        shown = self.filtered_containers()
        if not shown:
            msg = "No containers found." if self.containers else "Docker has no containers to show."
            tk.Label(self.rows_frame, text=msg, bg=PANEL, fg=MUTED, font=FONT_VALUE, anchor="w").pack(fill="x", pady=18)
            return

        for idx, container in enumerate(shown):
            self.container_row(container, idx)

    def container_row(self, container: Container, idx: int) -> None:
        bg = PANEL_ALT if idx % 2 else PANEL
        row = tk.Frame(self.rows_frame, bg=bg, highlightbackground=LINE_DIM, highlightthickness=1)
        row.pack(fill="x", pady=(0, 6))

        for col, weight in enumerate([1, 0, 0, 0, 1, 0, 1, 1]):
            row.grid_columnconfigure(col, weight=weight)

        self._label(row, compact(container.name, 26), bg, TITLE, FONT_VALUE, 0, width=26)
        self._pill(row, container.state_label, container.status, bg, 1, width=10)
        self._label(row, compact(container.uptime, 8), bg, VALUE, FONT_VALUE, 2, width=8, anchor="center")
        self._pill(row, container.health_label, "OK" if container.health.lower() in {"healthy", "n/a", ""} else container.status, bg, 3, width=11)
        self._label(row, compact(container.image, 24), bg, TEXT, FONT_SMALL, 4, width=24)
        self._label(row, compact(container.access or container.ports, 24), bg, TEXT, FONT_SMALL, 5, width=24)
        self._label(row, compact(container.data_location, 40), bg, TEXT, FONT_SMALL, 6, width=40)

        actions = tk.Frame(row, bg=bg)
        actions.grid(row=0, column=7, sticky="e", padx=(8, 8), pady=6)
        if container.state.lower() == "running":
            self._button(actions, "STOP", lambda c=container: self.run_action("stop", c), width=7).pack(side="left", padx=(0, 5))
            self._button(actions, "RESTART", lambda c=container: self.run_action("restart", c), width=8).pack(side="left", padx=(0, 5))
            self._button(actions, "PAUSE", lambda c=container: self.run_action("pause", c), width=7).pack(side="left", padx=(0, 5))
        elif container.state.lower() == "paused":
            self._button(actions, "UNPAUSE", lambda c=container: self.run_action("unpause", c), width=8).pack(side="left", padx=(0, 5))
            self._button(actions, "STOP", lambda c=container: self.run_action("stop", c), width=7).pack(side="left", padx=(0, 5))
        else:
            self._button(actions, "START", lambda c=container: self.run_action("start", c), width=7).pack(side="left", padx=(0, 5))
        self._button(actions, "LOGS", lambda c=container: self.show_logs(c), width=7).pack(side="left", padx=(0, 5))
        self._button(actions, "DETAILS", lambda c=container: self.show_details(c), width=8).pack(side="left")

    def _label(self, parent: tk.Widget, text: str, bg: str, fg: str, font: Tuple[str, int] | Tuple[str, int, str], col: int, width: int, anchor: str = "w") -> None:
        tk.Label(parent, text=text, bg=bg, fg=fg, font=font, anchor=anchor, width=width).grid(row=0, column=col, sticky="ew", padx=(8, 0), pady=8)

    def _pill(self, parent: tk.Widget, text: str, status: str, bg: str, col: int, width: int = 10) -> None:
        holder = tk.Frame(parent, bg=bg, width=max(width, 1) * 9, height=28)
        holder.grid(row=0, column=col, sticky="ew", padx=(8, 0), pady=8)
        holder.grid_propagate(False)

        pill = RoundedPill(holder, text, status, bg)
        pill.pack(anchor="center", pady=1)

    def run_action(self, action: str, container: Container) -> None:
        if container.state.lower() == "missing" and action != "start":
            self.status_var.set(f"{container.name} is missing; only START can be attempted.")
            return
        self.status_var.set(f"docker {action} {container.name}...")

        def worker() -> None:
            rc, msg = docker_action(action, container.name)
            self.root.after(0, lambda: self.status_var.set(msg if rc else f"{action} {container.name}: OK"))
            self.root.after(400, self.refresh)

        threading.Thread(target=worker, daemon=True).start()

    def bulk_action(self, action: str, predicate: Callable[[Container], bool]) -> None:
        targets = [c for c in self.filtered_containers() if predicate(c)]
        if not targets:
            self.status_var.set(f"No containers to {action}.")
            return
        if not messagebox.askyesno(APP_NAME, f"Run docker {action} on {len(targets)} containers?"):
            return

        def worker() -> None:
            messages = []
            for container in targets:
                rc, msg = docker_action(action, container.name)
                messages.append(f"{container.name}: {'OK' if rc == 0 else msg}")
            self.root.after(0, lambda: self.status_var.set("; ".join(messages[-2:])))
            self.root.after(500, self.refresh)

        threading.Thread(target=worker, daemon=True).start()

    def show_logs(self, container: Container) -> None:
        if container.state.lower() == "missing":
            messagebox.showinfo(APP_NAME, f"{container.name} is not present, so there are no logs to show.")
            return
        win = self.popup(f"{container.name} logs", "900x560")
        box = ScrolledText(win, bg=PANEL, fg=TEXT, insertbackground=TEXT, font=("DejaVu Sans Mono", 10), wrap="word")
        box.pack(fill="both", expand=True, padx=10, pady=10)
        box.insert("1.0", "Loading logs...")
        box.configure(state="disabled")

        def worker() -> None:
            _rc, text = docker_logs(container.name)

            def finish() -> None:
                box.configure(state="normal")
                box.delete("1.0", "end")
                box.insert("1.0", text)
                box.configure(state="disabled")

            self.root.after(0, finish)

        threading.Thread(target=worker, daemon=True).start()

    def show_details(self, container: Container) -> None:
        win = self.popup(f"{container.name} details", "980x560")
        rows = [
            ("Name", container.name),
            ("ID", container.container_id),
            ("Image", container.image),
            ("State", container.state_label),
            ("Status", container.status_text),
            ("Uptime", container.uptime),
            ("Health", container.health_label),
            ("Port / Access", container.access or container.ports),
            ("Docker Ports", container.ports),
            ("Main Data Location", container.data_location),
            ("Expected Container", "yes" if container.expected else "no"),
        ]
        tree = ttk.Treeview(win, columns=("Field", "Value"), show="headings")
        tree.heading("Field", text="Field")
        tree.heading("Value", text="Value")
        tree.column("Field", width=140, anchor="w")
        tree.column("Value", width=760, anchor="w")
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        for field, value in rows:
            tree.insert("", "end", values=(field, value))

    def popup(self, title: str, geometry: str) -> tk.Toplevel:
        win = tk.Toplevel(self.root)
        win.title(f"{APP_NAME} - {title}")
        win.geometry(geometry)
        win.configure(bg=BG)
        head = tk.Frame(win, bg=PANEL, highlightbackground=LINE, highlightthickness=1)
        head.pack(fill="x", padx=10, pady=(10, 0))
        tk.Label(head, text=title.upper(), bg=PANEL, fg=TITLE, font=FONT_TITLE, anchor="w").pack(side="left", padx=10, pady=8)
        return win

    def run(self) -> None:
        self.root.mainloop()


def main() -> int:
    run_startup_discovery()
    DockerControlPanel().run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
