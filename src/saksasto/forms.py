"""Form index (search/redirects) and ambiguity detection.

One ZIM page per headword (all parts of speech of a word on one page, like DWDS homographs).
Every inflected form points to the page(s) of its lemma(s):
- exactly one target page  -> redirect
- several target pages      -> choice page at the form's path (unless the form is itself a
                               headword: then the page shows an "also a form of" box)
"""

from __future__ import annotations

import json
import random
import sqlite3
from collections import Counter, defaultdict
from typing import Any, Iterable, Iterator

# Tags that make a form "all"-level only (possessive suffixes, clitics) or unusable.
ALL_ONLY = {"possessive", "singular-possessive", "plural-possessive", "enclitic", "clitic", "with-clitic"}
BAD = {"error-unrecognized-form", "romanization", "table-tags", "inflection-template", "class",
       "dummy-ignore-skipped", "obsolete"}


def form_level(tags: list[str]) -> str | None:
    """'core' | 'all' | None (never index)."""
    t = set(tags)
    if t & BAD:
        return None
    if t & ALL_ONLY:
        return "all"
    return "core"


def usable_form(form: str) -> bool:
    return bool(form) and " " not in form and form != "-" and len(form) <= 60


def build_form_index(con: sqlite3.Connection, level: str = "core",
                     words: set[str] | None = None, include_wikidata: bool = True,
                     extra_sources: set[str] | None = None) -> dict:
    """Return {form: {page_word: [tags-sets...]}} for lemmas (optionally restricted to words)."""
    allowed = {"core"} if level == "core" else {"core", "all"}
    idx: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    q = ("SELECT f.form, l.word, f.tags_json FROM form f JOIN lemma l ON l.id = f.lemma_id")
    for form, word, tj in con.execute(q):
        if words is not None and word not in words:
            continue
        tags = json.loads(tj)
        if form_level(tags) not in allowed or not usable_form(form):
            continue
        idx[form][word].append(tags)
    if extra_sources:
        has = con.execute("SELECT name FROM sqlite_master WHERE name='form_extra'").fetchone()
        q = ("SELECT f.form, l.word, f.tags_json, f.source_id FROM form_extra f JOIN lemma l ON l.id = f.lemma_id"
             if has else None)
        for form, word, tj, sid in (con.execute(q) if q else []):
            if sid not in extra_sources or (words is not None and word not in words):
                continue
            tags = json.loads(tj)
            if form_level(tags) not in allowed or not usable_form(form):
                continue
            idx[form][word].append(tags)
    if include_wikidata:
        for form, lemma, fj in con.execute(
                "SELECT f.form, x.lemma, f.features_json FROM wikidata_form f"
                " JOIN wikidata_lexeme x ON x.lexeme_id = f.lexeme_id"):
            if (words is not None and lemma not in words) or not usable_form(form):
                continue
            if form not in idx or lemma not in idx[form]:
                idx[form][lemma].append(["wikidata"] + json.loads(fj).get("tags", []))
    return idx


def classify(idx: dict, page_words: set[str]) -> dict[str, Any]:
    """Split the index into redirects, choice pages and 'also-form-of' notes."""
    redirects: dict[str, str] = {}
    choices: dict[str, dict[str, list]] = {}
    also_form_of: dict[str, dict[str, list]] = defaultdict(dict)
    stats: Counter = Counter()
    for form, targets in idx.items():
        targets = {w: t for w, t in targets.items() if w in page_words}
        if not targets:
            continue
        if form in page_words:
            others = {w: t for w, t in targets.items() if w != form}
            if others:
                also_form_of[form] = others
                stats["headwords_also_forms"] += 1
            continue
        if len(targets) == 1:
            redirects[form] = next(iter(targets))
            stats["redirects"] += 1
        else:
            choices[form] = targets
            stats["choice_pages"] += 1
    return {"redirects": redirects, "choices": choices, "also_form_of": dict(also_form_of),
            "stats": dict(stats)}


def prominence(con: sqlite3.Connection) -> Counter:
    """Frequency proxy (no open frequency list is used): number of English translation tables
    that list the Finnish word, plus direct-source evidence. Documented in DECISIONS.md."""
    score: Counter = Counter()
    for (fi_json,) in con.execute("SELECT fi_json FROM pivot_table"):
        for f in json.loads(fi_json):
            score[f["word"]] += 1
    for (fi,) in con.execute("SELECT fi FROM dewikt_pair"):
        score[fi] += 1
    for (w,) in con.execute("SELECT word FROM fiwikt_translation WHERE path='dbnary'"):
        score[w] += 1
    return score


def select_sample(con: sqlite3.Connection, n: int, must: Iterable[str], seed: int = 3000) -> list[str]:
    """Sample of headwords: must-have words, frequent (by proxy), ambiguous forms' targets, random."""
    words = [w for (w,) in con.execute("SELECT DISTINCT word FROM lemma")]
    wordset = set(words)
    chosen: list[str] = [w for w in dict.fromkeys(must) if w in wordset]
    score = prominence(con)
    frequent = [w for w, _ in score.most_common() if w in wordset]
    n_freq = int(n * 0.5)
    for w in frequent:
        if len(chosen) >= len(set(chosen)) and len(chosen) >= len(must) + n_freq:
            break
        if w not in chosen:
            chosen.append(w)
    # targets of ambiguous forms among the frequent words (so choice pages appear in the sample)
    idx = build_form_index(con, "core", set(chosen[: len(must) + n_freq]), include_wikidata=False)
    amb = [w for form, t in idx.items() if len(t) > 1 for w in t]
    for w in amb:
        if len(chosen) >= int(n * 0.65):
            break
        if w not in chosen:
            chosen.append(w)
    rng = random.Random(seed)
    rest = [w for w in words if w not in set(chosen)]
    rng.shuffle(rest)
    chosen.extend(rest[: max(0, n - len(chosen))])
    return chosen[:n]


# --------------------------------------------------------------------------- SQL-based index
def _level_filter(level: str) -> str:
    base = "instr(form,' ')=0 AND form <> '-' AND length(form) <= 60 AND tags_json NOT LIKE '%error-unrecognized%'" \
           " AND tags_json NOT LIKE '%romanization%' AND tags_json NOT LIKE '%\"class\"%'" \
           " AND tags_json NOT LIKE '%table-tags%' AND tags_json NOT LIKE '%inflection-template%'"
    if level == "core":
        base += " AND tags_json NOT LIKE '%possessive%' AND tags_json NOT LIKE '%clitic%'"
    return base


def build_index_sql(con: sqlite3.Connection, level: str, words: list[str] | None,
                    extra_sources: set[str], include_wikidata: bool) -> dict:
    """Build temp tables fx(form, word, tags_json, source_id) and fidx(form, n, word) in SQLite.
    Returns counts; redirects are then streamed with iter_redirects()."""
    con.execute("DROP TABLE IF EXISTS temp.pw")
    con.execute("CREATE TEMP TABLE pw(word TEXT PRIMARY KEY)")
    if words is None:
        con.execute("INSERT OR IGNORE INTO pw SELECT DISTINCT word FROM lemma")
    else:
        con.executemany("INSERT OR IGNORE INTO pw VALUES (?)", ((w,) for w in words))
    con.execute("DROP TABLE IF EXISTS temp.fx")
    con.execute("CREATE TEMP TABLE fx(form TEXT, word TEXT, tags_json TEXT, source_id TEXT)")
    flt = _level_filter(level)
    con.execute(f"INSERT INTO fx SELECT f.form, l.word, f.tags_json, f.source_id FROM form f"
                f" JOIN lemma l ON l.id=f.lemma_id JOIN pw ON pw.word=l.word WHERE {flt.replace('form', 'f.form').replace('tags_json', 'f.tags_json')}")
    stats: Counter = Counter()
    stats["forms_enwikt_rows"] = con.execute("SELECT count(*) FROM fx").fetchone()[0]
    has_extra = con.execute("SELECT 1 FROM sqlite_master WHERE name='form_extra'").fetchone()
    if extra_sources and has_extra:
        marks = ",".join("?" * len(extra_sources))
        con.execute(f"INSERT INTO fx SELECT f.form, l.word, f.tags_json, f.source_id FROM form_extra f"
                    f" JOIN lemma l ON l.id=f.lemma_id JOIN pw ON pw.word=l.word"
                    f" WHERE f.source_id IN ({marks}) AND {flt.replace('form', 'f.form').replace('tags_json', 'f.tags_json')}",
                    tuple(sorted(extra_sources)))
    if include_wikidata:
        con.execute("INSERT INTO fx SELECT f.form, x.lemma, f.features_json, 'wikidata' FROM wikidata_form f"
                    " JOIN wikidata_lexeme x ON x.lexeme_id=f.lexeme_id JOIN pw ON pw.word=x.lemma"
                    " WHERE instr(f.form,' ')=0")
    con.execute("CREATE INDEX temp.ix_fx_form ON fx(form)")
    con.execute("DROP TABLE IF EXISTS temp.fidx")
    con.execute("CREATE TEMP TABLE fidx AS SELECT form, count(DISTINCT word) AS n, min(word) AS word,"
                " (form IN (SELECT word FROM pw)) AS is_page FROM fx GROUP BY form")
    for n_, is_page, cnt in con.execute(
            "SELECT min(n,2), is_page, count(*) FROM fidx GROUP BY min(n,2), is_page"):
        key = ("headword" if is_page else "form") + ("_ambiguous" if n_ > 1 else "_unique")
        stats[key] += cnt
    stats["redirects"] = stats["form_unique"]
    stats["choice_pages"] = stats["form_ambiguous"]
    # contribution of each form source: forms searchable only because of that source
    for sid, cnt in con.execute(
            "SELECT s, count(*) FROM (SELECT form, min(source_id) s, count(DISTINCT source_id) k FROM fx"
            " WHERE form NOT IN (SELECT word FROM pw) GROUP BY form) WHERE k=1 GROUP BY s"):
        stats[f"only_from_{sid}"] = cnt
    return dict(stats)


def iter_redirects(con: sqlite3.Connection) -> Iterator[tuple[str, str]]:
    yield from con.execute("SELECT form, word FROM fidx WHERE n=1 AND is_page=0")


def ambiguous(con: sqlite3.Connection, headwords: bool) -> dict[str, dict[str, list]]:
    out: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    q = ("SELECT fx.form, fx.word, fx.tags_json FROM fx JOIN fidx USING(form) WHERE "
         + ("fidx.is_page=1 AND fx.word <> fx.form" if headwords else "fidx.is_page=0 AND fidx.n>1"))
    for form, word, tj in con.execute(q):
        tags = json.loads(tj)
        if isinstance(tags, dict):
            tags = tags.get("tags", [])
        out[form][word].append(tags)
    return out
