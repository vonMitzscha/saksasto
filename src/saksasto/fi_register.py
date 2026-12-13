"""Finnish register/style labels (fi.wiktionary) -> canonical English tags (as used by Wiktextract).

The German display names are applied later from the common tag mapping.
"""

import re

FI_REGISTER_TAGS: dict[str, str] = {
    "arkikieltä": "colloquial",
    "arkikielinen": "colloquial",
    "arkinen": "colloquial",
    "puhekieltä": "colloquial",
    "arkikieli": "colloquial",
    "puhekieli": "colloquial",
    "puhekielinen": "colloquial",
    "slangia": "slang",
    "slangi": "slang",
    "huumeslangia": "slang",
    "nuorisoslangia": "slang",
    "vanhahtava": "dated",
    "vanhahtavaa": "dated",
    "vanhentunut": "archaic",
    "vanhentunutta": "archaic",
    "vanha": "archaic",
    "arkaismi": "archaic",
    "vanh.": "archaic",
    "halventava": "pejorative",
    "halventavaa": "pejorative",
    "loukkaava": "offensive",
    "alatyyliä": "vulgar",
    "alatyylinen": "vulgar",
    "karkea": "vulgar",
    "murteellinen": "dialectal",
    "murteellista": "dialectal",
    "murre": "dialectal",
    "kirjakieltä": "literary",
    "kirjakielinen": "literary",
    "ylätyyliä": "formal",
    "juhlava": "formal",
    "virallinen": "formal",
    "harvinainen": "rare",
    "harvinaista": "rare",
    "leikillinen": "humorous",
    "leikillisesti": "humorous",
    "leikkimielinen": "humorous",
    "runollinen": "poetic",
    "lastenkieltä": "childish",
    "kuvaannollisesti": "figuratively",
    "kuvaannollinen": "figuratively",
}

_LEADING_PAREN = re.compile(r"^\s*\(([^()]{1,80})\)\s*")
_LINK = re.compile(r"#\{([^|{}]*)\|([^{}]*)\}#")


def clean_dbnary_text(text: str) -> str:
    """Replace DBnary link markup #{target|label}# with the label."""
    return _LINK.sub(lambda m: m.group(2), text).strip()


def split_labels(raw: str) -> list[str]:
    return [p.strip().lower() for p in re.split(r"[,;/]| ja | tai ", raw) if p.strip()]


def map_labels(labels: list[str]) -> tuple[list[str], list[str]]:
    """Return (mapped tags, unmapped raw labels)."""
    tags, unmapped = [], []
    for lab in labels:
        tag = FI_REGISTER_TAGS.get(lab)
        if tag:
            if tag not in tags:
                tags.append(tag)
        else:
            unmapped.append(lab)
    return tags, unmapped


def extract_leading_labels(definition: str) -> tuple[list[str], str]:
    """'(arkikieltä) työpaikka' -> (['arkikieltä'], 'työpaikka')."""
    m = _LEADING_PAREN.match(definition)
    if not m:
        return [], definition
    return split_labels(m.group(1)), definition[m.end():]


GENDER_TEMPLATES = {"m": "m", "f": "f", "n": "n", "mf": "m/f", "c": "c", "p": "pl", "mon": "pl"}


def gender_from_usage(usage: str | None) -> str | None:
    """'{{f}}' -> 'f'; 'suku=n' -> 'n'."""
    if not usage:
        return None
    m = re.search(r"\{\{\s*([a-z]+)\s*\}\}", usage)
    if m and m.group(1) in GENDER_TEMPLATES:
        return GENDER_TEMPLATES[m.group(1)]
    m = re.search(r"suku\s*=\s*([a-z]+)", usage)
    if m:
        return GENDER_TEMPLATES.get(m.group(1), m.group(1))
    return None
