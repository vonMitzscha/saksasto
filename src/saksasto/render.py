"""Assemble page data from SQLite and render HTML with Jinja2 (offline, no external resources)."""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import quote

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .external_links import kielitoimisto_link, ses_link
from .paths import PROJECT_ROOT, TEMPLATES_DIR
from .tags_de import GRAMMAR, REGISTER, REGISTER_COLOR, USAGE
from .translations import best_origin, confidence

POS_DE = {
    "noun": "Substantiv", "verb": "Verb", "adj": "Adjektiv", "adv": "Adverb", "name": "Eigenname",
    "num": "Numerale", "pron": "Pronomen", "conj": "Konjunktion", "intj": "Interjektion",
    "postp": "Postposition", "prep": "Präposition", "particle": "Partikel", "phrase": "Wendung",
    "abbrev": "Abkürzung", "suffix": "Suffix", "prefix": "Präfix", "proverb": "Sprichwort",
    "det": "Determinativ", "character": "Buchstabe", "symbol": "Symbol", "article": "Artikel",
    "contraction": "Kontraktion", "infix": "Infix", "interfix": "Interfix", "punct": "Satzzeichen",
}
POS_COLOR = {"noun": "blue", "name": "blue", "verb": "green", "adj": "orange", "adv": "purple",
             "num": "teal", "pron": "indigo", "intj": "pink", "conj": "brown", "postp": "brown",
             "prep": "brown", "particle": "brown", "phrase": "cyan", "abbrev": "gray"}
GENDER_DE = {"m": "m", "f": "f", "n": "n", "m/f": "m/f", "pl": "Pl."}
# Kotus consonant gradation types (Nykysuomen sanalista)
GRADATION = {"A": "kk : k", "B": "pp : p", "C": "tt : t", "D": "k : –", "E": "p : v",
             "F": "t : d", "G": "nk : ng", "H": "mp : mm", "I": "lt : ll", "J": "nt : nn",
             "K": "rt : rr", "L": "k : j", "M": "k : v"}
POSSESSIVE = {"possessive", "singular-possessive", "plural-possessive"}
NOMINAL_POS = {"noun", "adj", "name", "num", "pron"}
CASES = ["nominative", "genitive", "partitive", "accusative", "inessive", "elative", "illative",
         "adessive", "ablative", "allative", "essive", "translative", "instructive", "abessive",
         "comitative"]
CASE_GROUP = {"nominative": "Grammatische Fälle", "genitive": "Grammatische Fälle",
              "partitive": "Grammatische Fälle", "accusative": "Grammatische Fälle",
              "inessive": "Innere Lokalfälle", "elative": "Innere Lokalfälle", "illative": "Innere Lokalfälle",
              "adessive": "Äußere Lokalfälle", "ablative": "Äußere Lokalfälle", "allative": "Äußere Lokalfälle",
              "essive": "Weitere Fälle", "translative": "Weitere Fälle", "instructive": "Weitere Fälle",
              "abessive": "Weitere Fälle", "comitative": "Weitere Fälle"}
PERSONS = [("first-person", "singular", "1. Sg."), ("second-person", "singular", "2. Sg."),
           ("third-person", "singular", "3. Sg."), ("first-person", "plural", "1. Pl."),
           ("second-person", "plural", "2. Pl."), ("third-person", "plural", "3. Pl.")]
VERB_BLOCKS = [  # (title, mood, tense)
    ("Indikativ Präsens", "indicative", "present"), ("Indikativ Imperfekt", "indicative", "past"),
    ("Indikativ Perfekt", "indicative", "perfect"), ("Indikativ Plusquamperfekt", "indicative", "pluperfect"),
    ("Konditional Präsens", "conditional", "present"), ("Konditional Perfekt", "conditional", "perfect"),
    ("Imperativ", "imperative", "present"), ("Potential Präsens", "potential", "present"),
    ("Potential Perfekt", "potential", "perfect"),
]
CASE_ABBR = {"nominative": "Nom.", "genitive": "Gen.", "partitive": "Part.", "accusative": "Akk.",
             "inessive": "Iness.", "elative": "Elat.", "illative": "Ill.", "adessive": "Adess.",
             "ablative": "Abl.", "allative": "All.", "essive": "Ess.", "translative": "Transl.",
             "instructive": "Instr.", "abessive": "Abess.", "comitative": "Kom."}
# Colours of grammatical marks (user decision 2026-12-13, Apple HIG system colours).
CASE_COLOR = {"nominative": "red", "genitive": "green", "partitive": "yellow", "accusative": "brown",
              "inessive": "orange", "elative": "orange", "illative": "orange",
              "adessive": "yellow", "ablative": "yellow", "allative": "yellow",
              "essive": "mint", "translative": "teal", "instructive": "purple",
              "abessive": "indigo", "comitative": "cyan"}
NUMBER_COLOR = {"Sg.": "blue", "Pl.": "red", "singular": "blue", "plural": "red"}
GENDER_COLOR = {"m": "blue", "f": "pink", "n": "green"}
NOUN_KEY = [("Nom. Sg.", {"nominative", "singular"}), ("Gen. Sg.", {"genitive", "singular"}),
            ("Part. Sg.", {"partitive", "singular"}), ("Ill. Sg.", {"illative", "singular"}),
            ("Gen. Pl.", {"genitive", "plural"}), ("Part. Pl.", {"partitive", "plural"}),
            ("Ill. Pl.", {"illative", "plural"})]
VERB_KEY = [("1. Infinitiv", {"infinitive-i"}),
            ("Präs. 1. Sg.", {"indicative", "present", "first-person", "singular"}),
            ("Imperf. 3. Sg.", {"indicative", "past", "third-person", "singular"}),
            ("Kond. 3. Sg.", {"conditional", "present", "third-person", "singular"}),
            ("Pot. 3. Sg.", {"potential", "present", "third-person", "singular"}),
            ("Imperativ 3. Sg.", {"imperative", "present", "third-person", "singular"}),
            ("Partizip Perf. akt.", {"participle", "past", "active"}),
            ("Passiv Imperf.", {"indicative", "passive", "past"})]
WIKT = {"enwikt": "https://en.wiktionary.org/wiki/", "dewikt": "https://de.wiktionary.org/wiki/",
        "fiwikt": "https://fi.wiktionary.org/wiki/"}


def page_path(word: str) -> str:
    """ZIM path for a headword (no namespace prefix; '/' is not allowed inside a title path)."""
    return word.replace("/", "∕")


def href(word: str) -> str:
    return quote(page_path(word), safe="")


def de_path(term: str) -> str:
    """ZIM path of a German headword page (German -> Finnish)."""
    return "de/" + term.replace("/", "∕")


VERB_SHORT = {"Indikativ Präsens": "Präsens", "Indikativ Imperfekt": "Imperfekt", "Indikativ Perfekt": "Perfekt",
              "Indikativ Plusquamperfekt": "Plusqu.", "Konditional Präsens": "Kond.", "Konditional Perfekt": "Kond. Perf.",
              "Imperativ": "Imperativ", "Potential Präsens": "Potential", "Potential Perfekt": "Pot. Perf."}


def tag_labels(tags: Iterable[str]) -> list[dict]:
    out = []
    for t in tags:
        if t in REGISTER:
            out.append({"text": REGISTER[t], "kind": "register", "color": REGISTER_COLOR.get(t, "gray")})
        elif t in USAGE:
            out.append({"text": USAGE[t], "kind": "usage", "color": "gray"})
    return out


def _forms(con, lemma_id: int) -> list[tuple[str, frozenset]]:
    rows = []
    for form, tj in con.execute("SELECT form, tags_json FROM form WHERE lemma_id=?", (lemma_id,)):
        tags = frozenset(json.loads(tj))
        if "error-unrecognized-form" in tags or tags & POSSESSIVE:
            continue
        rows.append((form, tags))
    return rows


def _pick(forms, want: set, forbid: set = frozenset()) -> list[str]:
    hit = [f for f, t in forms if want <= t and not (t & forbid)]
    return list(dict.fromkeys(hit))


def _past_participles(forms) -> tuple[list[str], list[str]]:
    """Wiktextract tags Finnish past participles as 'infinitive-i-long past' (shifted table
    headers); split them by ending into active (-nut/-nyt …) and passive (-ttu/-tty/-tu/-ty)."""
    both = _pick(forms, {"infinitive-i-long", "past"}) + _pick(forms, {"participle", "past"}, {"passive"})
    passive = [f for f in both if f.endswith(("ttu", "tty", "tu", "ty"))]
    active = [f for f in both if f not in passive]
    return list(dict.fromkeys(active)), list(dict.fromkeys(passive))


def key_forms(pos: str, forms) -> list[dict]:
    spec = VERB_KEY if pos == "verb" else NOUN_KEY if pos in NOMINAL_POS else []
    out = []
    for label, want in spec:
        if label == "Partizip Perf. akt.":
            hit = _past_participles(forms)[0]
        elif pos in NOMINAL_POS:
            case = next(iter(want & set(CASES)))
            hit = _case_pick(forms, case, "plural" if "plural" in want else "singular")
        else:
            hit = _pick(forms, want, {"negative", "connegative"})
        if hit:
            item = {"label": label, "forms": hit[:2]}
            if pos in NOMINAL_POS:
                case = next(iter(want & set(CASES)))
                num = "Pl." if "plural" in want else "Sg."
                item.update(case=CASE_ABBR[case], color=CASE_COLOR[case], num=num,
                            num_color=NUMBER_COLOR[num])
            out.append(item)
    return out


PERSON_TAGS = {"first-person", "second-person", "third-person"}


def _case_pick(forms, case: str, number: str) -> list[str]:
    """Forms for exactly this case (rows tagged with several cases, e.g. accusative=genitive, are
    only used if no exact form exists)."""
    other = set(CASES) - {case}
    exact = _pick(forms, {case, number}, other | PERSON_TAGS)
    return exact or _pick(forms, {case, number}, PERSON_TAGS)


def noun_table(forms) -> list[dict] | None:
    rows = []
    for case in CASES:
        sg = _case_pick(forms, case, "singular")
        pl = _case_pick(forms, case, "plural")
        if sg or pl:
            rows.append({"case": GRAMMAR[case], "group": CASE_GROUP[case],
                         "color": CASE_COLOR[case], "sg": sg, "pl": pl})
    return rows if len(rows) >= 6 else None


PRONOUNS = [("first-person", "singular", "minä", "1. Sg."), ("second-person", "singular", "sinä", "2. Sg."),
            ("third-person", "singular", "hän", "3. Sg."), ("first-person", "plural", "me", "1. Pl."),
            ("second-person", "plural", "te", "2. Pl."), ("third-person", "plural", "he", "3. Pl.")]
# Moods with their simple and compound tenses (layout after the usual Finnish conjugation tables)
MOODS = [("Indikativ", [("Präsens", "indicative", "present"), ("Perfekt", "indicative", "perfect"),
                         ("Imperfekt", "indicative", "past"), ("Plusquamperfekt", "indicative", "pluperfect")]),
         ("Konditional", [("Präsens", "conditional", "present"), ("Perfekt", "conditional", "perfect")]),
         ("Potential", [("Präsens", "potential", "present"), ("Perfekt", "potential", "perfect")]),
         ("Imperativ", [("Präsens", "imperative", "present"), ("Perfekt", "imperative", "perfect")])]


def _tense_rows(forms, mood: str, tense: str) -> list[dict]:
    rows = []
    for person, number, pron, abbr in PRONOUNS:
        pos_ = _pick(forms, {mood, tense, person, number}, {"negative", "passive"})
        neg = _pick(forms, {mood, tense, person, number, "negative"}, {"passive"})
        rows.append({"label": pron, "hint": abbr, "pos": pos_, "neg": neg})
    pas = _pick(forms, {mood, tense, "passive"}, {"negative", "participle"})
    pas_neg = _pick(forms, {mood, tense, "passive", "negative"}, {"participle"})
    rows.append({"label": "Passiv", "hint": "", "pos": pas, "neg": pas_neg})
    return rows if any(r["pos"] or r["neg"] for r in rows) else []


def verb_table(forms) -> dict | None:
    moods = []
    for mood_title, tenses in MOODS:
        tables = []
        for title, mood, tense in tenses:
            rows = _tense_rows(forms, mood, tense)
            if rows:
                tables.append({"title": title, "rows": rows})
        if tables:
            moods.append({"title": mood_title, "tables": tables})
    # Non-finite forms. Wiktextract shifts the headers of the Finnish nominal-forms table:
    # 'second-person' = 2nd infinitive, 'third-person' = 3rd infinitive, 'fourth-person' = 4th.
    act_pp, pas_pp = _past_participles(forms)
    pres_pas = _pick(forms, {"participle", "present", "passive"})
    pass_stem = pres_pas[0][:-3] if pres_pas else None      # ostettava -> ostett, oltava -> olt

    def split(hit):
        if not pass_stem:
            return hit, []
        return [h for h in hit if not h.startswith(pass_stem)], [h for h in hit if h.startswith(pass_stem)]

    infinitives = []
    first = _pick(forms, {"infinitive-i"}, {"infinitive-i-long"})
    if first:
        infinitives.append({"label": "1. Infinitiv", "act": first[:1], "pas": []})
    for label, want in [("2. Inf. Inessiv", {"inessive", "second-person"}), ("2. Inf. Instruktiv", {"instructive", "second-person"}),
                        ("3. Inf. Inessiv", {"inessive", "third-person"}), ("3. Inf. Elativ", {"elative", "third-person"}),
                        ("3. Inf. Illativ", {"illative", "third-person"}), ("3. Inf. Adessiv", {"adessive", "third-person"}),
                        ("3. Inf. Abessiv", {"abessive", "third-person"}), ("3. Inf. Instruktiv", {"instructive", "third-person"}),
                        ("4. Infinitiv", {"fourth-person", "noun-from-verb"})]:
        hit = _pick(forms, want, {"negative"} if "fourth-person" not in want else set())
        if hit:
            act, pas = split(hit)
            infinitives.append({"label": label, "act": act[:1], "pas": pas[:1]})
    participles = []
    for label, act, pas in [("Präsens", _pick(forms, {"participle", "present", "active"}), pres_pas),
                            ("Perfekt", act_pp, pas_pp),
                            ("Agens", _pick(forms, {"agent"}), []),
                            ("Negation", _pick(forms, {"inessive", "negative", "second-person"}), [])]:
        if act or pas:
            participles.append({"label": label, "act": act[:1], "pas": pas[:1]})
    if not moods and not infinitives and not participles:
        return None
    return {"moods": moods, "infinitives": infinitives, "participles": participles}


class PageBuilder:
    def __init__(self, con: sqlite3.Connection, cfg: dict[str, Any], enabled: set[str],
                 also_form_of: dict[str, dict] | None = None, ses_manual: dict[str, str] | None = None):
        self.con, self.cfg, self.enabled = con, cfg, enabled
        self.excluded = set(cfg["sources"]) - enabled
        self.thr = cfg["translations"]["display_threshold"]
        self.also = also_form_of or {}
        self.ses_manual = ses_manual or {}
        self.link_suffix = ""

    MARKED = {"vulgar", "offensive", "derogatory", "pejorative", "slang", "colloquial", "dated",
              "archaic", "obsolete", "dialectal", "rare", "humorous", "childish", "euphemistic"}

    def _translations(self, lemma_id: int) -> list[dict]:
        sense_tags = {sid: [t for t in json.loads(tj) if t in self.MARKED]
                      for sid, tj in self.con.execute("SELECT id, tags_json FROM sense WHERE lemma_id=?", (lemma_id,))}
        out = []
        for tid, sense_id, de, g, evj in self.con.execute(
                "SELECT id, sense_id, de_term, de_gender, evidence_json FROM translation_de WHERE lemma_id=?",
                (lemma_id,)):
            ev = json.loads(evj)
            conf = confidence(self.cfg, ev, self.excluded)
            if conf < self.thr:
                continue
            origin = best_origin(ev, self.excluded)
            if origin is None:
                continue
            srcs = sorted({e["source_id"] for e in ev if e["source_id"] not in self.excluded
                           and e["source_id"] != "override"})
            if g and not de[:1].isupper():
                g = None    # gender only for nouns (capitalised); dewikt/Apertium attach it to adverbs etc.
            marks = tag_labels(sense_tags.get(sense_id, [])) if sense_id else []
            out.append({"term": de, "gender": GENDER_DE.get(g or "", None), "register": marks,
                        "gender_color": GENDER_COLOR.get(g or "", "gray"), "confidence": conf,
                        "de_href": quote(de_path(de), safe="/") + self.link_suffix,
                        "pivot": origin == "enwikt_pivot", "origin": origin, "sources": srcs,
                        "sense_id": sense_id, "href_de": None})
        # neutral translations first; register-marked ones (vulgar, slang, dated …) after them
        out.sort(key=lambda t: (t["pivot"], bool(t["register"]), -t["confidence"], t["term"].lower()))
        return out

    def _fi_definitions(self, word: str, pos: str) -> list[dict]:
        if not ({"fiwikt", "fiwikt_dump"} & self.enabled):
            return []
        path = "dbnary" if "fiwikt" in self.enabled else "dump"
        tags_by_no: dict[str, list[str]] = {}
        if "fiwikt_dump" in self.enabled:
            for no, tj in self.con.execute(
                    "SELECT s.sense_no, s.tags_json FROM fiwikt_sense s JOIN fiwikt_entry e USING(entry_key)"
                    " WHERE e.path='dump' AND e.word=? AND e.pos=?", (word, pos)):
                tags_by_no[no] = json.loads(tj)
        out = []
        for no, d, tj, exj in self.con.execute(
                "SELECT s.sense_no, s.definition_fi, s.tags_json, s.examples_json FROM fiwikt_sense s"
                " JOIN fiwikt_entry e USING(entry_key) WHERE e.path=? AND e.word=? AND e.pos=?"
                " ORDER BY CAST(s.sense_no AS INTEGER)", (path, word, pos)):
            if not d:
                continue
            tags = list(dict.fromkeys(json.loads(tj) + tags_by_no.get(no, [])))
            out.append({"n": no, "text": d, "labels": tag_labels(tags), "examples": json.loads(exj or "[]")[:3]})
        return out

    def build(self, word: str) -> dict | None:
        lemmas = self.con.execute(
            "SELECT id, pos, kotus_type, gradation, etymology, source_url FROM lemma WHERE word=? ORDER BY id",
            (word,)).fetchall()
        if not lemmas:
            return None
        homographs, all_srcs = [], {"enwikt"}
        for lid, pos, k_en, g_en, etym, url in lemmas:
            forms = _forms(self.con, lid)
            kot = None
            if "kotus" in self.enabled:
                kot = self.con.execute("SELECT kotus_type, gradation FROM lemma_kotus WHERE lemma_id=?", (lid,)).fetchone()
            ktype, kgrad, ksrc = (kot[0], kot[1], "kotus") if kot else (k_en, None, "enwikt" if k_en else None)
            model = self.con.execute("SELECT kotus_model FROM lemma WHERE id=?", (lid,)).fetchone()[0]
            if model and ktype != k_en:
                model = None   # model word belongs to the enwikt class, not to a differing Kotus type
            senses = []
            trs = self._translations(lid)
            by_sense = defaultdict(list)
            for t in trs:
                if t["sense_id"]:
                    by_sense[t["sense_id"]].append(t)
            for n, (sid, gloss, tj, exj) in enumerate(self.con.execute(
                    'SELECT id, gloss_en, tags_json, examples_json FROM sense WHERE lemma_id=? ORDER BY "order"', (lid,)), 1):
                senses.append({"n": n, "gloss": gloss, "labels": tag_labels(json.loads(tj)),
                               "examples": json.loads(exj or "[]"), "translations": by_sense.get(sid, [])})
            for t in trs:
                all_srcs.update(s for s in t["sources"])
            fi_defs = self._fi_definitions(word, pos)
            if fi_defs:
                all_srcs.add("fiwikt" if "fiwikt" in self.enabled else "fiwikt_dump")
            if ksrc == "kotus":
                all_srcs.add("kotus")
            table = None
            if pos in NOMINAL_POS:
                rows = noun_table(forms)
                table = {"kind": "noun", "rows": rows} if rows else None
            elif pos == "verb":
                vt = verb_table(forms)
                table = {"kind": "verb", **vt} if vt else None
            tab = ", ".join(t["term"] for t in trs[:2]) or (senses[0]["gloss"].split(";")[0][:24] if senses else POS_DE.get(pos, pos))
            if not senses and not trs:
                continue   # empty homograph (e.g. an entry without glosses) – no empty tab
            homographs.append({
                "pos": pos, "pos_de": POS_DE.get(pos, pos), "tab_label": tab, "color": POS_COLOR.get(pos, "blue"), "kotus_type": ktype, "kotus_source": ksrc,
                "gradation": kgrad, "gradation_desc": GRADATION.get(kgrad or ""), "gradation_en": g_en,
                "model": model, "key_forms": key_forms(pos, forms), "translations": trs,
                "senses": senses, "fi_definitions": fi_defs, "table": table, "etymology": etym,
                "source_url": url,
            })
        if not homographs:
            return None
        also = []
        for w, tagsets in sorted(self.also.get(word, {}).items()):
            also.append({"word": w, "marks": describe_marks(tagsets[0])})
        links = []
        k = kielitoimisto_link(self.cfg, word)
        if k:
            links.append({"label": k[0], "url": k[1]})
        s = ses_link(self.cfg, word, self.ses_manual)
        if s:
            links.append({"label": s[0], "url": s[1]})
        srcs = sorted(all_srcs & self.enabled)
        source_links = [{"label": "en.wiktionary", "url": WIKT["enwikt"] + quote(word) + "#Finnish"}]
        if {"fiwikt", "fiwikt_dump"} & set(srcs):
            source_links.append({"label": "fi.wiktionary", "url": WIKT["fiwikt"] + quote(word)})
        return {"word": word, "path": page_path(word), "homographs": homographs, "also_form_of": also,
                "sources": srcs, "source_links": source_links, "links": links,
                "has_pivot": any(t["pivot"] for h in homographs for t in h["translations"])}


MARK_ABBR = [("indicative", "Ind."), ("conditional", "Kond."), ("imperative", "Imp."),
             ("potential", "Pot."), ("present", "Präs."), ("past", "Imperf."), ("perfect", "Perf."),
             ("pluperfect", "Plusqu."), ("passive", "Pass."), ("negative", "verneint"),
             ("participle", "Partiz."), ("infinitive", "Inf."), ("comparative", "Komp."),
             ("superlative", "Sup.")]
PERSON_ABBR = {"first-person": "1.", "second-person": "2.", "third-person": "3."}


def describe_marks(tags: Iterable[str]) -> list[dict]:
    """Grammatical description as coloured marks: case (filled), number (outlined), rest neutral.
    Corrects Wiktextract's shifted non-finite headers ('second-person' + case = 2nd infinitive)."""
    t = set(tags)
    marks: list[dict] = []
    moods = {"indicative", "conditional", "imperative", "potential"}
    cases = [c for c in CASES if c in t]
    if "fourth-person" in t and "noun-from-verb" in t:
        return [{"text": "4. Inf.", "color": "gray", "num": True}]
    if cases and not (t & moods) and t & {"second-person", "third-person"}:
        n = "2." if "second-person" in t else "3."
        marks.append({"text": f"{n} Inf.", "color": "gray", "num": True})
        t -= {"second-person", "third-person"}
    for c in cases[:1]:
        marks.append({"text": CASE_ABBR[c], "color": CASE_COLOR[c], "num": False})
    for tag, abbr in MARK_ABBR:
        if tag in t:
            marks.append({"text": abbr, "color": "gray", "num": True})
    person = next((PERSON_ABBR[p] for p in PERSON_ABBR if p in t), None)
    if "singular" in t:
        marks.append({"text": f"{person} Sg." if person else "Sg.", "color": "blue", "num": True})
    elif "plural" in t:
        marks.append({"text": f"{person} Pl." if person else "Pl.", "color": "red", "num": True})
    if "infinitive-i-long" in t and "past" in t:
        marks = [{"text": "Partiz. Perf.", "color": "gray", "num": True}]
    if not marks:
        marks.append({"text": "Form", "color": "gray", "num": True})
    return marks


def describe_tags(tags: Iterable[str]) -> str:
    order = ["indicative", "conditional", "imperative", "potential", "present", "past", "perfect",
             "first-person", "second-person", "third-person", "singular", "plural", "passive", "negative",
             "participle", "infinitive"] + CASES
    ts = [t for t in order if t in set(tags)]
    labels = [GRAMMAR.get(t, t) for t in ts]
    return " ".join(labels) or "Form"


def make_env(design: str = "a") -> Environment:
    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=select_autoescape(["html"]),
                      trim_blocks=True, lstrip_blocks=True)
    from .ui_strings import UI

    env.globals["design"] = design
    env.globals["ui"] = UI["de"]
    env.filters["de_href"] = lambda term: quote(de_path(term), safe="/") + env.globals.get("link_suffix", "")
    env.globals["link_suffix"] = ""

    def _href(word: str) -> str:
        return href(word) + env.globals.get("link_suffix", "")

    env.filters["href"] = _href
    return env
