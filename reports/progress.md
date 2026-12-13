# Fortschritt

## Phase 0 – Einrichten & Lizenzen: abgeschlossen (2026-12-13)
- Projektstruktur, `pyproject.toml`, `config.yaml`, `.gitignore`, Git (`main`).
- Lizenzen verifiziert → `docs/LICENSES.md`; kein H1-Problem.
- Lizenzregeln + Namensnennungstexte in `config.yaml`; `src/sanasilta/licensing.py` + Tests (grün).
- `uv run sanasilta license-info [--exclude-source apertium]` → GPL-3.0 bzw. CC-BY-SA-4.0.

## Kotus
- Datei vom Nutzer abgelegt (2026-12-13): `data/raw/kotus/nykysuomensanalista2024.txt`,
  SHA-256 `bfa3d6a6…` (in `config.yaml` gepinnt).

## Phase 1 – Abrufen: läuft (2026-12-13)
- `sanasilta fetch` implementiert (fortsetzbar über `.part`, SHA-256, Manifest merge-sicher).
- Downloads gestartet: enwikt (fi + en), dewikt, apertium; separat fiwikt (DBnary), fiwikt_dump, wikidata.
- Bei Abbruch: einfach `uv run sanasilta fetch` erneut – setzt fort.

## Ergänzung fi.wiktionary (Branch `feat/fiwikt-sources`) – in Arbeit
- Erledigt: Quellen + Lizenzen, SPARQL-Abfragen, DBnary-Auswertung (läuft auf echten Daten),
  Dump-Parser, Wikidata-Parser, Gegenprobe-Modul, Tests (Fixtures), Golden-Fälle, Doku.
- DBnary-Kennzahlen: 172 166 Einträge, 133 347 Bedeutungen, 16 873 dt. Übersetzungen (12 150 Wörter).
- Offen: Dump-Parser auf echten Daten + Gegenprobe (wartet auf Download), Wikidata (wartet auf
  Download), Merge in Phase 3 (Konfidenz, Quellfamilie fiwikt), Herkunftsbericht, Merge nach `main`.

## Nächster Schritt
- Nach Abschluss der Downloads: Phase 2 (`parse` für enwikt, dewikt, kotus, apertium).
