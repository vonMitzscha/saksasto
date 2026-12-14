"""Command line interface: fetch, parse, merge, render, build, check, review-sample, all."""

from typing import Annotated, Optional

import typer
from rich.console import Console

from .config import enabled_sources, load_config
from .licensing import license_file_tag, resolve_edition

app = typer.Typer(no_args_is_help=True, help="Saksasto – Finnish-German dictionary builder")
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
    refresh: Annotated[bool, typer.Option("--refresh", help="Re-download unversioned files (kaikki.org) if changed upstream")] = False,
) -> None:
    """Download all sources into data/raw/ and update MANIFEST.json."""
    from .fetch import fetch_all

    from .fetch import fetch_license_texts

    cfg = load_config()
    results = fetch_all(cfg, enabled_sources(cfg, exclude_source), force=force, refresh=refresh)
    results += fetch_license_texts(cfg)
    failed = False
    for r in results:
        colour = {"downloaded": "green", "cached": "cyan", "pruned": "yellow"}.get(r.status, "red")
        console.print(f"[{colour}]{r.status:15}[/{colour}] {r.key} {r.detail}")
        failed |= r.status in ("error", "missing_manual", "license_changed")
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


@app.command()
def forms(
    crosscheck_only: Annotated[bool, typer.Option("--crosscheck", help="Only run the generator crosscheck")] = False,
    no_omorfi: Annotated[bool, typer.Option("--no-omorfi")] = False,
) -> None:
    """Extra forms: compounds (compound_enwikt) and generated forms (omorfi) + crosscheck."""
    import json as _json

    from . import forms_extra as fx
    from .db import connect
    from .fetch import load_manifest, source_version
    from .paths import REPORTS_DIR, resolve

    cfg = load_config()
    con = connect()
    model = resolve(cfg["sources"]["omorfi"]["files"][0]["path"])
    if not (fx.OMORFI_DIR / "omorfi.generate.hfst").exists():
        import tarfile

        fx.OMORFI_DIR.mkdir(parents=True, exist_ok=True)
        with tarfile.open(model) as t:
            for m in t.getmembers():
                if m.name.endswith(".hfst"):
                    m.name = m.name.split("/")[-1]
                    t.extract(m, fx.OMORFI_DIR)
    res = fx.crosscheck(con)
    path = fx.write_crosscheck_report(res)
    console.print(f"crosscheck: precision {res['precision']:.1%} -> {path}")
    if crosscheck_only:
        return
    m = load_manifest()
    versions = {s: source_version(m, s) for s in ("enwikt", "omorfi")}
    fi = next(resolve(f["path"]) for f in cfg["sources"]["enwikt"]["files"] if "Finnish" in f["path"])
    allowed = None if res["precision"] >= 0.95 else set(res["allowed_features"])
    stats = fx.run(con, fi, versions, use_omorfi=not no_omorfi, allowed_features=allowed)
    stats["omorfi_features_allowed"] = len(allowed) if allowed is not None else "all"
    stats["omorfi_crosscheck_precision"] = round(res["precision"], 4)
    console.print(stats)
    out = REPORTS_DIR / "parse_stats.json"
    old = _json.loads(out.read_text()) if out.exists() else {}
    old["forms_extra"] = stats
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


def _sample_words(con, n: int | None) -> list[str]:
    from .forms import select_sample
    from .paths import WORK_DIR

    if not n:
        return [w for (w,) in con.execute("SELECT DISTINCT word FROM lemma ORDER BY word")]
    f = WORK_DIR / f"sample_{n}.txt"
    if f.exists():
        return f.read_text(encoding="utf-8").split("\n")
    import yaml

    from .paths import PROJECT_ROOT

    golden = yaml.safe_load((PROJECT_ROOT / "tests/golden.yaml").read_text(encoding="utf-8"))
    must = ["talo", "olla", "kuusi", "voi", "mennä", "käydä", "mutsi", "kämppä", "kuin"]
    for k, cases in golden.items():
        must += [c["word"] for c in cases if "word" in c]
    words = select_sample(con, n, must)
    f.write_text("\n".join(words), encoding="utf-8")
    return words


@app.command()
def render(
    exclude_source: ExcludeOpt = None,
    sample: SampleOpt = None,
    design: Annotated[str, typer.Option("--design", help="a | b | c")] = "a",
    preview: Annotated[Optional[list[str]], typer.Option("--preview", help="Write these pages as local HTML")] = None,
    out: Annotated[str, typer.Option("--out")] = "docs/design",
) -> None:
    """Render local HTML previews (design proposals). The ZIM build renders in memory."""
    from .db import connect
    from .paths import resolve
    from .site import Site, style_css

    cfg = load_config()
    con = connect()
    words = _sample_words(con, sample)
    site = Site(con, cfg, enabled_sources(cfg, exclude_source), words, design, link_suffix=".html")
    d = resolve(out) / design
    (d / "-").mkdir(parents=True, exist_ok=True)
    (d / "info").mkdir(exist_ok=True)
    (d / "-" / "style.css").write_text(style_css(design), encoding="utf-8")
    from .paths import STATIC_DIR

    (d / "-" / "app.js").write_text((STATIC_DIR / "app.js").read_text(encoding="utf-8"), encoding="utf-8")
    (d / "index.html").write_text(site.index(), encoding="utf-8")
    for path, title, html_ in site.license_pages():
        (d / f"{path}.html").write_text(html_, encoding="utf-8")
    wanted = set(preview or [])
    n = 0
    linked: set[str] = set()
    for path, title, html_, _src in site.entries():
        if not wanted or title in wanted:
            (d / f"{path}.html").write_text(html_, encoding="utf-8")
            n += 1
            page = site.builder.build(title)
            linked |= {t["term"] for h in page["homographs"] for t in h["translations"]}
    (d / "de").mkdir(exist_ok=True)
    for path, title, html_ in site.german_pages():
        if not wanted or path[3:] in linked:
            (d / f"{path}.html").write_text(html_, encoding="utf-8")
    choices = list(site.choices())
    for path, title, html_ in choices[:3]:
        (d / f"{path}.html").write_text(html_, encoding="utf-8")
    console.print(f"design {design}: {n} entries, {min(3, len(choices))} choice pages -> {d}")
    console.print(f"form index: {site.stats}")


@app.command()
def build(
    exclude_source: ExcludeOpt = None,
    sample: SampleOpt = None,
    design: Annotated[str, typer.Option("--design")] = "a",
    stardict: Annotated[bool, typer.Option("--stardict")] = False,
    forms_level: Annotated[Optional[str], typer.Option("--forms-level", help="core | all (default: config)")] = None,
) -> None:
    """Build the ZIM file (license and file name derived from the sources)."""
    import json as _json
    from datetime import date

    from .build_zim import build as build_zim
    from .db import connect
    from .paths import DIST_DIR, REPORTS_DIR
    from .site import Site

    import copy

    cfg = copy.deepcopy(load_config())
    if forms_level:
        cfg["forms"]["level"] = forms_level
    con = connect()
    words = _sample_words(con, sample)
    site = Site(con, cfg, enabled_sources(cfg, exclude_source), words, design)
    tag = cfg["licenses"]["info"][site.edition.license]["file_tag"]
    suffix = (f"_sample{sample}" if sample else "") + ("_formsall" if forms_level == "all" else "")
    out = DIST_DIR / f"saksasto_fi-de_{tag}_{date.today():%Y-%m}{suffix}.zim"
    console.print(f"building {out.name} ({site.edition.license}; {len(words)} headwords) …")
    stats = build_zim(site, cfg, out)
    stats.update({"form_index": site.stats, "file": out.name})
    console.print(stats)
    log = REPORTS_DIR / "build_stats.json"
    old = _json.loads(log.read_text()) if log.exists() else {}
    old[out.name] = stats
    log.write_text(_json.dumps(old, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if stardict:
        console.print("[yellow]StarDict: phase 5[/yellow]")


@app.command()
def check(
    zim: Annotated[Optional[list[str]], typer.Option("--zim", help="ZIM files in dist/ (default: all non-sample)")] = None,
    skip_zimcheck: Annotated[bool, typer.Option("--skip-zimcheck")] = False,
) -> None:
    """Run automatic checks and write reports/check_<date>.md (exit 1 on errors)."""
    from .checks import run_checks
    from .db import connect
    from .paths import DIST_DIR

    cfg = load_config()
    zims = [DIST_DIR / z for z in zim] if zim else sorted(
        p for p in DIST_DIR.glob("*.zim") if "_sample" not in p.name and "_formsall" not in p.name)
    ok, path = run_checks(connect(), cfg, zims, skip_zimcheck)
    console.print(("[green]OK[/green] " if ok else "[red]FEHLER[/red] ") + str(path))
    if not ok:
        raise typer.Exit(1)


@app.command("review-sample")
def review_sample(n: Annotated[int, typer.Option("--n")] = 300, seed: Annotated[int, typer.Option("--seed")] = 7) -> None:
    """Create a stratified review sample (reports/review_input_<date>.jsonl)."""
    from .db import connect
    from .review import build_sample

    cfg = load_config()
    path = build_sample(connect(), cfg, set(enabled_sources(cfg)), n, seed)
    console.print(f"review sample -> {path}")


@app.command()
def release(tag: Annotated[Optional[str], typer.Option("--tag")] = None) -> None:
    """Phase 8: source package, SHA256SUMS, RELEASE_NOTES.md and git tag for the built ZIM files."""
    import json as _json
    import subprocess
    from datetime import date

    from .paths import DIST_DIR, PROJECT_ROOT, REPORTS_DIR
    from .release import release_notes, sha256sums, source_package

    cfg = load_config()
    stamp = f"{date.today():%Y-%m}"
    zims = sorted(p for p in DIST_DIR.glob(f"saksasto_fi-de_*_{stamp}.zim"))
    if len(zims) != 2:
        console.print(f"[red]expected 2 ZIM files for {stamp}, found {[z.name for z in zims]}[/red]")
        raise typer.Exit(1)
    builds = _json.loads((REPORTS_DIR / "build_stats.json").read_text())
    commits = {builds.get(z.name, {}).get("commit") for z in zims}
    if len(commits) != 1 or None in commits:
        console.print(f"[red]ZIM files were built from different/unknown commits: {commits}[/red]")
        raise typer.Exit(1)
    commit = commits.pop()
    tag = tag or next_tag(f"v{date.today():%Y.%m}")
    src, counts = source_package(stamp, commit)
    files = zims + [src]
    notes = release_notes(cfg, commit, tag, files, counts)
    sums = sha256sums(files + [notes])
    subprocess.run(["git", "tag", "-a", tag, commit, "-m", f"Saksasto release {tag}"], cwd=PROJECT_ROOT, check=True)
    console.print(f"release {tag} @ {commit}: {[f.name for f in files]} + {notes.name}, {sums.name}")


def next_tag(base: str) -> str:
    """base if free, else base.1, base.2 … (tags from earlier releases of the same month)."""
    import subprocess

    from .paths import PROJECT_ROOT

    tags = set(subprocess.run(["git", "tag", "--list", f"{base}*"], cwd=PROJECT_ROOT,
                              capture_output=True, text=True, check=True).stdout.split())
    if base not in tags:
        return base
    n = 1
    while f"{base}.{n}" in tags:
        n += 1
    return f"{base}.{n}"


@app.command()
def site(
    tag: Annotated[Optional[str], typer.Option("--tag", help="Published GitHub release (default: latest)")] = None,
    local: Annotated[bool, typer.Option("--local", help="Preview from dist/ without GitHub")] = False,
    out: Annotated[str, typer.Option("--out")] = "dist/site",
) -> None:
    """Product page for GitHub Pages (dist/site/) from a release and the check figures."""
    import subprocess
    from datetime import date

    from .onepage import build_site, release_info
    from .paths import DIST_DIR, resolve

    cfg = load_config()
    if local:
        files = sorted(DIST_DIR.glob("saksasto_*_????-??.*")) + sorted(DIST_DIR.glob("SHA256SUMS"))
        last = subprocess.run(["git", "describe", "--tags", "--abbrev=0"], capture_output=True, text=True).stdout.strip()
        rel = {"tagName": tag or last or "lokal", "publishedAt": date.today().isoformat(),
               "url": f"https://github.com/{cfg['project']['repo']}/releases",
               "assets": [{"name": f.name, "size": f.stat().st_size} for f in files]}
    else:
        rel = release_info(cfg["project"]["repo"], tag or subprocess.run(
            ["gh", "release", "view", "--repo", cfg["project"]["repo"], "--json", "tagName", "-q", ".tagName"],
            capture_output=True, text=True, check=True).stdout.strip())
    console.print(f"site for {rel['tagName']} -> {build_site(cfg, rel, resolve(out))}")


@app.command("update-sources")
def update_sources(
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Only show newer versions")] = False,
    out: Annotated[Optional[str], typer.Option("--out", help="Write the change list as Markdown")] = None,
) -> None:
    """Find the newest upstream versions (DBnary, Wikimedia dumps, Apertium) and update config.yaml."""
    from .latest import find_changes, update_config
    from .paths import resolve

    changes, notes = find_changes(load_config())
    lines = [f"- `{c.source_id}`: {c.old} → {c.new}" for c in changes] or ["- keine neuen datierten Quellstände"]
    lines += [f"- Hinweis: {n}" for n in notes]
    lines.append("- kaikki.org (enwikt, dewikt): Stand wird beim Abruf über Last-Modified geprüft")
    for line in lines:
        console.print(line)
    if out:
        resolve(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    if changes and not dry_run:
        update_config(changes)
        console.print("[green]config.yaml updated[/green]")


@app.command("all")
def all_(
    latest: Annotated[bool, typer.Option("--latest", help="First update sources to the newest upstream versions")] = False,
    no_release: Annotated[bool, typer.Option("--no-release", help="Skip source package / notes / tag")] = False,
    tag: Annotated[Optional[str], typer.Option("--tag")] = None,
) -> None:
    """Whole pipeline: [update-sources] -> fetch -> parse -> forms -> crosscheck -> merge ->
    build (GPL + CC BY-SA) -> check -> release. Stops at the first failing step."""
    import time

    steps = []
    if latest:
        steps.append(("update-sources", lambda: update_sources(dry_run=False, out=None)))
    steps += [
        ("fetch", lambda: fetch(exclude_source=None, force=False, refresh=latest)),
        ("parse", lambda: parse(exclude_source=None, sample=None, only=None)),
        ("forms", lambda: forms(crosscheck_only=False, no_omorfi=False)),
        ("crosscheck-fiwikt", lambda: crosscheck_fiwikt(n=500)),
        ("merge", lambda: merge(exclude_source=None, sample=None, skip_pivot_extract=False)),
        ("build gpl", lambda: build(exclude_source=None, sample=None, design="a", stardict=False, forms_level=None)),
        ("build ccbysa", lambda: build(exclude_source=["apertium"], sample=None, design="a", stardict=False,
                                       forms_level=None)),
        ("check", lambda: check(zim=None, skip_zimcheck=False)),
    ]
    if not no_release:
        steps.append(("release", lambda: release(tag=tag)))
    t_all = time.time()
    for name, fn in steps:
        t0 = time.time()
        console.rule(f"[bold]{name}")
        fn()
        console.print(f"[dim]{name}: {time.time() - t0:.0f} s[/dim]")
    console.print(f"[green]all done in {(time.time() - t_all) / 60:.1f} min[/green]")


if __name__ == "__main__":
    app()
