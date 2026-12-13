"""Phase 3: German translations for Finnish lemmas.

Direct pairs (dewikt, fiwikt[+dump], wikidata, apertium) and pivot pairs (enwikt: Finnish and
German words in the same English translation table) are attached to lemmas. Every pair keeps
all its evidence in evidence_json; confidence is a pure function of the evidence and can be
recomputed for any set of excluded sources (used by render/build --exclude-source).
"""

from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Iterator

import orjson
import yaml

ORIGIN_OF = {
    "dewikt": "dewikt_direct", "fiwikt": "fiwikt_direct", "fiwikt_dump": "fiwikt_direct",
    "wikidata": "wikidata_direct", "apertium": "apertium_direct", "enwikt": "enwikt_pivot",
    "ses": "ses_direct", "ses_ssa_de": "ses_direct",
}
ORIGIN_RANK = ["dewikt_direct", "fiwikt_direct", "wikidata_direct", "apertium_direct",
               "ses_direct", "enwikt_pivot"]
WIKTIONARY_FAMILIES = {"dewikt", "fiwikt", "enwikt"}
TOKEN = re.compile(r"[a-zäöüß]+")
STOP = {"a", "an", "the", "of", "to", "or", "and", "in", "on", "for", "as", "be", "with", "by", "something", "someone"}


# --------------------------------------------------------------------------- helpers
def norm(term: str) -> str:
    t = unicodedata.normalize("NFC", term).strip()
    low = t.lower()
    for art in ("der ", "die ", "das ", "sich "):
        if low.startswith(art) and len(t) > len(art):
            t = t[len(art):]
            break
    return t.strip(" .;,").replace("­", "")


def family(cfg: dict[str, Any], source_id: str) -> str:
    for fam, members in cfg["translations"]["families"].items():
        if source_id in members:
            return fam
    return source_id


# --------------------------------------------------------------------------- confidence
def item_score(cfg: dict[str, Any], item: dict) -> float:
    t = cfg["translations"]
    if item["source_id"] == "enwikt":
        s = t["pivot"]["base"] * item.get("factor", 1.0)
    else:
        s = t["direct_base"].get(family(cfg, item["source_id"]), 0.5)
    if item.get("pos_match") is False:
        s *= t["pos_mismatch_factor"]
    return s


def confidence(cfg: dict[str, Any], evidence: list[dict], excluded: Iterable[str] = ()) -> float:
    """Noisy-OR over independent families; within a family the max counts (pivot: capped OR)."""
    excluded = set(excluded)
    if any(e.get("source_id") == "override" and e.get("action") == "remove" for e in evidence):
        return 0.0
    fam_scores: dict[str, float] = {}
    pivot_scores: list[float] = []
    for e in evidence:
        sid = e["source_id"]
        if sid == "override" or sid in excluded:
            continue
        s = item_score(cfg, e)
        if sid == "enwikt":
            pivot_scores.append(s)
            continue
        f = family(cfg, sid)
        fam_scores[f] = max(fam_scores.get(f, 0.0), s)
    if pivot_scores:
        p = 1.0
        for s in pivot_scores:
            p *= 1 - s
        fam_scores["enwikt"] = min(1 - p, 0.75)
    if "apertium" in fam_scores and WIKTIONARY_FAMILIES & set(fam_scores):
        fam_scores["apertium"] *= cfg["translations"]["apertium_dependency_factor"]
    q = 1.0
    for s in fam_scores.values():
        q *= 1 - s
    c = 1 - q
    for e in evidence:
        if e.get("source_id") == "override" and e.get("action") == "downgrade":
            c *= float(e.get("factor", 0.5))
    return round(c, 4)


def best_origin(evidence: list[dict], excluded: Iterable[str] = ()) -> str | None:
    excluded = set(excluded)
    origins = {ORIGIN_OF[e["source_id"]] for e in evidence
               if e["source_id"] in ORIGIN_OF and e["source_id"] not in excluded}
    return next((o for o in ORIGIN_RANK if o in origins), None)


# --------------------------------------------------------------------------- pivot extraction
def extract_pivot(con: sqlite3.Connection, path: Path, cfg: dict[str, Any], source_version: str,
                  manifest_key: str) -> dict:
    import gzip

    con.execute("DELETE FROM pivot_table")
    skip_tags = set(cfg["translations"]["skip_de_tags"])
    stats: Counter = Counter()
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as fh:
        for lineno, line in enumerate(fh, start=1):
            if b'"lang_code": "fi"' not in line or b'"lang_code": "de"' not in line:
                continue
            e = orjson.loads(line)
            if e.get("lang_code") != "en":
                continue
            items = list(e.get("translations") or [])
            for s in e.get("senses") or []:
                items.extend(s.get("translations") or [])
            tables: dict[str, dict[str, list]] = defaultdict(lambda: {"fi": [], "de": []})
            for t in items:
                lc, w = t.get("lang_code"), t.get("word")
                if lc not in ("fi", "de") or not w:
                    continue
                if lc == "de" and skip_tags & set(t.get("tags") or []):
                    stats["de_skipped_tag"] += 1
                    continue
                entry = {"word": w, "tags": t.get("tags") or []}
                if entry not in tables[t.get("sense") or ""][lc]:
                    tables[t.get("sense") or ""][lc].append(entry)
            for sense, tb in tables.items():
                if not tb["fi"] or not tb["de"]:
                    continue
                con.execute(
                    "INSERT INTO pivot_table(en_word, en_pos, table_sense, n_en_senses, fi_json, de_json,"
                    " source_id, source_version, source_ref) VALUES (?,?,?,?,?,?,?,?,?)",
                    (e.get("word"), e.get("pos"), sense, len(e.get("senses") or []),
                     json.dumps(tb["fi"], ensure_ascii=False), json.dumps(tb["de"], ensure_ascii=False),
                     "enwikt", source_version, f"{manifest_key}:{lineno}"))
                stats["tables"] += 1
    con.commit()
    return dict(stats)


# --------------------------------------------------------------------------- merge
GENDER_TAGS = {"masculine": "m", "feminine": "f", "neuter": "n"}


def _tokens(s: str | None) -> set[str]:
    return {t for t in TOKEN.findall((s or "").lower()) if t not in STOP and len(t) > 1}


class LemmaIndex:
    def __init__(self, con: sqlite3.Connection):
        self.by_word: dict[str, list[tuple[int, str, int]]] = defaultdict(list)
        rows = con.execute(
            "SELECT l.id, l.word, l.pos, count(s.id) FROM lemma l LEFT JOIN sense s ON s.lemma_id=l.id"
            " GROUP BY l.id")
        for lid, word, pos, n in rows:
            self.by_word[word].append((lid, pos, n))
        self.senses: dict[int, list[tuple[int, set[str]]]] = defaultdict(list)
        for sid, lid, gloss in con.execute('SELECT id, lemma_id, gloss_en FROM sense ORDER BY lemma_id, "order"'):
            self.senses[lid].append((sid, _tokens(gloss)))

    def resolve(self, word: str, pos: str | None) -> tuple[int | None, bool | None, str]:
        """-> (lemma_id, pos_match, status)."""
        cands = self.by_word.get(word)
        if not cands:
            return None, None, "no_lemma"
        if pos:
            same = [c for c in cands if c[1] == pos]
            if same:
                return max(same, key=lambda c: c[2])[0], True, "ok"
            return max(cands, key=lambda c: c[2])[0], False, "pos_mismatch"
        return max(cands, key=lambda c: c[2])[0], None, "pos_unknown"

    def best_sense(self, lemma_id: int, en_word: str, table_sense: str | None) -> int | None:
        want = _tokens(en_word)
        ctx = _tokens(table_sense)
        best, best_score = None, 0.0
        for sid, toks in self.senses.get(lemma_id, []):
            if not (want & toks):
                continue
            score = 1.0 + len(ctx & toks) * 0.5
            if score > best_score:
                best, best_score = sid, score
        return best


def _load_overrides(path: Path) -> dict:
    if not path.exists():
        return {"remove": [], "downgrade": []}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {"remove": data.get("remove") or [], "downgrade": data.get("downgrade") or []}


def _direct_rows(con: sqlite3.Connection, stats: Counter) -> Iterator[tuple]:
    """(fi, de, gender, pos, source_id, source_version, ref, detail)."""
    for fi, de, g, pos, d, si, sd, sv, ref in con.execute(
            "SELECT fi, de, de_gender, pos, direction, sense_index, sense_de, source_version, source_ref FROM dewikt_pair"):
        yield fi, de, g, pos, "dewikt", sv, ref, {"direction": d, "sense_index": si, "sense_de": sd}
    # fi.wiktionary: drop DBnary multi-word terms that the dump parser splits into parts
    dump_terms: dict[str, set[str]] = defaultdict(set)
    for w, t in con.execute("SELECT word, de_term FROM fiwikt_translation WHERE path='dump'"):
        dump_terms[w].add(norm(t))
    # tokens of multi-word dump terms ("Reklame machen") that the dump does not list on their own
    dump_tokens_only: dict[str, set[str]] = defaultdict(set)
    for w, terms in dump_terms.items():
        for term in terms:
            if " " in term:
                dump_tokens_only[w].update(tok for tok in term.split() if tok not in terms)
    for w, t, g, pos, path, sid, sv, ref, sno, gloss in con.execute(
            "SELECT word, de_term, de_gender, pos, path, source_id, source_version, source_ref, sense_no, gloss_fi"
            " FROM fiwikt_translation"):
        if path == "dbnary" and " " in t.strip() and w in dump_terms:
            # DBnary glues several links of one line ("Mutter Mutti", "fahren ajoneuvo").
            # If the dump parser read the same page, does not have the full expression,
            # but has one of its parts as a term, the DBnary term is a glued artefact.
            full = norm(t)
            parts = [norm(p) for p in t.split()]
            if full not in dump_terms[w] and any(p in dump_terms[w] for p in parts):
                stats["dbnary_glued_terms_dropped"] += 1
                continue
        if path == "dbnary" and " " not in t.strip() and norm(t) in dump_tokens_only.get(w, ()):
            # DBnary split a multi-word expression into single links ("Reklame", "machen")
            stats["dbnary_fragment_dropped"] += 1
            continue
        yield w, t, g, pos, sid, sv, ref, {"path": path, "sense_no": sno, "gloss_fi": gloss}
    for lemma, de, g, pos, sv, ref in con.execute(
            "SELECT lemma, de_term, de_gender, pos, source_version, source_ref FROM wikidata_translation"):
        if de:
            yield lemma, de, g, pos, "wikidata", sv, ref, {}
    for fi, de, g, pos, d, sv, ref in con.execute(
            "SELECT fi, de, de_gender, pos, direction, source_version, source_ref FROM apertium_pair"):
        yield fi, de, g, pos, "apertium", sv, ref, {"direction": d}


def merge(con: sqlite3.Connection, cfg: dict[str, Any], overrides_path: Path,
          enabled: set[str]) -> dict:
    stats: Counter = Counter()
    idx = LemmaIndex(con)
    pairs: dict[tuple[int, str], dict] = {}

    def add(lemma_id, de, gender, item, sense_id=None):
        # Qualifiers in parentheses ("(periodisch) wiederkehrend") are notes, not part of the term.
        if "(" in de:
            clean = re.sub(r"\s*\([^()]*\)\s*", " ", de).strip()
            if clean and clean != de.strip():
                item = {**item, "qualifier": de.strip()}
                stats["qualifier_split"] += 1
                de = clean
        # case-insensitive within one lemma (Apertium has some lower-cased nouns: 'haus')
        key = (lemma_id, norm(de).casefold())
        if not key[1]:
            stats["empty_term"] += 1
            return
        p = pairs.setdefault(key, {"forms": Counter(), "genders": Counter(), "evidence": [],
                                   "senses": Counter()})
        p["forms"][de.strip()] += 1
        if gender:
            p["genders"][gender] += 1
        if sense_id:
            p["senses"][sense_id] += 1
        p["evidence"].append(item)

    for fi, de, g, pos, sid, sv, ref, detail in _direct_rows(con, stats):
        if sid not in enabled or not fi or not de:
            continue
        lemma_id, pos_match, status = idx.resolve(fi.strip(), pos)
        stats[f"direct_{status}"] += 1
        if lemma_id is None:
            stats[f"unmatched_{sid}"] += 1
            continue
        add(lemma_id, de, g, {"source_id": sid, "source_version": sv, "ref": ref,
                              "pos_match": pos_match, **detail})

    if "enwikt" in enabled:
        p = cfg["translations"]["pivot"]
        for en_word, en_pos, sense, n_en, fi_json, de_json, sv, ref in con.execute(
                "SELECT en_word, en_pos, table_sense, n_en_senses, fi_json, de_json, source_version, source_ref FROM pivot_table"):
            fis, des = json.loads(fi_json), json.loads(de_json)
            factor = max(p["min_factor"], 1 - p["per_extra_fi"] * (len(fis) - 1)
                         - p["per_extra_de"] * (len(des) - 1) - p["per_extra_en_sense"] * ((n_en or 1) - 1))
            for f in fis:
                lemma_id, pos_match, status = idx.resolve(f["word"], en_pos)
                stats[f"pivot_{status}"] += 1
                if lemma_id is None:
                    continue
                sense_id = idx.best_sense(lemma_id, en_word, sense)
                stats["pivot_sense_linked" if sense_id else "pivot_sense_unlinked"] += 1
                for d in des:
                    gender = "/".join(GENDER_TAGS[t] for t in d["tags"] if t in GENDER_TAGS) or None
                    add(lemma_id, d["word"], gender,
                        {"source_id": "enwikt", "source_version": sv, "ref": ref, "pos_match": pos_match,
                         "en_word": en_word, "table_sense": sense, "factor": round(factor, 3),
                         "n_fi": len(fis), "n_de": len(des)}, sense_id)

    ov = _load_overrides(overrides_path)
    words = {lid: w for w, lst in idx.by_word.items() for lid, _p, _n in lst}
    for rule in ov["remove"] + ov["downgrade"]:
        action = "remove" if rule in ov["remove"] else "downgrade"
        hit = 0
        for (lid, de_n), p in pairs.items():
            if words.get(lid) == rule["fi"] and de_n == norm(rule["de"]).casefold():
                p["evidence"].append({"source_id": "override", "action": action,
                                      "factor": rule.get("factor", 0.5), "reason": rule.get("reason")})
                hit += 1
        stats[f"override_{action}_hits"] += hit

    con.execute("DELETE FROM translation_de")
    thr = cfg["translations"]["display_threshold"]
    for (lid, _n), p in pairs.items():
        ev = p["evidence"]
        conf = confidence(cfg, ev)
        origin = best_origin(ev)
        srcs = sorted({e["source_id"] for e in ev if e["source_id"] != "override"})
        # display form: most frequent; ties -> capitalised variant first (German nouns)
        de_term = sorted(p["forms"].items(), key=lambda kv: (-kv[1], not kv[0][:1].isupper()))[0][0]
        gender = p["genders"].most_common(1)[0][0] if p["genders"] else None
        sense_id = p["senses"].most_common(1)[0][0] if p["senses"] else None
        con.execute(
            "INSERT INTO translation_de(lemma_id, sense_id, de_term, de_gender, origin, confidence,"
            " evidence_json, source_id, source_version, source_ref) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (lid, sense_id, de_term, gender, origin, conf, json.dumps(ev, ensure_ascii=False),
             ",".join(srcs), ",".join(sorted({e.get("source_version", "") for e in ev if e.get("source_version")})),
             ev[0].get("ref", "")))
        stats["pairs"] += 1
        stats["pairs_shown"] += conf >= thr
    con.commit()
    return dict(stats)


def attach_kotus(con: sqlite3.Connection) -> dict:
    """Kotus inflection type per lemma (word + compatible part of speech)."""
    pos_fi = {"noun": "substantiivi", "adj": "adjektiivi", "verb": "verbi", "adv": "adverbi",
              "pron": "pronomini", "num": "numeraali", "intj": "interjektio", "conj": "konjunktio",
              "postp": "postpositio", "prep": "prepositio"}
    con.execute("DELETE FROM lemma_kotus")
    stats: Counter = Counter()
    kotus = defaultdict(list)
    for word, pos, kt, gr, sv, ref in con.execute(
            "SELECT word, pos_fi, kotus_type, gradation, source_version, source_ref FROM kotus_word WHERE kotus_type IS NOT NULL"):
        kotus[word].append((pos or "", kt, gr, sv, ref))
    for lid, word, pos in con.execute("SELECT id, word, pos FROM lemma").fetchall():
        cands = kotus.get(word)
        if not cands:
            continue
        want = pos_fi.get(pos)
        hit = [c for c in cands if want and want in c[0]] or (cands if len(cands) == 1 else [])
        if not hit:
            stats["ambiguous"] += 1
            continue
        _p, kt, gr, sv, ref = hit[0]
        con.execute("INSERT INTO lemma_kotus VALUES (?,?,?,?,?,?)", (lid, kt, gr, "kotus", sv, ref))
        stats["attached"] += 1
    con.commit()
    return dict(stats)
