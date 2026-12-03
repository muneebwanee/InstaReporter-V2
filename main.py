#!/usr/bin/env python3
"""
InstaReporter-V2 — Advanced Instagram Mass Reporting Engine
Author: muneebwanee
Repository: https://github.com/muneebwanee/InstaReporter-V2
License: MIT

Async engine. Concurrent reporting. Stealth headers.
"""

import argparse
import asyncio
import json
import os
import sys
import signal
from pathlib import Path

# Third-party
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.table import Table
from rich.progress import (
    Progress, SpinnerColumn, BarColumn,
    TextColumn, TimeElapsedColumn, MofNCompleteColumn
)

# Local
from core.engine import ReportEngine
from core.utils import (
    print_banner, load_accounts, load_proxies,
    load_config, validate_username
)

console = Console()

REPORT_TYPES = {
    1: "spam",
    2: "impersonation",
    3: "inappropriate",
    4: "harassment",
    5: "self_injury",
    6: "violence",
    7: "hate_speech",
    8: "scam_fraud",
}


def parse_args():
    p = argparse.ArgumentParser(
        prog="InstaReporter-V2",
        description="Advanced Instagram Mass Reporting Engine",
        epilog="Author: muneebwanee | GitHub: https://github.com/muneebwanee"
    )
    p.add_argument("--web", action="store_true",
                   help="Launch web dashboard on localhost:8000")
    p.add_argument("--cli", action="store_true",
                   help="Run in CLI mode (default)")
    p.add_argument("--target", "-t", type=str, default=None,
                   help="Target Instagram username")
    p.add_argument("--accounts", "-a", type=str, default="accounts.txt",
                   help="Path to accounts file")
    p.add_argument("--proxies", "-p", type=str, default="proxies.txt",
                   help="Path to proxies file")
    p.add_argument("--type", type=int, default=1, choices=list(REPORT_TYPES.keys()),
                   help="Report type code (1-8)")
    p.add_argument("--threads", type=int, default=10,
                   help="Max concurrent workers")
    p.add_argument("--config", "-c", type=str, default="config/settings.json",
                   help="Path to config file")
    p.add_argument("--no-color", action="store_true",
                   help="Disable colored output")

    return p.parse_args()


async def run_cli(args, config):
    """Execute a full reporting run in CLI mode."""
    target = args.target

    if not target:
        console.print("[bold red]✗[/bold red] No target specified.")
        console.print("Usage: python main.py --cli --target <username>")
        return

    target = validate_username(target)
    if not target:
        console.print(f"[bold red]✗[/bold red] Invalid username: {args.target}")
        return

    accounts = load_accounts(args.accounts)
    if not accounts:
        console.print(f"[bold red]✗[/bold red] No accounts found in {args.accounts}")
        return

    proxies = load_proxies(args.proxies)
    report_type = REPORT_TYPES[args.type]

    # ---- Summary panel ----
    summary = Table(show_header=False, box=None, padding=(0, 2))
    summary.add_column(style="dim")
    summary.add_column(style="bold")

    summary.add_row("Target", f"@{target}")
    summary.add_row("Accounts", str(len(accounts)))
    summary.add_row("Proxies", str(len(proxies)) if proxies else "Direct")
    summary.add_row("Report Type", f"{args.type} ({report_type})")
    summary.add_row("Threads", str(args.threads))
    summary.add_row("Mode", "CLI")

    console.print()
    console.print(Panel(
        summary,
        title="[bold]InstaReporter — Operation Parameters[/bold]",
        border_style="red",
        expand=False
    ))
    console.print()

    # ---- Build engine ----
    engine = ReportEngine(
        accounts=accounts,
        proxies=proxies,
        config=config,
        max_threads=args.threads,
    )

    # ---- Execute with progress ----
    stats = {
        "total": len(accounts),
        "authenticated": 0,
        "auth_failed": 0,
        "reports_sent": 0,
        "reports_failed": 0,
    }

    with Progress(
        SpinnerColumn(style="red"),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(bar_width=40, style="red", complete_style="red"),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        console=console,
    ) as progress:

        auth_task = progress.add_task("[bold]Authenticating accounts...", total=len(accounts))
        report_task = progress.add_task("[bold]Submitting reports...", total=len(accounts))

        def on_auth_result(success: bool):
            if success:
                stats["authenticated"] += 1
            else:
                stats["auth_failed"] += 1
            progress.advance(auth_task)

        def on_report_result(success: bool):
            if success:
                stats["reports_sent"] += 1
            else:
                stats["reports_failed"] += 1
            progress.advance(report_task)

        engine.on_auth = on_auth_result
        engine.on_report = on_report_result

        await engine.run(target=target, report_type=report_type)

    # ---- Final results ----
    console.print()
    results = Table(title="Operation Results", border_style="red")
    results.add_column("Metric", style="dim")
    results.add_column("Value", style="bold")

    results.add_row("Total Accounts", str(stats["total"]))
    results.add_row("Authenticated", f"[green]{stats['authenticated']}[/green]")
    results.add_row("Auth Failures", f"[red]{stats['auth_failed']}[/red]")
    results.add_row("Reports Sent", f"[green]{stats['reports_sent']}[/green]")
    results.add_row("Report Failures", f"[red]{stats['reports_failed']}[/red])

    hit_rate = (stats["reports_sent"] / max(1, stats["authenticated"])) * 100
    results.add_row("Success Rate", f"{hit_rate:.1f}%")

    console.print(results)
    console.print()

    if stats["reports_sent"] > 0:
        console.print(Panel(
            f"[bold green]✓ {stats['reports_sent']} reports submitted against @{target}[/bold green]",
            border_style="green"
        ))
    else:
        console.print(Panel(
            "[bold red]✗ No reports were successfully submitted.[/bold red]",
            border_style="red"
        ))


async def run_web(config):
    """Launch the web dashboard."""
    console.print()
    console.print(Panel(
        "[bold]InstaReporter Web Dashboard[/bold]\n"
        f"[dim]Launching on http://localhost:8000[/dim]",
        border_style="cyan"
    ))
    console.print()

    # Simple built-in HTTP server for the web UI
    from http.server import HTTPServer, SimpleHTTPRequestHandler
    import webbrowser
    import threading

    web_dir = Path(__file__).parent / "web"

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(web_dir), **kw)

        def log_message(self, fmt, *args):
            pass  # Suppress noisy request logs

    server = HTTPServer(("localhost", 8000), Handler)

    def serve():
        server.serve_forever()

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()

    # Auto-open browser
    webbrowser.open("http://localhost:8000")

    # API endpoint (simple JSON over HTTP for the frontend)
    # In production, replace with aiohttp.web
    console.print("[dim]Dashboard running. Press Ctrl+C to stop.[/dim]")
    try:
        while True:
            await asyncio.sleep(1)
    except (KeyboardInterrupt, asyncio.CancelledError):
        server.shutdown()
        console.print("\n[yellow]Dashboard stopped.[/yellow]")


def main():
    args = parse_args()
    config = load_config(args.config)

    print_banner()

    if args.web:
        asyncio.run(run_web(config))
    else:
        # Default to CLI if target provided, else show help
        if not args.target:
            console.print()
            console.print("[bold yellow]No target specified.[/bold yellow]")
            console.print()
            console.print("[dim]CLI mode:[/dim]  python main.py --target <username>")
            console.print("[dim]Web mode:[/dim]   python main.py --web")
            console.print()
            return
        asyncio.run(run_cli(args, config))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console = Console()
        console.print("\n[yellow]Interrupted. Exiting.[/yellow]")
        sys.exit(0)
