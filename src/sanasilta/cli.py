"""Command line interface: fetch, parse, merge, render, build, check, review-sample, all."""

from typing import Annotated, Optional

import typer
from rich.console import Console

from .config import enabled_sources, load_config
from .licensing import license_file_tag, output_license

app = typer.Typer(no_args_is_help=True, help="Sanasilta – Finnish-German dictionary builder")
console = Console()

ExcludeOpt = Annotated[
    Optional[list[str]],
    typer.Option("--exclude-source", help="Source ID to leave out (repeatable)"),
]
SampleOpt = Annotated[Optional[int], typer.Option("--sample", help="Limit to N lemmas")]


def _not_yet(phase: str) -> None:
    console.print(f"[yellow]Not implemented yet ({phase}).[/yellow]")
    raise typer.Exit(code=2)


@app.command()
def license_info(exclude_source: ExcludeOpt = None) -> None:
    """Show which output license results from the selected sources."""
    cfg = load_config()
    sids = enabled_sources(cfg, exclude_source)
    lic = output_license(cfg, sids)
    console.print(f"sources: {', '.join(sids)}")
    console.print(f"output license: [bold]{lic}[/bold] (file tag: {license_file_tag(cfg, lic)})")


@app.command()
def fetch(
    exclude_source: ExcludeOpt = None,
    force: Annotated[bool, typer.Option("--force", help="Re-download even if cached")] = False,
) -> None:
    """Download all sources into data/raw/ and update MANIFEST.json."""
    from .fetch import fetch_all

    cfg = load_config()
    results = fetch_all(cfg, enabled_sources(cfg, exclude_source), force=force)
    failed = False
    for r in results:
        colour = {"downloaded": "green", "cached": "cyan"}.get(r.status, "red")
        console.print(f"[{colour}]{r.status:15}[/{colour}] {r.key} {r.detail}")
        failed |= r.status in ("error", "missing_manual")
    if failed:
        raise typer.Exit(code=1)


@app.command()
def parse(sample: SampleOpt = None) -> None:
    """Parse raw data into SQLite."""
    _not_yet("phase 2")


@app.command()
def merge(exclude_source: ExcludeOpt = None, sample: SampleOpt = None) -> None:
    """Build German translations (direct, Apertium, pivot) with confidence."""
    _not_yet("phase 3")


@app.command()
def render(exclude_source: ExcludeOpt = None, sample: SampleOpt = None) -> None:
    """Render HTML pages."""
    _not_yet("phase 5")


@app.command()
def build(
    exclude_source: ExcludeOpt = None,
    sample: SampleOpt = None,
    stardict: Annotated[bool, typer.Option("--stardict")] = False,
) -> None:
    """Build the ZIM file (and optionally StarDict)."""
    _not_yet("phase 5")


@app.command()
def check() -> None:
    """Run automatic checks and write reports/check_<date>.md."""
    _not_yet("phase 6")


@app.command("review-sample")
def review_sample(n: Annotated[int, typer.Option("--n")] = 300) -> None:
    """Create a stratified review sample."""
    _not_yet("phase 7")


@app.command("all")
def all_(exclude_source: ExcludeOpt = None, sample: SampleOpt = None) -> None:
    """fetch -> parse -> merge -> render -> build -> check"""
    _not_yet("phases 1-6")


if __name__ == "__main__":
    app()
