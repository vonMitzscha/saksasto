"""Additional inflected forms for lemmas without a Wiktionary table.

1. compound_enwikt: compounds -> prefix + forms of the last component (component from the
   Wiktionary etymology templates, else longest known lemma at the word end with a joint check).
2. omorfi: generated core forms for the remaining lemmas with a known part of speech
   (GPL-3.0-only -> GPL edition only).
Every row goes to form_extra with source_id / source_version / source_ref.
"""

from __future__ import annotations

import json
import random
import sqlite3
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Iterable, Iterator

from .paths import REPORTS_DIR, WORK_DIR

OMORFI_DIR = WORK_DIR / "omorfi"
INFLECTING = {"noun", "adj", "verb", "name", "num"}
# Compound numerals inflect in every part (kahdeksankymmenenkolmen), so the
# "prefix + forms of the last component" rule must not be applied to them.
COMPOUNDABLE = {"noun", "adj", "name"}
UPOS = {"noun": "NOUN", "adj": "ADJ", "verb": "VERB", "name": "PROPN", "num": "NUM"}

CASES = [("NOM", "nominative"), ("GEN", "genitive"), ("PAR", "partitive"), ("INE", "inessive"),
         ("ELA", "elative"), ("ILL", "illative"), ("ADE", "adessive"), ("ABL", "ablative"),
         ("ALL", "allative"), ("ESS", "essive"), ("TRA", "translative"), ("INS", "instructive"),
         ("ABE", "abessive"), ("COM", "comitative")]
PERS = [("SG1", ["first-person", "singular"]), ("SG2", ["second-person", "singular"]),
        ("SG3", ["third-person", "singular"]), ("PL1", ["first-person", "plural"]),
        ("PL2", ["second-person", "plural"]), ("PL3", ["third-person", "plural"])]


def nominal_spec(upos: str) -> list[tuple[str, list[str]]]:
    cmp_ = "[CMP=POS]" if upos == "ADJ" else ""
    out = []
    for num, ntag in (("SG", "singular"), ("PL", "plural")):
        for code, case in CASES:
            if code == "COM" and num == "SG":
                continue
            out.append((f"{cmp_}[NUM={num}][CASE={code}]", [case, ntag]))
    return out


def verb_spec() -> list[tuple[str, list[str]]]:
    out = [("[VOICE=ACT][INF=A][NUM=SG][CASE=LAT]", ["infinitive", "infinitive-i"])]
    for mood, mtag, tenses in (("INDV", "indicative", (("PRESENT", "present"), ("PAST", "past"))),
                               ("COND", "conditional", ((None, "present"),)),
                               ("POTN", "potential", ((None, "present"),))):
        for tense, ttag in tenses:
            t = f"[TENSE={tense}]" if tense else ""
            for p, ptags in PERS:
                out.append((f"[VOICE=ACT][MOOD={mood}]{t}[PERS={p}]", [mtag, ttag] + ptags))
            out.append((f"[VOICE=PSS][MOOD={mood}]{t}[PERS=PE4]", [mtag, ttag, "passive"]))
    for p, ptags in PERS:
        if p == "SG1":
            continue
        out.append((f"[VOICE=ACT][MOOD=IMPV][PERS={p}]", ["imperative", "present"] + ptags))
    out += [
        ("[VOICE=ACT][INF=E][NUM=SG][CASE=INE]", ["infinitive-ii", "inessive", "active"]),
        ("[VOICE=ACT][INF=E][NUM=SG][CASE=INS]", ["infinitive-ii", "instructive", "active"]),
        ("[VOICE=ACT][INF=MA][NUM=SG][CASE=INE]", ["infinitive-iii", "inessive", "active"]),
        ("[VOICE=ACT][INF=MA][NUM=SG][CASE=ELA]", ["infinitive-iii", "elative", "active"]),
        ("[VOICE=ACT][INF=MA][NUM=SG][CASE=ILL]", ["infinitive-iii", "illative", "active"]),
        ("[VOICE=ACT][INF=MA][NUM=SG][CASE=ADE]", ["infinitive-iii", "adessive", "active"]),
        ("[VOICE=ACT][INF=MA][NUM=SG][CASE=ABE]", ["infinitive-iii", "abessive", "active"]),
        ("[VOICE=ACT][PCP=VA][CMP=POS][NUM=SG][CASE=NOM]", ["participle", "present", "active"]),
        ("[VOICE=PSS][PCP=VA][CMP=POS][NUM=SG][CASE=NOM]", ["participle", "present", "passive"]),
        ("[VOICE=ACT][PCP=NUT][CMP=POS][NUM=SG][CASE=NOM]", ["participle", "past", "active"]),
        ("[VOICE=PSS][PCP=NUT][CMP=POS][NUM=SG][CASE=NOM]", ["participle", "past", "passive"]),
    ]
    return out


# Core features used for the crosscheck comparison (canonical tag sets).
def canonical(tags: Iterable[str]) -> frozenset[str] | None:
    """Normalise Wiktextract tags to the generator's feature sets (incl. the shifted non-finite
    headers: second-person + case = 2nd infinitive, third-person + case = 3rd infinitive,
    'infinitive-i-long past' = past participles)."""
    t = set(tags) - {"error-unrecognized-form"}
    if t & {"possessive", "singular-possessive", "plural-possessive", "negative", "connegative",
            "perfect", "pluperfect", "agent", "accusative"}:
        return None
    case = [c for _, c in CASES if c in t]
    if case and not t & {"indicative", "conditional", "imperative", "potential"}:
        if "second-person" in t:
            return frozenset({"infinitive-ii", case[0], "active"})
        if "third-person" in t:
            return frozenset({"infinitive-iii", case[0], "active"})
    return frozenset(t)


class Generator:
    def __init__(self, model_dir: Path = OMORFI_DIR):
        import hfst

        self.gen = hfst.HfstInputStream(str(model_dir / "omorfi.generate.hfst")).read()
        self.gen.lookup_optimize()

    def forms(self, word: str, pos: str) -> list[tuple[str, list[str]]]:
        upos = UPOS[pos]
        spec = verb_spec() if pos == "verb" else nominal_spec(upos)
        out = []
        for suffix, tags in spec:
            for form, _w in self.gen.lookup(f"[WORD_ID={word}][UPOS={upos}]{suffix}"):
                if "[" not in form:
                    out.append((form, tags))
        return out


# --------------------------------------------------------------------------- compounds
def compound_components(fi_jsonl: Path, words: set[str]) -> dict[str, list[str]]:
    """Components from Wiktionary etymology templates (compound / af / affix / com)."""
    from .parse_kaikki import iter_jsonl

    out: dict[str, list[str]] = {}
    for e in iter_jsonl(fi_jsonl):
        w = e.get("word")
        if w not in words or e.get("lang_code") != "fi":
            continue
        for t in e.get("etymology_templates") or []:
            if t.get("name") in ("compound", "af", "affix", "com", "com+"):
                args = t.get("args") or {}
                parts = [args[k] for k in sorted((k for k in args if k.isdigit() and k != "1"), key=int)]
                parts = [p for p in parts if p and not p.startswith("-")]
                if len(parts) >= 2:
                    out[w] = parts
                    break
    return out


def split_compound(word: str, known: set[str], known_forms: set[str],
                   components: list[str] | None) -> tuple[str, str] | None:
    """-> (prefix, head lemma) or None if the split is uncertain."""
    if components:
        head = components[-1]
        if word.endswith(head) and head in known:
            return word[: len(word) - len(head)], head
    if "-" in word:
        pre, _, head = word.rpartition("-")
        if head in known and pre:
            return pre + "-", head
    for i in range(2, len(word) - 2):
        head = word[i:]
        if head in known:
            prefix = word[:i]
            # joint check: the first part must itself be a known word or inflected form
            if prefix in known or prefix in known_forms:
                return prefix, head
            return None   # longest known head found, but the joint is not plausible
    return None


def run(con: sqlite3.Connection, fi_jsonl: Path, versions: dict[str, str],
        use_omorfi: bool = True, allowed_features: set[str] | None = None) -> dict:
    """allowed_features: generator features (space-joined sorted tags) permitted; None = all.
    Below 95 % overall precision only features that reach 95 % in the crosscheck are used."""
    con.execute("""CREATE TABLE IF NOT EXISTS form_extra (
        form TEXT NOT NULL, lemma_id INTEGER NOT NULL, tags_json TEXT,
        source_id TEXT NOT NULL, source_version TEXT NOT NULL, source_ref TEXT NOT NULL)""")
    con.execute("CREATE INDEX IF NOT EXISTS ix_form_extra_lemma ON form_extra(lemma_id)")
    con.execute("DELETE FROM form_extra")
    stats: Counter = Counter()
    counts = dict(con.execute("SELECT lemma_id, count(*) FROM form GROUP BY lemma_id"))
    targets = [(lid, w, pos) for lid, w, pos in con.execute("SELECT id, word, pos FROM lemma")
               if pos in INFLECTING and counts.get(lid, 0) < 3]
    stats["targets"] = len(targets)
    with_table = {}
    for lid, w, pos in con.execute("SELECT id, word, pos FROM lemma"):
        if counts.get(lid, 0) >= 3:
            with_table.setdefault((w, pos), lid)
    known_by_pos: dict[str, set[str]] = defaultdict(set)
    for w_, p_ in with_table:
        known_by_pos[p_].add(w_)
    known_forms = {f for (f,) in con.execute(
        "SELECT DISTINCT form FROM form WHERE tags_json LIKE '%genitive%' AND tags_json LIKE '%singular%'"
        " AND tags_json NOT LIKE '%possessive%'")}
    comps = compound_components(fi_jsonl, {w for _, w, _ in targets})
    stats["targets_with_wiktionary_components"] = len(comps)
    remaining = []
    for lid, w, pos in targets:
        split = split_compound(w, known_by_pos[pos], known_forms, comps.get(w)) if pos in COMPOUNDABLE else None
        if not split:
            stats["compound_uncertain_or_none"] += 1
            remaining.append((lid, w, pos))
            continue
        prefix, head = split
        head_id = with_table[(head, pos)]
        n = 0
        for form, tj in con.execute("SELECT form, tags_json FROM form WHERE lemma_id=?", (head_id,)):
            if " " in form or "class" in tj or "table-tags" in tj or "inflection-template" in tj:
                continue
            con.execute("INSERT INTO form_extra VALUES (?,?,?,?,?,?)",
                        (prefix + form, lid, tj, "compound_enwikt", versions.get("enwikt", ""),
                         f"{w} = {prefix} + {head} (enwikt lemma {head_id})"))
            n += 1
        stats["compound_lemmas"] += 1
        stats["compound_forms"] += n
        stats["compound_split_from_wiktionary" if w in comps else "compound_split_by_suffix"] += 1
    if use_omorfi:
        g = Generator()
        for lid, w, pos in remaining:
            forms = g.forms(w, pos)
            if allowed_features is not None:
                forms = [(f, t) for f, t in forms if " ".join(sorted(t)) in allowed_features]
            if not forms:
                stats["omorfi_unknown_word"] += 1
                continue
            for form, tags in forms:
                con.execute("INSERT INTO form_extra VALUES (?,?,?,?,?,?)",
                            (form, lid, json.dumps(tags), "omorfi", versions.get("omorfi", ""),
                             f"omorfi.generate.hfst [WORD_ID={w}]"))
            stats["omorfi_lemmas"] += 1
            stats["omorfi_forms"] += len(forms)
    con.commit()
    return dict(stats)


# --------------------------------------------------------------------------- crosscheck
def crosscheck(con: sqlite3.Connection, n: int = 2000, seed: int = 2000) -> dict:
    g = Generator()
    rows = [(lid, w, pos) for lid, w, pos in con.execute(
        "SELECT l.id, l.word, l.pos FROM lemma l WHERE l.pos IN ('noun','adj','verb')"
        " AND (SELECT count(*) FROM form f WHERE f.lemma_id=l.id) >= 20")]
    sample = random.Random(seed).sample(rows, min(n, len(rows)))
    per_feat: dict[str, Counter] = defaultdict(Counter)
    tot: Counter = Counter()
    for lid, w, pos in sample:
        wikt: dict[frozenset, set[str]] = defaultdict(set)
        for form, tj in con.execute("SELECT form, tags_json FROM form WHERE lemma_id=?", (lid,)):
            c = canonical(json.loads(tj))
            if c is not None and " " not in form:
                wikt[c].add(form)
        gen: dict[frozenset, set[str]] = defaultdict(set)
        for form, tags in g.forms(w, pos):
            gen[frozenset(tags)].add(form)
        if not gen:
            tot["unknown_to_omorfi"] += 1
            continue
        tot["lemmas"] += 1
        for feat, gforms in gen.items():
            if feat not in wikt:
                continue
            key = " ".join(sorted(feat))
            per_feat[key]["compared"] += 1
            wf = wikt[feat]
            if gforms == wf:
                per_feat[key]["exact"] += 1
            if gforms <= wf:
                per_feat[key]["all_generated_correct"] += 1
            if gforms & wf:
                per_feat[key]["overlap"] += 1
    agg = Counter()
    for c in per_feat.values():
        agg.update(c)
    rate = agg["all_generated_correct"] / agg["compared"] if agg["compared"] else 0.0
    allowed = {k for k, c in per_feat.items()
               if c["compared"] >= 50 and c["all_generated_correct"] / c["compared"] >= 0.95}
    return {"per_feature": per_feat, "total": agg, "lemmas": tot, "precision": rate,
            "allowed_features": sorted(allowed)}


def write_crosscheck_report(res: dict, path: Path | None = None) -> Path:
    path = path or REPORTS_DIR / f"forms_crosscheck_{date.today().isoformat()}.md"
    t = res["total"]
    pct = lambda a, b: f"{a / b:.1%}" if b else "–"  # noqa: E731
    L = [f"# Gegenprobe Formgenerator (Omorfi) vs. Wiktionary-Tabellen ({date.today().isoformat()})", "",
         "Erzeugt von `saksasto forms --crosscheck`. Stichprobe: 2 000 zufällige Lemmata (Substantiv,",
         "Adjektiv, Verb) mit Wiktionary-Tabelle, Seed 2000. Verglichen werden nur Merkmale, die beide",
         "Seiten haben; Wiktionary gilt als richtig.", "",
         f"- Lemmata verglichen: {res['lemmas']['lemmas']}; Omorfi unbekannt: {res['lemmas']['unknown_to_omorfi']}",
         f"- Merkmalsvergleiche: {t['compared']}",
         f"- **Alle erzeugten Formen richtig: {pct(t['all_generated_correct'], t['compared'])}** (Entscheidungsgröße, Schwelle 95 %)",
         f"- Formmengen identisch: {pct(t['exact'], t['compared'])}; mindestens eine gemeinsame Form: {pct(t['overlap'], t['compared'])}",
         "",
         ("**Entscheidung:** Gesamtquote ≥ 95 % → Generator für alle Kernmerkmale."
          if res["precision"] >= 0.95 else
          f"**Entscheidung:** Gesamtquote < 95 % → Generator nur für die {len(res['allowed_features'])} Merkmale, "
          "die einzeln ≥ 95 % erreichen (mind. 50 Vergleiche): " + ", ".join(res["allowed_features"]) + "."),
         "", "| Merkmal | Vergleiche | alle richtig | identisch |", "|---|---:|---:|---:|"]
    for feat, c in sorted(res["per_feature"].items(), key=lambda kv: kv[1]["all_generated_correct"] / max(kv[1]["compared"], 1)):
        L.append(f"| {feat} | {c['compared']} | {pct(c['all_generated_correct'], c['compared'])} | {pct(c['exact'], c['compared'])} |")
    path.write_text("\n".join(L) + "\n", encoding="utf-8")
    return path
