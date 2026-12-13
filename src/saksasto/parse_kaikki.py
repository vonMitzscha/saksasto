"""enwikt (kaikki.org Wiktextract JSONL, Finnish entries) -> lemma, sense, form. Streams line by line."""

from __future__ import annotations

import gzip
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Iterator

import orjson

from .tags_de import GRAMMAR, IGNORED, REGISTER, USAGE

WIKT_URL = "https://en.wiktionary.org/wiki/"
CLASS_RE = re.compile(r"^(\d+)/(\w+)")
GRAD_RE = re.compile(r"^([a-zšž]+-[a-zšž]*) gradation$")
SKIP_FORM_TAGS = {"table-tags", "inflection-template", "class"}


def iter_jsonl(path: Path) -> Iterator[dict]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as fh:
        for line in fh:
            if line.strip():
                yield orjson.loads(line)


def _kotus_from_forms(forms: list[dict]) -> tuple[int | None, str | None, str | None]:
    ktype, grad, model = None, None, None
    for f in forms:
        if "class" in (f.get("tags") or []):
            m = CLASS_RE.match(f["form"])
            if m and ktype is None:
                ktype, model = int(m.group(1)), m.group(2)
            g = GRAD_RE.match(f["form"])
            if g and grad is None:
                grad = g.group(1)
    return ktype, grad, model


def parse_entries(con: sqlite3.Connection, entries: Iterator[dict], source_version: str,
                  manifest_key: str, limit_words: set[str] | None = None) -> tuple[dict, Counter]:
    for t in ("form", "sense", "lemma"):
        con.execute(f"DELETE FROM {t} WHERE source_id='enwikt'")
    stats: Counter = Counter()
    unmapped: Counter = Counter()
    sid, sv = "enwikt", source_version
    for lineno, e in enumerate(entries, start=1):
        if e.get("lang_code") != "fi":
            stats["skipped_other_lang"] += 1
            continue
        word, pos = e.get("word"), e.get("pos")
        if not word or not pos:
            stats["skipped_no_word_or_pos"] += 1
            continue
        if limit_words is not None and word not in limit_words:
            continue
        senses = e.get("senses") or []
        # Pure form-of entries (e.g. 'talossa') become redirects via the form index, not lemmas.
        if senses and all(("form_of" in s) or ("form-of" in (s.get("tags") or [])) for s in senses):
            stats["skipped_form_of_entries"] += 1
            continue
        forms = e.get("forms") or []
        ktype, grad, model = _kotus_from_forms(forms)
        url = WIKT_URL + word.replace(" ", "_") + "#Finnish"
        ref = f"{manifest_key}:{lineno}"
        cur = con.execute(
            "INSERT INTO lemma(word, pos, kotus_type, gradation, kotus_model, etymology, source_url,"
            " source_id, source_version, source_ref) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (word, pos, ktype, grad, model, e.get("etymology_text"), url, sid, sv, ref),
        )
        lemma_id = cur.lastrowid
        stats["lemmas"] += 1
        for order, s in enumerate(senses):
            glosses = s.get("glosses") or s.get("raw_glosses")
            if not glosses:
                stats["senses_without_gloss"] += 1
                continue
            tags = s.get("tags") or []
            stats["senses_with_extraction_error"] += "error-lua-exec" in tags
            for t in tags:
                if t not in REGISTER and t not in USAGE and t not in GRAMMAR and t not in IGNORED:
                    unmapped[t] += 1
            examples = [
                {"text": x.get("text"), "translation": x.get("english") or x.get("translation")}
                for x in (s.get("examples") or []) if x.get("text")
            ]
            con.execute(
                'INSERT INTO sense(lemma_id, gloss_en, tags_json, raw_tags_json, examples_json, "order",'
                " source_id, source_version, source_ref) VALUES (?,?,?,?,?,?,?,?,?)",
                (lemma_id, "; ".join(glosses), json.dumps(tags), json.dumps(s.get("raw_tags") or [],
                 ensure_ascii=False), json.dumps(examples, ensure_ascii=False), order, sid, sv, ref),
            )
            stats["senses"] += 1
            stats["senses_with_register"] += any(t in REGISTER for t in tags)
        seen: set[tuple[str, str]] = set()
        for f in forms:
            ftags = f.get("tags") or []
            if SKIP_FORM_TAGS & set(ftags) or not f.get("form") or f["form"] == "-":
                continue
            key = (f["form"], ",".join(sorted(ftags)))
            if key in seen:
                continue
            seen.add(key)
            con.execute(
                "INSERT INTO form(form, lemma_id, tags_json, source_id, source_version, source_ref)"
                " VALUES (?,?,?,?,?,?)", (f["form"], lemma_id, json.dumps(ftags), sid, sv, ref))
            stats["forms"] += 1
        stats["with_kotus_class"] += ktype is not None
        if stats["lemmas"] % 20000 == 0:
            con.commit()
    con.commit()
    return dict(stats), unmapped


def write_unmapped_report(unmapped: Counter, path: Path) -> None:
    lines = ["# Nicht abgebildete Tags (enwikt, Bedeutungsebene)", "",
             "Erzeugt von `saksasto parse`. Häufige Register-Tags in `tags_de.py` ergänzen.", "",
             "| Tag | Anzahl |", "|---|---:|"]
    lines += [f"| `{t}` | {n} |" for t, n in unmapped.most_common(200)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
