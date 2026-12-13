"""Phase 7: stratified review sample -> reports/review_input_<date>.jsonl (checked by Claude)."""

from __future__ import annotations

import json
import random
import sqlite3
from datetime import date
from pathlib import Path
from typing import Any

from .forms import prominence
from .paths import REPORTS_DIR
from .render import PageBuilder, describe_marks


def _entry(pb: PageBuilder, word: str, stratum: str, focus: dict | None = None) -> dict | None:
    page = pb.build(word)
    if not page:
        return None
    hs = []
    for h in page["homographs"]:
        hs.append({
            "pos": h["pos"],
            "translations": [f"{t['term']}{' ('+t['gender']+')' if t['gender'] else ''}"
                             f" [{t['origin'].replace('_direct','').replace('enwikt_pivot','EN-pivot')} {t['confidence']:.2f}]"
                             for t in h["translations"][:8]],
            "senses": [("[" + ",".join(l["text"] for l in s["labels"]) + "] " if s["labels"] else "") + s["gloss"][:140]
                       for s in h["senses"][:5]],
            "kotus": f"{h['kotus_type']}{h['gradation'] or ''} ({h['kotus_source']}{', '+h['model'] if h['model'] else ''})" if h["kotus_type"] else None,
            "key_forms": [f"{k['label']}={'/'.join(k['forms'])}" for k in h["key_forms"][:4]],
        })
    out = {"stratum": stratum, "word": word, "homographs": hs}
    if page["also_form_of"]:
        out["also_form_of"] = [f"{a['word']} ({' '.join(m['text'] for m in a['marks'])})" for a in page["also_form_of"]]
    if focus:
        out["focus"] = focus
    return out


def build_sample(con: sqlite3.Connection, cfg: dict[str, Any], enabled: set[str], n: int = 300,
                 seed: int = 7) -> Path:
    rng = random.Random(seed)
    pb = PageBuilder(con, cfg, enabled)
    thr = cfg["translations"]["display_threshold"]
    words = [w for (w,) in con.execute("SELECT DISTINCT word FROM lemma")]
    score = prominence(con)
    frequent = [w for w, _ in score.most_common(3000) if w in set(words)]
    strata: list[tuple[str, list]] = []
    k = n / 300
    strata.append(("frequent", rng.sample(frequent, int(100 * k))))
    pivot = con.execute(
        "SELECT l.word, t.de_term, t.confidence FROM translation_de t JOIN lemma l ON l.id=t.lemma_id"
        " WHERE t.origin='enwikt_pivot' AND t.confidence BETWEEN ? AND ?", (thr, thr + 0.1)).fetchall()
    strata.append(("pivot_near_threshold", [(w, {"pair": f"{w} -> {d}", "confidence": c}) for w, d, c in rng.sample(pivot, int(75 * k))]))
    amb = con.execute(
        "SELECT f.form, count(DISTINCT l.word) n FROM form f JOIN lemma l ON l.id=f.lemma_id"
        " WHERE instr(f.form,' ')=0 AND f.tags_json NOT LIKE '%possessive%' GROUP BY f.form HAVING n > 1"
        " ORDER BY random() LIMIT 2000").fetchall()
    amb_items = []
    for form, _n in rng.sample(amb, int(50 * k)):
        targets = con.execute(
            "SELECT DISTINCT l.word, f.tags_json FROM form f JOIN lemma l ON l.id=f.lemma_id WHERE f.form=?"
            " AND f.tags_json NOT LIKE '%possessive%'", (form,)).fetchall()
        amb_items.append({"stratum": "ambiguous_form", "form": form,
                          "targets": [f"{w} ({' '.join(m['text'] for m in describe_marks(json.loads(tj)))})" for w, tj in targets[:6]]})
    strata.append(("random", rng.sample(words, int(75 * k))))
    only_new = con.execute(
        "SELECT l.word, t.de_term, t.evidence_json FROM translation_de t JOIN lemma l ON l.id=t.lemma_id"
        " WHERE t.confidence >= ? AND t.source_id IN ('fiwikt','fiwikt_dump','fiwikt,fiwikt_dump','wikidata')",
        (thr,)).fetchall()
    strata.append(("only_fiwikt_wikidata", [(w, {"pair": f"{w} -> {d}"}) for w, d, _ in rng.sample(only_new, int(50 * k))]))
    out = REPORTS_DIR / f"review_input_{date.today().isoformat()}.jsonl"
    i = 0
    with out.open("w", encoding="utf-8") as fh:
        for name, items in strata:
            for it in items:
                w, focus = (it if isinstance(it, tuple) else (it, None))
                e = _entry(pb, w, name, focus)
                if e:
                    i += 1
                    e["id"] = i
                    fh.write(json.dumps(e, ensure_ascii=False) + "\n")
        for a in amb_items:
            i += 1
            a["id"] = i
            fh.write(json.dumps(a, ensure_ascii=False) + "\n")
    return out
