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

# Usage / grammar notes shown next to senses (not register)
USAGE = {
    "transitive": "transitiv", "intransitive": "intransitiv", "ambitransitive": "transitiv/intransitiv",
    "impersonal": "unpersönlich", "in-plural": "im Plural", "plural-normally": "meist im Plural",
    "plural-only": "nur Plural", "in-compounds": "in Zusammensetzungen", "literally": "wörtlich",
    "broadly": "im weiteren Sinne", "specifically": "im engeren Sinne", "especially": "besonders",
    "usually": "meist", "often": "oft", "sometimes": "manchmal", "uncountable": "unzählbar",
    "countable": "zählbar", "with-partitive": "mit Partitiv", "with-genitive": "mit Genitiv",
    "with-adessive": "mit Adessiv", "with-elative": "mit Elativ", "with-illative": "mit Illativ",
    "with-inessive": "mit Inessiv", "with-ablative": "mit Ablativ", "with-allative": "mit Allativ",
    "with-translative": "mit Translativ", "with-essive": "mit Essiv", "with-infinitive": "mit Infinitiv",
    "misspelling": "Falschschreibung", "initialism": "Initialwort", "acronym": "Akronym",
    "contraction": "Kontraktion", "clipping": "Kurzwort", "collective": "Kollektivum",
    "onomatopoeic": "lautmalerisch", "frequentative": "frequentativ", "indeclinable": "undeklinierbar",
    "not-comparable": "nicht steigerbar", "attributive": "attributiv", "ellipsis": "Ellipse",
    "alternative": "Nebenform", "Finland": "Finnland", "Sweden": "Schweden",
}

# Tags that are structural/internal and never shown (not reported as unmapped)
IGNORED = {
    "table-tags", "inflection-template", "class", "canonical", "romanization",
    "error-unknown-tag", "no-gloss", "form-of", "alt-of", "multiword-construction",
    "auxiliary", "connegative", "noun-from-verb", "includes-article",
    "error-lua-exec", "morpheme", "possibly", "front-vowel", "back-vowel",
}


def label(tag: str) -> str | None:
    return REGISTER.get(tag) or USAGE.get(tag) or GRAMMAR.get(tag)


def is_register(tag: str) -> bool:
    return tag in REGISTER


# Apple HIG system colour per register label (semantic, see static/base.css --c-* tokens)
REGISTER_COLOR = {
    "colloquial": "orange", "informal": "orange", "familiar": "orange",
    "slang": "pink", "Internet": "pink",
    "dated": "brown", "archaic": "brown", "obsolete": "brown", "historical": "brown",
    "pejorative": "red", "derogatory": "red", "offensive": "red", "vulgar": "red",
    "formal": "indigo", "literary": "indigo", "poetic": "indigo",
    "dialectal": "teal", "regional": "teal",
    "technical": "cyan", "jargon": "cyan", "neologism": "cyan",
    "humorous": "yellow", "ironic": "yellow", "sarcastic": "yellow",
    "childish": "mint", "endearing": "mint", "affectionate": "mint",
    "euphemistic": "purple", "figuratively": "purple", "idiomatic": "purple",
    "rare": "gray", "uncommon": "gray", "nonstandard": "gray", "proscribed": "gray", "abbreviation": "gray",
}
