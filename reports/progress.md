# Fortschritt

## Phase 0 – Einrichten & Lizenzen: abgeschlossen (2026-12-13)
- Projektstruktur, `pyproject.toml`, `config.yaml`, `.gitignore`, Git (`main`).
- Lizenzen verifiziert → `docs/LICENSES.md`; kein H1-Problem.
- Lizenzregeln + Namensnennungstexte in `config.yaml`; `src/sanasilta/licensing.py` + Tests (grün).
- `uv run sanasilta license-info [--exclude-source apertium]` → GPL-3.0 bzw. CC-BY-SA-4.0.

## Kotus
- Datei vom Nutzer abgelegt (2026-12-13): `data/raw/kotus/nykysuomensanalista2024.txt`,
  SHA-256 `bfa3d6a6…` (in `config.yaml` gepinnt).

## Phase 1 – Abrufen: abgeschlossen (2026-12-13)
- Alle Quellen geladen und im Manifest (SHA-256): enwikt (fi+en), dewikt, fiwikt, fiwikt_dump, wikidata,
  kotus (manuell), apertium.

## Phase 2 – Einlesen: abgeschlossen (2026-12-13)
- enwikt 181 121 Lemmata / 216 299 Bedeutungen / 30,9 Mio. Formen; dewikt 17 792 Paare;
  fiwikt (DBnary) 16 873, fiwikt_dump 16 708 dt. Übersetzungen; wikidata 2 964 Lexeme, 25 589 Formen,
  nur 8 dt. Übersetzungen; kotus 104 743 Wörter; apertium 19 937 Paare.
- Tags: Register + Gebrauchsangaben (transitiv, mit Partitiv …) auf Deutsch; `reports/unmapped_tags.md`.

## Phase 3 – Zusammenführen: abgeschlossen (2026-12-13)
- `sanasilta merge`: direkte Paare + Pivot (72 896 englische Tabellen), Konfidenz aus Belegen
  (`translations.confidence`, neu berechenbar bei `--exclude-source`), Overrides, Kotus-Zuordnung.
- 158 277 Paare, 56 005 angezeigt; 37 368 Lemmata mit Übersetzung (20,6 % aller Lemmata,
  Anteil an den häufigsten 5 000 folgt in Phase 6); 1 536 Lemmata erst durch fi.wiktionary.
- Bericht: `reports/provenance_2026-12-13.md`.

## Ergänzungen 2026-12-13 (Branch `feat/fiwikt-sources`, nach `main` zusammengeführt)
- fi.wiktionary: DBnary = Hauptweg (Gegenprobe: 96,2 % Übereinstimmung, 3,3 % Verlust, Grundlage 12 Tage alt),
  Registerangaben aus dem eigenen Dump-Parser. Bericht `reports/fiwikt_crosscheck_2026-12-13.md`.
- Kotus: CC BY 4.0 geklärt (beide Ausgaben); LGPL-Übergangsregel schaltbar.
- SES: CC BY 4.0, aber kein erlaubter Massenzugang (Cloudflare) → Quelle aus, Parser fertig.
  Wartet auf Export/Freigabe durch Kotus.
- Kielitoimiston sanakirja: nur Link (config `external_links.kielitoimisto`); URL-Format von Hand prüfen.

## Nächster Schritt
- Phase 4: Formenindex (core), Stichprobe 3000, Render + ZIM-Bau (beide Ausgaben), drei Designvorschläge
  → Haltepunkt H2.
