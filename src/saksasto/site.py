"""Generate all pages (entries, choice pages, start page, license pages) as (path, title, html)."""

from __future__ import annotations

import html
import json
import random
import sqlite3
from typing import Any, Iterator

from .config import load_config
from .external_links import kielitoimisto_link  # noqa: F401
from .fetch import load_manifest, source_version
from .licensing import attribution_texts, resolve_edition
from .paths import PROJECT_ROOT, STATIC_DIR, resolve
from .render import POS_DE, PageBuilder, de_path, describe_marks, href, make_env, page_path
from .ses_links import load_ses_links

SOURCE_NAMES = {"enwikt": "en.wiktionary", "dewikt": "de.wiktionary", "fiwikt": "fi.wiktionary (DBnary)",
                "fiwikt_dump": "fi.wiktionary", "wikidata": "Wikidata", "kotus": "Kotus",
                "apertium": "Apertium", "ses": "SES", "ses_ssa_de": "SES/SSA"}
EXAMPLE_WORDS = ["talo", "olla", "kuusi", "talossa", "mutsi", "Haus"]
# Start page source overview: (source ids, display name, link, role, license label)
HOME_SOURCES = [
    (("fiwikt", "fiwikt_dump"), "Wikisanakirja (fi.wiktionary)", "https://fi.wiktionary.org/",
     "finnische Erklärungen, Gebrauchsangaben, deutsche Übersetzungen", "CC BY-SA 4.0"),
    (("enwikt",), "English Wiktionary über kaikki.org", "https://kaikki.org/dictionary/Finnish/",
     "Bedeutungen, Beispiele, Beugungstabellen, Herkunft; Brücke über Englisch", "CC BY-SA 4.0"),
    (("dewikt",), "Deutsches Wiktionary", "https://de.wiktionary.org/",
     "direkte Paare Deutsch–Finnisch", "CC BY-SA 4.0"),
    (("wikidata",), "Wikidata-Lexeme", "https://www.wikidata.org/wiki/Wikidata:Lexicographical_data",
     "Übersetzungen und Wortformen", "CC0"),
    (("kotus",), "Kotus: Nykysuomen sanalista", "https://kotus.fi/sanakirjat/kielitoimiston-sanakirja/nykysuomen-sana-aineistot/nykysuomen-sanalista/",
     "Beugungstyp und Stufenwechsel", "CC BY 4.0"),
    (("apertium",), "Apertium fin–deu", "https://github.com/apertium/apertium-fin-deu",
     "handgepflegte Wortpaare Finnisch–Deutsch", "GPL-3.0"),
    (("omorfi",), "Omorfi", "https://github.com/flammie/omorfi",
     "zusätzliche Wortformen für die Suche", "GPL-3.0"),
]


def fmt_int(n: int) -> str:
    """German number format with a narrow no-break space as thousands separator."""
    return f"{n:,}".replace(",", "\u202f")


def style_css(design: str) -> str:
    return (STATIC_DIR / "base.css").read_text(encoding="utf-8") + "\n" + \
        (STATIC_DIR / "designs" / f"{design}.css").read_text(encoding="utf-8")


class Site:
    def __init__(self, con: sqlite3.Connection, cfg: dict[str, Any], sources: list[str],
                 words: list[str], design: str = "a", link_suffix: str = ""):
        self.con, self.cfg, self.design = con, cfg, design
        self.edition = resolve_edition(cfg, sources)
        self.enabled = set(self.edition.sources)
        self.words = words
        self.wordset = set(words)
        self.env = make_env(design)
        self.env.globals.update(pivot_label=cfg["translations"]["pivot_label"],
                                source_names=SOURCE_NAMES, link_suffix=link_suffix)
        level = cfg["forms"]["level"]
        from .forms import ambiguous, build_index_sql

        self.form_stats = build_index_sql(con, level, None if len(words) > 100000 else words,
                                          {"compound_enwikt", "omorfi"} & self.enabled,
                                          "wikidata" in self.enabled)
        self.forms = {"choices": ambiguous(con, headwords=False),
                      "also_form_of": ambiguous(con, headwords=True),
                      "stats": self.form_stats}
        ses_manual = load_ses_links(resolve(cfg["ses_links"]["path"]))
        self.builder = PageBuilder(con, cfg, self.enabled, self.forms["also_form_of"], ses_manual)
        self.builder.link_suffix = link_suffix
        self.stats = dict(self.forms["stats"])
        self.reverse: dict[str, dict] = {}   # German term -> {gender, items:[...]}

    def _render(self, template: str, root: str = "", **kw) -> str:
        return self.env.get_template(template).render(root=root, design=self.design, **kw)

    def entries(self) -> Iterator[tuple[str, str, str, list[str]]]:
        for w in self.words:
            page = self.builder.build(w)
            if page is None:
                continue
            for h in page["homographs"]:
                for t in h["translations"]:
                    r = self.reverse.setdefault(t["term"], {"gender": t["gender"], "items": [], "sources": set()})
                    r["items"].append({"word": w, "pos_de": h["pos_de"], "pivot": t["pivot"],
                                       "confidence": t["confidence"],
                                       "gloss": h["senses"][0]["gloss"] if h["senses"] else ""})
                    r["sources"].update(t["sources"])
            yield page["path"], w, self._render("entry.html", title=w, page=page, sources=page["sources"]), page["sources"]

    def first_translation(self, word: str) -> str | None:
        page = self.builder.build(word)
        for h in (page or {}).get("homographs", []):
            for t in h["translations"]:
                return t["term"]
        return None

    def choices(self) -> Iterator[tuple[str, str, str]]:
        for form, targets in self.forms["choices"].items():
            items = [{"word": w, "href": href(w), "marks": describe_marks(tagsets[0]),
                      "tr": self.first_translation(w)} for w, tagsets in sorted(targets.items())]
            yield page_path(form), form, self._render("choice.html", title=form, form=form, choices=items)

    def redirects(self) -> Iterator[tuple[str, str, str]]:
        from .forms import iter_redirects

        for form, target in iter_redirects(self.con):
            yield page_path(form), form, page_path(target)

    WOTD_AVOID = {"vulgar", "offensive", "derogatory", "pejorative", "slang", "ethnic-slur", "sexual"}

    def _wotd_candidates(self, limit: int = 366) -> list[dict]:
        """Word of the day: frequent words (proxy ranking), a directly attested translation with
        high confidence, and no vulgar / offensive / slang sense anywhere on the page."""
        from .forms import prominence

        score = prominence(self.con)
        ranked = sorted((w for w in self.words if " " not in w), key=lambda w: -score.get(w, 0))
        out = []
        for w in ranked:
            page = self.builder.build(w)
            if not page:
                continue
            bad = False
            for (tj,) in self.con.execute(
                    "SELECT s.tags_json FROM sense s JOIN lemma l ON l.id=s.lemma_id WHERE l.word=?", (w,)):
                if self.WOTD_AVOID & set(json.loads(tj)):
                    bad = True
                    break
            if bad:
                continue
            h = page["homographs"][0]
            t = next((t for t in h["translations"] if not t["pivot"] and t["confidence"] >= 0.9), None)
            if t:
                terms = [x["term"] for x in h["translations"] if not x["pivot"]][:3]
                gloss = h["senses"][0]["gloss"].split(";")[0].strip() if h["senses"] else ""
                out.append({"w": w, "t": ", ".join(terms), "p": h["pos_de"],
                            "g": gloss if len(gloss) <= 90 else gloss[:88].rsplit(" ", 1)[0] + " …"})
            if len(out) >= limit:
                break
        return out

    def index(self) -> str:
        wotd = self._wotd_candidates()
        random.Random(42).shuffle(wotd)
        examples = []
        for w in EXAMPLE_WORDS:
            if w == "Haus":       # German headword page (exists when talo is included)
                if "talo" in self.wordset:
                    examples.append({"w": w, "lang": "de", "t": "talo"})
                continue
            if w == "talossa":    # inflected form -> redirect to talo
                if "talo" in self.wordset:
                    examples.append({"w": w, "lang": "fi", "t": "→ talo"})
                continue
            page = self.builder.build(w) if w in self.wordset else None
            if page:
                trs = [h["translations"][0]["term"] for h in page["homographs"] if h["translations"]]
                examples.append({"w": w, "lang": "fi", "t": " · ".join(trs[:3])})
        sources = [{"name": n, "url": u, "role": r, "license": lic} for ids, n, u, r, lic in HOME_SOURCES
                   if self.enabled & set(ids)]
        stats = {"words": fmt_int(len(self.words)), "forms": fmt_int(int(self.stats.get("redirects", 0)))}
        return self._render("index.html", title="Saksasto", wotd=wotd or [{"w": "talo", "t": "Haus", "p": "", "g": ""}],
                            examples=examples, home_sources=sources, stats=stats)

    def license_pages(self, commit: str = "unbekannt") -> list[tuple[str, str, str]]:
        manifest = load_manifest()
        versions = {s: source_version(manifest, s) for s in self.cfg["sources"]}
        att = attribution_texts(self.cfg, sorted(self.enabled), versions)
        info = self.cfg["licenses"]["info"][att["license"]]
        files = [f for f in manifest["files"].values() if f["source_id"] in self.enabled]
        proj = self.cfg["project"]
        credit = ""
        if proj.get("author"):
            who = html.escape(proj["author"])
            if proj.get("author_url"):
                u = html.escape(proj["author_url"])
                who += f' (<a href="{u}" class="ext">{html.escape(proj["author_url"].split("//", 1)[-1].rstrip("/"))}</a>)'
            credit = (f'<section class="block"><h2 class="block-title">Projekt</h2><p>Idee und Ausführung dieser '
                      f'Aggregation: {who}.</p></section>')
        body = ['<article class="entry" lang="de"><h1 class="headword">Über / Lizenz</h1>', credit,
                f'<section class="block"><h2 class="block-title">Lizenz dieser Datei</h2><p>{html.escape(att["outbound"])}</p>',
                f'<p><a href="{info["url"]}" class="ext">{html.escape(info["title"])}</a>'
                + (' · <a href="gpl-3.0">Volltext</a>' if att["license"] == "GPL-3.0" else ' · <a href="cc-by-sa-4.0">Volltext</a>') + '</p></section>',
                f'<section class="block"><h2 class="block-title">Quellen und Namensnennung</h2><p>{html.escape(att["common"])}</p><ul>']
        body += [f"<li>{html.escape(s)}</li>" for s in att["sources"]]
        body += ['</ul></section><section class="block"><h2 class="block-title">Quelldateien (Manifest)</h2>',
                 '<div class="table-scroll"><table class="infl"><thead><tr><th>Quelle</th><th>Datei</th><th>Stand</th><th>SHA-256</th></tr></thead><tbody>']
        for f in files:
            body.append(f'<tr><td>{f["source_id"]}</td><td>{html.escape(f["path"].split("/")[-1])}</td>'
                        f'<td>{html.escape(str(f.get("version") or ""))}</td><td><code>{f["sha256"][:16]}…</code></td></tr>')
        body.append(f'</tbody></table></div><p class="src">Build: Saksasto, Commit {html.escape(commit)}.</p></section></article>')
        page = self.env.from_string('{% extends "base.html" %}{% block main %}' + "".join(body).replace("{", "&#123;").replace("}", "&#125;") + "{% endblock %}")
        out = [("info/lizenz", "Über / Lizenz", page.render(root="../", design=self.design, title="Über / Lizenz"))]
        text_spec = self.cfg.get("license_texts", {}).get(att["license"])
        if text_spec and resolve(text_spec["path"]).exists():
            text = resolve(text_spec["path"]).read_text(encoding="utf-8")
            slug = "gpl-3.0" if att["license"] == "GPL-3.0" else "cc-by-sa-4.0"
            g = self.env.from_string('{% extends "base.html" %}{% block main %}<article class="entry" lang="en"><h1 class="headword">{{ h }}</h1><pre style="white-space:pre-wrap;font-size:.8125rem">{{ t }}</pre></article>{% endblock %}')
            out.append((f"info/{slug}", info["title"], g.render(root="../", design=self.design, title=info["title"], h=info["title"], t=text)))
        return out


    def german_pages(self) -> Iterator[tuple[str, str, str]]:
        """German headword pages (call after entries()). Title gets ' (deutsch)' if a Finnish
        headword has the same spelling, so both appear in the title search."""
        for term, r in sorted(self.reverse.items()):
            items = sorted(r["items"], key=lambda i: (i["pivot"], -i["confidence"], i["word"]))
            title = f"{term} (deutsch)" if term in self.wordset else term
            html_ = self._render("de_entry.html", root="../", title=title, term=term, gender=r["gender"],
                                 items=items, sources=sorted(r["sources"]))
            yield de_path(term), title, html_
