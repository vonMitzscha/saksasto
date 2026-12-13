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
from typing import Any, Iterable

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
                     words: set[str] | None = None, include_wikidata: bool = True) -> dict:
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
