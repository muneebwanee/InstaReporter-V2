"""
InstaReporter-V2 — Utility Functions
Author: muneebwanee

Console output, file loading, validation, and logging helpers.
"""

import os
import re
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.table import Table
import pyfiglet

console = Console()


def print_banner():
    """Print the InstaReporter ASCII banner."""
    banner = pyfiglet.figlet_format("InstaReporter", font="smslant")

    version = "v3.0.0"
    author = "muneebwanee"
    repo = "github.com/muneebwanee/InstaReporter"

    console.print(banner, style="bold red")
    console.print(f"  {version}  •  {author}  •  {repo}", style="dim")
    console.print()


def load_accounts(filepath: str) -> list[dict]:
    """
    Load accounts from a file.

    Format: username:password (one per line)
    Supports comments (#) and blank lines.
    """
    accounts = []
    path = Path(filepath)

    if not path.exists():
        console.print(f"[yellow]⚠[/yellow] Accounts file not found: {filepath}")
        return accounts

    try:
        content = path.read_text(encoding="utf-8")
        for line_num, line in enumerate(content.splitlines(), 1):
            line = line.strip()

            # Skip empty lines and comments
            if not line or line.startswith("#"):
                continue

            # Parse username:password
            if ":" in line:
                parts = line.split(":", 1)
                username = parts[0].strip()
                password = parts[1].strip()

                if username and password:
                    accounts.append({
                        "username": username,
                        "password": password,
                        "line": line_num,
                    })
                else:
                    console.print(
                        f"[yellow]⚠[/yellow] Skipping malformed line {line_num}: {filepath}"
                    )
            else:
                console.print(
                    f"[yellow]⚠[/yellow] Invalid format on line {line_num}: {filepath}"
                )

    except Exception as e:
        console.print(f"[red]✗[/red] Error reading accounts: {e}")

    return accounts


def load_proxies(filepath: str) -> list[str]:
    """
    Load proxies from a file.

    Format: protocol://user:pass@host:port or protocol://host:port
    Supports comments (#) and blank lines.
    """
    proxies = []
    path = Path(filepath)

    if not path.exists():
        return proxies

    try:
        content = path.read_text(encoding="utf-8")
        for line in content.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line:
                proxies.append(line)
    except Exception as e:
        console.print(f"[red]✗[/red] Error reading proxies: {e}")

    return proxies


def load_config(filepath: str) -> dict:
    """Load configuration from JSON file."""
    default_config = {
        "max_threads": 10,
        "request_delay_min": 0.8,
        "request_delay_max": 2.5,
        "retry_failed": True,
        "max_retries": 3,
        "session_cache": True,
        "user_agent_pool_size": 50,
        "timeout": 30,
    }

    path = Path(filepath)
    if not path.exists():
        return default_config

    try:
        content = path.read_text(encoding="utf-8")
        loaded = json.loads(content)
        default_config.update(loaded)
        return default_config
    except Exception as e:
        console.print(f"[yellow]⚠[/yellow] Config error, using defaults: {e}")
        return default_config


def validate_username(username: str) -> Optional[str]:
    """
    Validate and clean an Instagram username.

    Instagram rules:
    - 1-30 characters
    - Letters, numbers, periods, underscores
    - No consecutive periods
    """
    # Strip @ if provided
    username = username.strip().lstrip("@")

    # Instagram username regex
    pattern = r"^(?!.*\.\.)[a-zA-Z0-9._]{1,30}$"

    if re.match(pattern, username):
        return username.lower()
    return None


class Logger:
    """Simple logger with levels and optional file output."""

    LEVELS = {
        "debug": 0,
        "info": 1,
        "warn": 2,
        "error": 3,
    }

    def __init__(self, name: str, level: str = "info", logfile: Optional[str] = None):
        self.name = name
        self.level = self.LEVELS.get(level, 1)
        self.logfile = logfile
        self._log_path: Optional[Path] = None

        if logfile:
            self._log_path = Path(logfile)
            self._log_path.parent.mkdir(parents=True, exist_ok=True)

    def debug(self, msg: str):
        if self.level <= 0:
            self._write(msg, "DEBUG", "dim")

    def info(self, msg: str):
        if self.level <= 1:
            self._write(msg, "INFO", "cyan")

    def warn(self, msg: str):
        if self.level <= 2:
            self._write(msg, "WARN", "yellow")

    def error(self, msg: str):
        if self.level <= 3:
            self._write(msg, "ERROR", "red")

    def _write(self, msg: str, level: str, style: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        prefix = f"[{timestamp}] [{self.name}] [{level}]"

        # Console output (only if interactive)
        if sys.stderr.isatty():
            console.print(f"[dim]{prefix}[/dim] [{style}]{msg}[/{style}]")

        # File output
        if self._log_path:
            try:
                with open(self._log_path, "a", encoding="utf-8") as f:
                    f.write(f"{prefix} {msg}\n")
            except Exception:
                pass


def format_duration(ms: float) -> str:
    """Format milliseconds into readable string."""
    if ms < 1000:
        return f"{ms:.0f}ms"
    elif ms < 60000:
        return f"{ms/1000:.1f}s"
    else:
        minutes = int(ms // 60000)
        seconds = (ms % 60000) / 1000
        return f"{minutes}m {seconds:.0f}s"
