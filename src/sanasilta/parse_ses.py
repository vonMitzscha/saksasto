"""Suomen etymologinen sanakirja (SES, Kotus, CC BY 4.0): parse saved article HTML.

Raw articles are expected under data/raw/ses/articles/ (one HTML file per etym_id, saved
together with a fetch timestamp). This module never fetches anything itself.
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter
from copy import deepcopy
from pathlib import Path

from lxml import html as lh

SES_BASE = "https://kaino.kotus.fi/ses/"
PARTS = {
    "Suomen sanojen alkuperä": "SSA",
    "Etymologinen täydennysosa": "TAYD",
    "Stadin slangin etymologinen sanakirja": "SLANG",
}
UPDATED_RE = re.compile(r"Viimeksi päivitetty\s+(\d{1,2}\.\d{1,2}\.\d{4})")
QUOTES = "’‘'\"“”"
KEEP_ATTRS = {"class", "title", "lang"}


def _cls(name: str) -> str:
    return f"contains(concat(' ', normalize-space(@class), ' '), ' {name} ')"


def _text(el) -> str:
    return re.sub(r"\s+", " ", el.text_content()).strip()


def _strip_quotes(s: str) -> str:
    return s.strip().strip(QUOTES).strip()


def clean_html(el) -> str:
    """Keep semantic spans (class/title/lang), drop links, ids, scripts, styles."""
    el = deepcopy(el)
    for bad in el.xpath(".//script|.//style|.//img"):
        bad.getparent().remove(bad)
    for a in el.xpath(".//a"):
        a.drop_tag()
    for node in el.iter():
        if not isinstance(node.tag, str):
            continue
        for attr in list(node.attrib):
            if attr not in KEEP_ATTRS:
                del node.attrib[attr]
    return lh.tostring(el, encoding="unicode").strip()


def parse_section(part_el, part: str, title: str, abbr: Counter) -> dict:
    hw = part_el.xpath(f".//span[{_cls('hakusanalohko')}]//*[{_cls('hakusana')}]")
    lohko = part_el.xpath(f".//span[{_cls('hakusanalohko')}]")
    gloss_de, gloss_other = None, []
    if lohko:
        for g in lohko[0].xpath(f".//span[{_cls('selite')}]"):
            if g.get("lang") == "de" and gloss_de is None:
                gloss_de = _strip_quotes(_text(g))
            else:
                gloss_other.append({"lang": g.get("lang") or None, "text": _strip_quotes(_text(g))})
    for k in part_el.xpath(f".//span[{_cls('kieli')}][@title]"):
        abbr[(_text(k), "kieli", k.get("title"))] += 1
    for k in part_el.xpath(f".//span[{_cls('alue')}][@title]"):
        abbr[(_text(k), "alue", k.get("title"))] += 1
    for k in part_el.xpath(f".//span[{_cls('lahde')}][@title]"):
        abbr[(_text(k), "lahde", k.get("title"))] += 1
    cognates = []
    for c in part_el.xpath(f".//span[{_cls('cognate')}]"):
        langs = [{"abbr": _text(k), "title": k.get("title")} for k in c.xpath(f"./span[{_cls('kieli')}]")]
        words = []
        for st in c.xpath(f".//span[{_cls('sanantiedot')}]"):
            w = st.xpath(f"./span[{_cls('sana')}]")
            g = st.xpath(f"./span[{_cls('selite')}]")
            words.append({"word": _text(w[0]) if w else None,
                          "gloss": _strip_quotes(_text(g[0])) if g else None})
        areas = [{"abbr": _text(a), "title": a.get("title")} for a in c.xpath(f"./span[{_cls('alue')}]")]
        cognates.append({"languages": langs, "areas": areas, "words": words})
    refs = []
    for r in part_el.xpath(f".//li[{_cls('reference')}]"):
        def one(name):
            x = r.xpath(f".//span[{_cls(name)}]")
            return _text(x[0]) if x else None
        refs.append({"creator": one("dc_creator"), "date": one("dc_date"), "title": one("dc_title"),
                     "location": one("SRC_LocationWithinHost"), "note": one("note")})
    lahdeviite = part_el.xpath(f".//div[{_cls('lahdeviite')}]")
    attest = [{"abbr": _text(l), "title": l.get("title")}
              for l in part_el.xpath(f".//span[{_cls('attestation')}]//span[{_cls('lahde')}]")]
    levikki = part_el.xpath(f".//span[{_cls('levikki')}]")
    return {
        "part": part, "part_title": title,
        "headword": _text(hw[0]) if hw else None,
        "attestation": attest,
        "levikki": _text(levikki[0]) if levikki else None,
        "gloss_de": gloss_de, "gloss_other": gloss_other,
        "derivations": [_text(d) for d in part_el.xpath(f".//span[{_cls('derivation')}]")],
        "cognates": cognates,
        "loans": [_text(x) for x in part_el.xpath(f".//*[{_cls('etym_loan')}]")],
        "comments": [_text(x) for x in part_el.xpath(f".//*[{_cls('kommentti')}]") if _text(x) not in ("~", "=", "|")],
        "notes": [_text(x) for x in part_el.xpath(f".//span[{_cls('note')}]")][:50],
        "references": refs,
        "lahdeviite": _text(lahdeviite[0]) if lahdeviite else None,
        "html_clean": clean_html(part_el),
    }


def parse_article(html_text: str) -> dict:
    doc = lh.fromstring(html_text)
    art = doc.xpath("//article")
    if not art:
        raise ValueError("no <article> element")
    art = art[0]
    h1 = art.xpath(f".//h1[{_cls('hakusana')}]")
    top = art.xpath(f"./div[{_cls('selite')}]")
    link = art.xpath(f".//div[{_cls('jaalinkit')}]//a/@href")
    m = UPDATED_RE.search(_text(doc))
    abbr: Counter = Counter()
    sections = []
    for det in art.xpath("./details"):
        summ = det.xpath("./summary")
        title = _text(summ[0]) if summ else ""
        part = PARTS.get(title, title or "OTHER")
        body = det.xpath("./div") or [det]
        sections.append(parse_section(body[0], part, title, abbr))
    etym = re.search(r"etym_id=(ETYM_[0-9a-f]+)", link[0]) if link else None
    word = re.search(r"word=([^&]+)", link[0]) if link else None
    hom = None
    if word and ":" in word.group(1):
        hom = int(word.group(1).split(":", 1)[1])
    return {
        "etym_id": etym.group(1) if etym else None,
        "headword": _text(h1[0]) if h1 else None,
        "homonym": hom,
        "definition_fi": _text(top[0]) if top else None,
        "article_url": SES_BASE + link[0].lstrip("./") if link else None,
        "last_updated": m.group(1) if m else None,
        "sections": sections,
        "abbreviations": abbr,
    }


def write_article(con: sqlite3.Connection, a: dict, source_version: str, source_ref: str) -> None:
    sid = "ses"
    con.execute(
        "INSERT OR REPLACE INTO ses_entry VALUES (?,?,?,?,?,?,?,?,?)",
        (a["etym_id"], a["headword"], a["homonym"], a["definition_fi"], a["article_url"],
         a["last_updated"], sid, source_version, source_ref))
    con.execute("DELETE FROM ses_section WHERE etym_id=?", (a["etym_id"],))
    for s in a["sections"]:
        con.execute(
            "INSERT INTO ses_section(etym_id, part, part_title, headword, attestation_json, levikki,"
            " gloss_de, gloss_other_json, derivations_json, cognates_json, loans_json, comments_json,"
            " notes_json, references_json, lahdeviite, html_clean, source_id, source_version, source_ref)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (a["etym_id"], s["part"], s["part_title"], s["headword"],
             json.dumps(s["attestation"], ensure_ascii=False), s["levikki"], s["gloss_de"],
             json.dumps(s["gloss_other"], ensure_ascii=False),
             json.dumps(s["derivations"], ensure_ascii=False),
             json.dumps(s["cognates"], ensure_ascii=False), json.dumps(s["loans"], ensure_ascii=False),
             json.dumps(s["comments"], ensure_ascii=False), json.dumps(s["notes"], ensure_ascii=False),
             json.dumps(s["references"], ensure_ascii=False), s["lahdeviite"], s["html_clean"],
             sid, source_version, source_ref))
    for (ab, kind, title), n in a["abbreviations"].items():
        con.execute(
            "INSERT INTO ses_abbreviation VALUES (?,?,?,?) ON CONFLICT(abbr, kind, title)"
            " DO UPDATE SET count = count + excluded.count", (ab, kind, title, n))


def parse_dir(con: sqlite3.Connection, article_dir: Path, source_version: str) -> dict:
    stats: Counter = Counter()
    for f in sorted(article_dir.glob("*.html")):
        try:
            a = parse_article(f.read_text(encoding="utf-8"))
        except ValueError:
            stats["failed"] += 1
            continue
        write_article(con, a, source_version, f"ses/articles/{f.name}")
        stats["articles"] += 1
        stats["with_gloss_de"] += any(s["gloss_de"] for s in a["sections"])
    con.commit()
    return dict(stats)
