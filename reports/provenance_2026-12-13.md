# Herkunftsbericht 2026-12-13

Erzeugt von `saksasto merge`. Alle Zahlen aus `data/work/saksasto.sqlite`.
Anzeigeschwelle Konfidenz: 0.5.

## Überblick

- Lemmata (enwikt): **181121**
- Lemmata mit ≥ 1 angezeigter deutscher Übersetzung: **35856** (19.8%)
- Übersetzungspaare gesamt: 158183, davon angezeigt: 51568

## Beitrag je Quelle

| Quelle | Paare mit Beleg | angezeigte Paare mit Beleg | Lemmata (angezeigt) | angezeigt **nur** aus dieser Quelle | Lemmata verlieren letzte Übersetzung ohne diese Quelle |
|---|---:|---:|---:|---:|---:|
| `enwikt` | 146874 | 44699 | 32431 | 25937 | 18461 |
| `dewikt` | 13868 | 13743 | 12236 | 2301 | 2923 |
| `fiwikt` | 15081 | 15052 | 11291 | 174 | 92 |
| `fiwikt_dump` | 15306 | 15270 | 11278 | 269 | 52 |
| `wikidata` | 8 | 8 | 8 | 2 | 1 |
| `kotus` | 0 | 0 | 0 | 0 | 0 |
| `compound_enwikt` | 0 | 0 | 0 | 0 | 0 |
| `omorfi` | 0 | 0 | 0 | 0 | 0 |
| `apertium` | 16647 | 11574 | 8892 | 0 | 434 |

## Herkunftsart der angezeigten Paare (bestes `origin`)

| origin | Paare |
|---|---:|
| `enwikt_pivot` | 25937 |
| `dewikt_direct` | 13743 |
| `fiwikt_direct` | 9565 |
| `apertium_direct` | 2320 |
| `wikidata_direct` | 3 |

## Neue Quellen (fi.wiktionary, Wikidata)

- Lemmata, die **erst** durch fiwikt/fiwikt_dump/wikidata eine angezeigte deutsche Übersetzung bekommen: **2318**
- Angezeigte Paare mit fiwikt-Beleg: 30322 (Quellfamilie, nicht doppelt gezählt in der Konfidenz); mit wikidata-Beleg: 8

## Beugungstyp

- Lemmata mit Kotus-Typ (Kotus-Liste): 47028 (26.0%)
- Lemmata mit Klasse aus enwikt: 116209 (64.2%)

## Ausgaben

- **gpl** – Lizenz GPL-3.0; Quellen: enwikt, dewikt, fiwikt, fiwikt_dump, wikidata, kotus, compound_enwikt, omorfi, apertium
- **ccbysa** – Lizenz CC-BY-SA-4.0; Quellen: enwikt, dewikt, fiwikt, fiwikt_dump, wikidata, kotus, compound_enwikt; automatisch ausgeschlossen: omorfi
- Der CC-BY-SA-Ausgabe fehlen gegenüber GPL: Apertium-Paare (angezeigt nur aus Apertium: 0; Lemmata ohne letzte Übersetzung: 434)

## Zusammenführung (Zähler, keine stillen Verluste)

| Zähler | Wert |
|---|---:|
| dbnary_fragment_dropped | 101 |
| dbnary_glued_terms_dropped | 117 |
| direct_no_lemma | 6155 |
| direct_ok | 63934 |
| direct_pos_mismatch | 1081 |
| direct_pos_unknown | 17 |
| override_remove_hits | 1 |
| pairs | 158183 |
| pairs_shown | 51568 |
| pivot_no_lemma | 19419 |
| pivot_ok | 85416 |
| pivot_pos_mismatch | 3177 |
| pivot_sense_linked | 66513 |
| pivot_sense_unlinked | 22080 |
| qualifier_split | 742 |
| unmatched_apertium | 1590 |
| unmatched_dewikt | 2381 |
| unmatched_fiwikt | 1067 |
| unmatched_fiwikt_dump | 1117 |
