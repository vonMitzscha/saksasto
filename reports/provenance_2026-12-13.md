# Herkunftsbericht 2026-12-13

Erzeugt von `sanasilta merge`. Alle Zahlen aus `data/work/sanasilta.sqlite`.
Anzeigeschwelle Konfidenz: 0.5.

## Überblick

- Lemmata (enwikt): **181121**
- Lemmata mit ≥ 1 angezeigter deutscher Übersetzung: **37381** (20.6%)
- Übersetzungspaare gesamt: 158137, davon angezeigt: 56027

## Beitrag je Quelle

| Quelle | Paare mit Beleg | angezeigte Paare mit Beleg | Lemmata (angezeigt) | angezeigt **nur** aus dieser Quelle | Lemmata verlieren letzte Übersetzung ohne diese Quelle |
|---|---:|---:|---:|---:|---:|
| `enwikt` | 146874 | 45011 | 32545 | 25955 | 16633 |
| `dewikt` | 13868 | 13744 | 12236 | 2300 | 2795 |
| `fiwikt` | 15086 | 15062 | 11299 | 118 | 82 |
| `fiwikt_dump` | 15209 | 15180 | 11161 | 207 | 24 |
| `wikidata` | 8 | 8 | 8 | 2 | 1 |
| `kotus` | 0 | 0 | 0 | 0 | 0 |
| `apertium` | 16716 | 16152 | 11126 | 4249 | 1987 |

## Herkunftsart der angezeigten Paare (bestes `origin`)

| origin | Paare |
|---|---:|
| `enwikt_pivot` | 25955 |
| `dewikt_direct` | 13744 |
| `fiwikt_direct` | 9447 |
| `apertium_direct` | 6878 |
| `wikidata_direct` | 3 |

## Neue Quellen (fi.wiktionary, Wikidata)

- Lemmata, die **erst** durch fiwikt/fiwikt_dump/wikidata eine angezeigte deutsche Übersetzung bekommen: **1537**
- Angezeigte Paare mit fiwikt-Beleg: 30242 (Quellfamilie, nicht doppelt gezählt in der Konfidenz); mit wikidata-Beleg: 8

## Beugungstyp

- Lemmata mit Kotus-Typ (Kotus-Liste): 47028 (26.0%)
- Lemmata mit Klasse aus enwikt: 116209 (64.2%)

## Ausgaben

- **gpl** – Lizenz GPL-3.0; Quellen: enwikt, dewikt, fiwikt, fiwikt_dump, wikidata, kotus, apertium
- **ccbysa** – Lizenz CC-BY-SA-4.0; Quellen: enwikt, dewikt, fiwikt, fiwikt_dump, wikidata, kotus
- Der CC-BY-SA-Ausgabe fehlen gegenüber GPL: Apertium-Paare (angezeigt nur aus Apertium: 4249; Lemmata ohne letzte Übersetzung: 1987)

## Zusammenführung (Zähler, keine stillen Verluste)

| Zähler | Wert |
|---|---:|
| dbnary_glued_terms_dropped | 212 |
| direct_no_lemma | 6100 |
| direct_ok | 63906 |
| direct_pos_mismatch | 1083 |
| direct_pos_unknown | 17 |
| pairs | 158137 |
| pairs_shown | 56027 |
| pivot_no_lemma | 19419 |
| pivot_ok | 85416 |
| pivot_pos_mismatch | 3177 |
| pivot_sense_linked | 66513 |
| pivot_sense_unlinked | 22080 |
| qualifier_split | 742 |
| unmatched_apertium | 1610 |
| unmatched_dewikt | 2381 |
| unmatched_fiwikt | 1068 |
| unmatched_fiwikt_dump | 1041 |
