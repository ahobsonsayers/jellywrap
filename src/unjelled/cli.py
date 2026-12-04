"""Command line: ingest and serve."""

from __future__ import annotations

import typer
import uvicorn

from .ingest import ingest as run_ingest
from .settings import ConfigError, Settings

VERSION = "0.1.0"

cli = typer.Typer(name="unjelled", help="A Jellyfin wrapped, as shareable cards", no_args_is_help=True)


@cli.command()
def ingest() -> None:
    """Read the Jellyfin server into the local cache."""
    try:
        settings = Settings.from_env()
    except ConfigError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)
    report = run_ingest(settings, progress=lambda m: typer.echo(f"  {m}"))
    typer.echo(
        f"{report.plays} plays -> {report.viewings} viewings, "
        f"{report.items} items ({report.unresolved} rows on missing items), "
        f"{report.series} series totals -> {report.path}"
    )


@cli.command()
def serve(
    host: str = typer.Option("127.0.0.1", help="Host to bind"),
    port: int = typer.Option(8000, help="Port to bind"),
    reload: bool = typer.Option(False, help="Enable auto-reload"),
) -> None:
    """Serve the page on localhost."""
    uvicorn.run("unjelled.app:app", host=host, port=port, reload=reload)


@cli.command()
def version() -> None:
    typer.echo(VERSION)


if __name__ == "__main__":
    cli()
