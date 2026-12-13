"""Command line interface: fetch, parse, merge, render, build, check, review-sample, all."""

from typing import Annotated, Optional

import typer
from rich.console import Console

from .config import enabled_sources, load_config
from .licensing import license_file_tag, resolve_edition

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
    ed = resolve_edition(cfg, enabled_sources(cfg, exclude_source))
    console.print(f"sources: {', '.join(ed.sources)}")
    if ed.auto_excluded:
        console.print(f"auto-excluded (license): {', '.join(ed.auto_excluded)}")
    console.print(f"output license: [bold]{ed.license}[/bold] (file tag: {license_file_tag(cfg, ed.license)})")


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


def _manifest_paths(cfg, sid: str):
    from .paths import resolve

    return [resolve(f["path"]) for f in cfg["sources"][sid].get("files", [])]


@app.command()
def parse(
    exclude_source: ExcludeOpt = None,
    sample: SampleOpt = None,
    only: Annotated[Optional[list[str]], typer.Option("--only", help="Parse only these source IDs")] = None,
) -> None:
    """Parse raw data into SQLite (staging tables with provenance)."""
    import json as _json

    from .db import connect
    from .fetch import load_manifest, source_version
    from .paths import REPORTS_DIR

    cfg = load_config()
    sids = [s for s in enabled_sources(cfg, exclude_source) if not only or s in only]
    manifest = load_manifest()
    con = connect()
    report: dict = {}
    for sid in sids:
        sv = source_version(manifest, sid)
        files = _manifest_paths(cfg, sid)
        # English entries (enwikt) are only needed for the pivot in `merge`.
        needed = [f for f in files if not (sid == "enwikt" and "English" in f.name)]
        missing = [str(f) for f in needed if not f.exists()]
        if missing:
            console.print(f"[red]{sid}: missing {missing} – run fetch[/red]")
            raise typer.Exit(1)
        if sid == "fiwikt":
            from .parse_fiwikt import build_store, extract

            ttl = [f for f in files if "statistics" not in f.name]
            console.print(f"fiwikt: loading {len(ttl)} Turtle files into Oxigraph …")
            stats = extract(build_store(ttl), con, sv)
            unmapped = extract.last_unmapped  # type: ignore[attr-defined]
        elif sid == "fiwikt_dump":
            from .parse_fiwikt_dump import parse_dump

            console.print("fiwikt_dump: streaming dump …")
            stats, unmapped = parse_dump(con, files[0], sv, limit=sample)
        elif sid == "wikidata":
            from .parse_wikidata import iter_lexemes, parse_lexemes

            console.print("wikidata: streaming lexeme dump …")
            stats, unmapped = parse_lexemes(con, iter_lexemes(files[0]), sv), None
        elif sid == "enwikt":
            from .parse_kaikki import iter_jsonl, parse_entries, write_unmapped_report

            fi_file = next(f for f in files if "Finnish" in f.name)
            console.print("enwikt: streaming Finnish entries …")
            stats, unmapped = parse_entries(con, iter_jsonl(fi_file), sv, f"enwikt:{fi_file.name}")
            write_unmapped_report(unmapped, REPORTS_DIR / "unmapped_tags.md")
        elif sid == "dewikt":
            from .parse_dewikt import parse_entries as parse_de
            from .parse_kaikki import iter_jsonl

            console.print("dewikt: streaming German Wiktionary extract …")
            stats, unmapped = parse_de(con, iter_jsonl(files[0]), sv), None
        elif sid == "apertium":
            from .parse_apertium import parse_dix

            stats, unmapped = parse_dix(con, next(f for f in files if f.suffix == ".dix"), sv), None
        elif sid == "kotus":
            from .parse_kotus import parse_kotus

            stats, unmapped = parse_kotus(con, files[0], sv), None
        else:
            console.print(f"[yellow]{sid}: parser not implemented yet (phase 2)[/yellow]")
            continue
        report[sid] = {"source_version": sv, **stats}
        if unmapped:
            report[sid]["top_unmapped_labels"] = unmapped.most_common(40)
        console.print(f"[green]{sid}[/green] {stats}")
    con.close()
    out = REPORTS_DIR / "parse_stats.json"
    old = _json.loads(out.read_text()) if out.exists() else {}
    old.update(report)
    out.write_text(_json.dumps(old, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


@app.command("crosscheck-fiwikt")
def crosscheck_fiwikt(n: Annotated[int, typer.Option("--n")] = 500) -> None:
    """Compare DBnary and own dump parser; write reports/fiwikt_crosscheck_<date>.md."""
    from .crosscheck import crosscheck, write_report
    from .db import connect

    cfg = load_config()
    con = connect()
    res = crosscheck(con, n=n, dbnary_dump_version=cfg["sources"]["fiwikt"]["wiktionary_dump_version"])
    path = write_report(res)
    console.print(f"main path: [bold]{res['main_path']}[/bold] – report {path}")


@app.command()
def merge(exclude_source: ExcludeOpt = None, sample: SampleOpt = None,
          skip_pivot_extract: Annotated[bool, typer.Option("--skip-pivot-extract")] = False) -> None:
    """Build German translations (direct, Apertium, pivot) with confidence; attach Kotus."""
    from .db import connect
    from .fetch import load_manifest, source_version
    from .paths import PROJECT_ROOT, REPORTS_DIR, resolve
    from .provenance import write_provenance_report
    from .translations import attach_kotus, extract_pivot
    from .translations import merge as do_merge

    cfg = load_config()
    enabled = set(enabled_sources(cfg, exclude_source))
    con = connect()
    if "enwikt" in enabled and not skip_pivot_extract:
        en = next(resolve(f["path"]) for f in cfg["sources"]["enwikt"]["files"] if "English" in f["path"])
        console.print("pivot: scanning English translation tables …")
        st = extract_pivot(con, en, cfg, source_version(load_manifest(), "enwikt"), f"enwikt:{en.name}")
        console.print(f"pivot {st}")
    stats = do_merge(con, cfg, PROJECT_ROOT / "data" / "overrides.yaml", enabled)
    console.print(f"merge {stats}")
    if "kotus" in enabled:
        console.print(f"kotus {attach_kotus(con)}")
    path = write_provenance_report(con, cfg, merge_stats=stats)
    console.print(f"provenance report: {path}")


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
