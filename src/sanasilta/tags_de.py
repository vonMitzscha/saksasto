"""Wiktextract tags -> German display labels. Only tags with a display meaning are listed;
everything else is counted and reported in reports/unmapped_tags.md."""

# Register / style / usage (shown next to senses)
REGISTER = {
    "colloquial": "umgangssprachlich", "informal": "umgangssprachlich",
    "dated": "veraltend", "archaic": "veraltet", "obsolete": "veraltet",
    "historical": "historisch",
    "pejorative": "abwertend", "derogatory": "abwertend", "offensive": "beleidigend",
    "slang": "Slang", "vulgar": "vulgär", "dialectal": "mundartlich",
    "formal": "gehoben", "literary": "literarisch", "poetic": "dichterisch",
    "rare": "selten", "humorous": "scherzhaft", "childish": "Kindersprache",
    "euphemistic": "verhüllend", "figuratively": "übertragen", "idiomatic": "idiomatisch",
    "nonstandard": "nicht standardsprachlich", "proscribed": "nicht empfohlen",
    "endearing": "Kosewort", "ironic": "ironisch", "neologism": "Neologismus",
    "technical": "fachsprachlich", "jargon": "Jargon", "regional": "regional",
    "Internet": "Internetsprache", "abbreviation": "Abkürzung", "uncommon": "wenig gebräuchlich",
    "affectionate": "liebevoll", "familiar": "vertraulich", "sarcastic": "sarkastisch",
}

# Grammar tags (used in inflection tables / form labels)
GRAMMAR = {
    "nominative": "Nominativ", "genitive": "Genitiv", "partitive": "Partitiv",
    "accusative": "Akkusativ", "inessive": "Inessiv", "elative": "Elativ",
    "illative": "Illativ", "adessive": "Adessiv", "ablative": "Ablativ",
    "allative": "Allativ", "essive": "Essiv", "translative": "Translativ",
    "instructive": "Instruktiv", "abessive": "Abessiv", "comitative": "Komitativ",
    "singular": "Singular", "plural": "Plural",
    "present": "Präsens", "past": "Imperfekt", "perfect": "Perfekt", "pluperfect": "Plusquamperfekt",
    "indicative": "Indikativ", "conditional": "Konditional", "imperative": "Imperativ",
    "potential": "Potential", "active": "Aktiv", "passive": "Passiv",
    "first-person": "1. Person", "second-person": "2. Person", "third-person": "3. Person",
    "negative": "verneint", "infinitive": "Infinitiv", "participle": "Partizip",
    "agent": "Agens", "possessive": "Possessiv", "comparative": "Komparativ",
    "superlative": "Superlativ",
}

# Tags that are structural/internal and never shown (not reported as unmapped)
IGNORED = {
    "table-tags", "inflection-template", "class", "canonical", "romanization",
    "error-unknown-tag", "no-gloss", "form-of", "alt-of", "multiword-construction",
    "auxiliary", "connegative", "noun-from-verb", "includes-article",
}


def label(tag: str) -> str | None:
    return REGISTER.get(tag) or GRAMMAR.get(tag)


def is_register(tag: str) -> bool:
    return tag in REGISTER
