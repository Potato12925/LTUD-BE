import os
import socket

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box


console = Console()


def get_local_ip():
    """Get the local network IP address."""

    try:
        with socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM
        ) as sock:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def create_table(title, rows):
    """Create a configuration table."""

    table = Table(
        title=title,
        title_style="bold green",
        box=box.SIMPLE,
        show_header=False,
        expand=True
    )

    table.add_column(
        style="bold white",
        width=23
    )

    table.add_column(style="cyan")

    for label, value in rows:
        table.add_row(label, str(value))

    return table


def show_server_banner(app, host, port, debug):
    """Display server startup information."""

    local_url = f"http://127.0.0.1:{port}"
    network_url = f"http://{get_local_ip()}:{port}"

    postgres_port = os.getenv("POSTGRES_PORT", "5432")
    postgres_db = os.getenv("POSTGRES_DB", "learngraph_db")

    pgadmin_port = os.getenv("PGADMIN_PORT", "5050")
    redis_host = app.config.get("REDIS_HOST", "127.0.0.1")
    redis_port = app.config.get("REDIS_PORT", 6379)
    redis_db = app.config.get("REDIS_DB", 0)

    swagger_path = app.config.get(
        "SWAGGER",
        {}
    ).get("specs_route", "/apidocs/")

    # Project title
    console.print(
        Panel(
            "[bold cyan]LEARNGRAPH BACKEND[/bold cyan]\n"
            "[white]Flask REST API[/white]",
            border_style="cyan",
            expand=True
        ),
        justify="center"
    )

    # Server configuration
    console.print(
        create_table(
            "SERVER CONFIGURATION",
            [
                ("Framework", "Flask"),
                (
                    "Environment",
                    "Development" if debug else "Non-debug"
                ),
                (
                    "Debug Mode",
                    "[green]Enabled[/green]"
                    if debug else "[red]Disabled[/red]"
                ),
                ("Host", host),
                ("Port", port),
            ]
        )
    )

    # Application endpoints
    endpoints = [
        ("Backend Local", local_url),
        ("API Base URL", f"{local_url}/api/v1"),
        ("Swagger UI", f"{local_url}{swagger_path}"),
    ]

    if host == "0.0.0.0":
        endpoints.insert(
            1,
            ("Backend Network", network_url)
        )

    console.print(
        create_table(
            "APPLICATION ENDPOINTS",
            endpoints
        )
    )

    # Database services
    console.print(
        create_table(
            "DATABASE SERVICES",
            [
                ("Engine", "PostgreSQL"),
                ("Database", postgres_db),
                ("Host", "127.0.0.1"),
                ("Port", postgres_port),
                (
                    "pgAdmin GUI",
                    f"http://127.0.0.1:{pgadmin_port}"
                ),
            ]
        )
    )

    # Redis service
    console.print(
        create_table(
            "CACHE & SESSION SERVICES",
            [
                ("Engine", "Redis"),
                ("Host", redis_host),
                ("Port", redis_port),
                ("DB", redis_db),
            ]
        )
    )

    console.rule(characters="-", style="cyan")

    console.print(
        "[bold yellow]Press CTRL+C to stop the server.[/]"
    )

    console.print()
