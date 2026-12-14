"""Phase 6: automatic checks -> reports/check_<date>.md (non-zero exit on errors)."""

from __future__ import annotations

import json
import sqlite3
import subprocess
from collections import Counter
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from .config import enabled_sources
from .forms import prominence
from .licensing import resolve_edition
from .paths import DIST_DIR, PROJECT_ROOT, REPORTS_DIR
from .translations import confidence

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
OPTIONAL_CLOSE = {"li", "p", "dt", "dd", "tr", "td", "th", "thead", "tbody", "option"}


class TagBalance(HTMLParser):
    """Minimal well-formedness check: every non-void element is closed in order."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.errors: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        while self.stack and self.stack[-1] != tag and self.stack[-1] in OPTIONAL_CLOSE:
            self.stack.pop()
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f"unexpected </{tag}>")
            return
        self.stack.pop()

    def close(self):
        super().close()
        rest = [t for t in self.stack if t not in OPTIONAL_CLOSE]
        if rest:
            self.errors.append("unclosed " + ",".join(rest))


def html_ok(text: str) -> list[str]:
    p = TagBalance()
    p.feed(text)
    p.close()
    return p.errors


def zimcheck(zim: Path) -> tuple[bool, str]:
    cmd = ["docker", "run", "--rm", "--platform", "linux/amd64", "-v", f"{zim.parent}:/data",
           "ghcr.io/openzim/zim-tools", "zimcheck", "-A", f"/data/{zim.name}"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
    except Exception as e:  # noqa: BLE001
        return False, f"zimcheck not runnable: {e}"
    out = (r.stdout + r.stderr).strip().splitlines()
    ok = any("Overall Test Status: Pass" in line for line in out)
    return ok, "\n".join(line for line in out if "[ERROR]" in line or "Status" in line or "WARNING" in line[:20])[-3000:]


def check_zim(zim: Path, forbidden_sources: set[str]) -> dict:
    """Walk all entries: redirect targets, empty pages, HTML balance, provenance meta."""
    from libzim.reader import Archive

    a = Archive(str(zim))
    st: Counter = Counter()
    bad: list[str] = []
    for i in range(a.all_entry_count):
        e = a.get_entry_by_id(i)
        if e.is_redirect:
            st["redirects"] += 1
            try:
                t = e.get_redirect_entry()
                if t.is_redirect:
                    st["redirect_chains"] += 1
            except Exception:  # noqa: BLE001
                st["redirect_target_missing"] += 1
                if len(bad) < 20:
                    bad.append(f"redirect target missing: {e.path}")
            continue
        item = e.get_item()
        if item.mimetype != "text/html":
            continue
        st["html_pages"] += 1
        text = bytes(item.content).decode("utf-8", "replace")
        if len(text) < 300 or "<main" not in text:
            st["empty_pages"] += 1
            if len(bad) < 20:
                bad.append(f"empty page: {e.path}")
        errs = html_ok(text)
        if errs:
            st["html_errors"] += 1
            if len(bad) < 20:
                bad.append(f"html {e.path}: {errs[:2]}")
        if 'name="saksasto:sources"' in text:
            meta = text.split('name="saksasto:sources" content="', 1)[1].split('"', 1)[0]
            if set(meta.split(",")) & forbidden_sources:
                st["forbidden_source_on_page"] += 1
                if len(bad) < 20:
                    bad.append(f"forbidden source on {e.path}: {meta}")
    return {"stats": dict(st), "examples": bad}


def coverage(con: sqlite3.Connection, cfg: dict[str, Any], excluded: set[str]) -> dict:
    thr = cfg["translations"]["display_threshold"]
    total = con.execute("SELECT count(DISTINCT word) FROM lemma").fetchone()[0]
    shown_words: set[str] = set()
    only_apertium_shown = 0
    for word, evj in con.execute("SELECT l.word, t.evidence_json FROM translation_de t JOIN lemma l ON l.id=t.lemma_id"):
        ev = json.loads(evj)
        if confidence(cfg, ev, excluded) >= thr:
            shown_words.add(word)
            srcs = {e["source_id"] for e in ev if e["source_id"] != "override"} - excluded
            if "apertium" in excluded and not srcs:
                only_apertium_shown += 1
    score = prominence(con)
    words = {w for (w,) in con.execute("SELECT DISTINCT word FROM lemma")}
    top = [w for w, _ in score.most_common() if w in words][:5000]
    with_forms = {w for (w,) in con.execute(
        "SELECT DISTINCT l.word FROM lemma l WHERE (SELECT count(*) FROM form f WHERE f.lemma_id=l.id) >= 3")}
    has_extra = con.execute("SELECT 1 FROM sqlite_master WHERE name='form_extra'").fetchone()
    if has_extra:
        srcs = [s for s in ("compound_enwikt", "omorfi") if s not in excluded]
        if srcs:
            q = f"SELECT DISTINCT l.word FROM form_extra f JOIN lemma l ON l.id=f.lemma_id WHERE f.source_id IN ({','.join('?'*len(srcs))})"
            with_forms |= {w for (w,) in con.execute(q, srcs)}
    kotus = set()
    if "kotus" not in excluded:
        kotus = {w for (w,) in con.execute("SELECT DISTINCT l.word FROM lemma_kotus k JOIN lemma l ON l.id=k.lemma_id")}
    enwikt_type = {w for (w,) in con.execute("SELECT DISTINCT word FROM lemma WHERE kotus_type IS NOT NULL")}
    infl_words = {w for (w,) in con.execute(
        "SELECT DISTINCT word FROM lemma WHERE pos IN ('noun','adj','verb','name','num','pron')")}
    pct = lambda a, b: round(100 * a / b, 1) if b else 0.0  # noqa: E731
    return {
        "headwords": total,
        "with_translation_pct": pct(len(shown_words), total),
        "top5000_with_translation_pct": pct(len(set(top) & shown_words), len(top)),
        "inflecting_with_table_pct": pct(len(infl_words & with_forms), len(infl_words)),
        "top5000_with_table_pct": pct(len(set(top) & infl_words & with_forms), len(set(top) & infl_words)),
        "inflecting_with_kotus_type_pct": pct(len(infl_words & kotus), len(infl_words)),
        "inflecting_with_any_type_pct": pct(len(infl_words & (kotus | enwikt_type)), len(infl_words)),
        "shown_pairs_without_remaining_evidence": only_apertium_shown,
    }


def run_pytest() -> tuple[bool, str]:
    r = subprocess.run(["uv", "run", "pytest", "-q"], cwd=PROJECT_ROOT, capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or [""])[-1]
    return r.returncode == 0, last


def edition_key(zim_name: str) -> str:
    """'saksasto_fi-de_gpl_2026-12.zim' -> 'saksasto_fi-de_gpl.zim' (compare across months)."""
    import re

    return re.sub(r"_\d{4}-\d{2}", "", zim_name)


def regression_errors(cur: dict[str, Any], prev: dict[str, Any], limits: dict[str, Any]) -> list[str]:
    """Hard limits against the previous run (config checks.regression_fail); empty if no previous run."""
    out = []
    if not prev or not limits:
        return out
    max_pp = limits.get("max_pct_drop_pp")
    for k in limits.get("pct_keys", []):
        if isinstance(cur.get(k), (int, float)) and isinstance(prev.get(k), (int, float)) and max_pp is not None:
            if cur[k] < prev[k] - max_pp:
                out.append(f"{k} {prev[k]} -> {cur[k]} (> {max_pp} pp)")
    for k, rel in limits.get("max_rel_change", {}).items():
        a, b = prev.get(k), cur.get(k)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and a:
            if abs(b - a) / a > rel:
                out.append(f"{k} {a} -> {b} (> {rel:.0%})")
    return out


def run_checks(con: sqlite3.Connection, cfg: dict[str, Any], zims: list[Path], skip_zimcheck: bool = False) -> tuple[bool, Path]:
    today = date.today().isoformat()
    errors: list[str] = []
    L = [f"# Prüfbericht {today}", "", "Erzeugt von `saksasto check`. Alle Zahlen aus Skripten.", ""]
    ok, summary = run_pytest()
    L += ["## Tests", "", f"- pytest: {'**grün**' if ok else '**FEHLER**'} – {summary}", ""]
    if not ok:
        errors.append("pytest")
    builds = json.loads((REPORTS_DIR / "build_stats.json").read_text()) if (REPORTS_DIR / "build_stats.json").exists() else {}
    history_f = REPORTS_DIR / "check_history.json"
    history = json.loads(history_f.read_text()) if history_f.exists() else {}
    current: dict[str, Any] = {}
    for zim in zims:
        name = zim.name
        bs = builds.get(name, {})
        excluded = set(cfg["sources"]) - set(bs.get("sources", enabled_sources(cfg)))
        L += [f"## {name}", ""]
        if not skip_zimcheck:
            zok, zout = zimcheck(zim)
            L += [f"- zimcheck: {'**Pass**' if zok else '**FEHLER**'}", ""]
            if zout:
                L += ["```", zout, "```", ""]
            if not zok:
                errors.append(f"zimcheck {name}")
        res = check_zim(zim, excluded & {"apertium", "omorfi", "kotus"})
        s = res["stats"]
        for k in ("redirect_target_missing", "empty_pages", "html_errors", "forbidden_source_on_page"):
            if s.get(k):
                errors.append(f"{k} {name}")
        cov = coverage(con, cfg, excluded)
        if cov["shown_pairs_without_remaining_evidence"]:
            errors.append(f"pairs only from excluded source {name}")
        size_mb = round(zim.stat().st_size / 1e6, 1)
        cur = {"size_mb": size_mb, "seconds": bs.get("seconds"), "entries": bs.get("entries"),
               "german_pages": bs.get("german_pages"), "redirects": s.get("redirects"),
               "html_pages": s.get("html_pages"), **cov}
        current[name] = cur
        prev = history.get("last", {}).get(name) or history.get("by_edition", {}).get(edition_key(name), {})
        L += ["| Kennzahl | Wert | voriger Lauf |", "|---|---:|---:|"]
        for k, v in cur.items():
            pv = prev.get(k, "–")
            flag = ""
            if isinstance(v, (int, float)) and isinstance(pv, (int, float)) and k.endswith("pct") and v < pv - 0.5:
                flag = " ⚠ Regression"
            L.append(f"| {k} | {v} | {pv}{flag} |")
        for problem in regression_errors(cur, prev, cfg.get("checks", {}).get("regression_fail", {})):
            errors.append(f"regression {name}: {problem}")
        L += ["", f"- Weiterleitungsketten: {s.get('redirect_chains', 0)}; fehlende Ziele: {s.get('redirect_target_missing', 0)}; "
                  f"leere Seiten: {s.get('empty_pages', 0)}; HTML-Fehler: {s.get('html_errors', 0)}; "
                  f"verbotene Quelle auf Seite: {s.get('forbidden_source_on_page', 0)}", ""]
        if res["examples"]:
            L += ["Beispiele:", ""] + [f"- {x}" for x in res["examples"]] + [""]
    L += ["## Ergebnis", "", "**Alle Prüfungen bestanden.**" if not errors else "**Fehler:** " + ", ".join(errors), ""]
    path = REPORTS_DIR / f"check_{today}.md"
    path.write_text("\n".join(L), encoding="utf-8")
    if not errors:
        history["last"] = {**history.get("last", {}), **current}
        history["by_edition"] = {**history.get("by_edition", {}),
                                 **{edition_key(n): {**v, "file": n} for n, v in current.items()}}
        history_f.write_text(json.dumps(history, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return not errors, path
