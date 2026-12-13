# Fortschritt

## Phase 0 – Einrichten & Lizenzen: abgeschlossen (2026-12-13)
- Projektstruktur, `pyproject.toml`, `config.yaml`, `.gitignore`, Git (`main`).
- Lizenzen verifiziert → `docs/LICENSES.md`; kein H1-Problem.
- Lizenzregeln + Namensnennungstexte in `config.yaml`; `src/sanasilta/licensing.py` + Tests (grün).
- `uv run sanasilta license-info [--exclude-source apertium]` → GPL-3.0 bzw. CC-BY-SA-4.0.

## Kotus
- Datei vom Nutzer abgelegt (2026-12-13): `data/raw/kotus/nykysuomensanalista2024.txt`,
  SHA-256 `bfa3d6a6…` (in `config.yaml` gepinnt).

## Phase 1 – Abrufen: läuft noch (Stand 2026-12-13 19:18)
- `sanasilta fetch` implementiert (fortsetzbar über `.part`, SHA-256, Manifest merge-sicher).
- Fertig: enwikt (fi + en), fiwikt (DBnary), fiwikt_dump, kotus (manuell). Läuft: dewikt, danach
  apertium; wikidata (~40 min). Bei Abbruch: `uv run sanasilta fetch` erneut – setzt fort.
  Danach `uv run sanasilta fetch` einmal ohne Filter laufen lassen (ergänzt fehlende Manifest-Einträge).

## Phase 2 – Einlesen: teilweise
- Fertig eingelesen: enwikt (181 121 Lemmata, 216 299 Bedeutungen, 30,9 Mio. Formen – Umfang wird
  in Phase 5 über forms.level begrenzt), fiwikt (DBnary), fiwikt_dump, kotus (104 743 Wörter).
- Offen: dewikt-Parser (schreiben), apertium (Parser fertig, Datei fehlt noch), wikidata (Parser fertig,
  Datei fehlt noch). Danach `reports/unmapped_tags.md` prüfen, häufige Register-Tags ergänzen.

## Ergänzungen 2026-12-13 (Branch `feat/fiwikt-sources`, nach `main` zusammengeführt)
- fi.wiktionary: DBnary = Hauptweg (Gegenprobe: 96,2 % Übereinstimmung, 3,3 % Verlust, Grundlage 12 Tage alt),
  Registerangaben aus dem eigenen Dump-Parser. Bericht `reports/fiwikt_crosscheck_2026-12-13.md`.
- Kotus: CC BY 4.0 geklärt (beide Ausgaben); LGPL-Übergangsregel schaltbar.
- SES: CC BY 4.0, aber kein erlaubter Massenzugang (Cloudflare) → Quelle aus, Parser fertig.
  Wartet auf Export/Freigabe durch Kotus.
- Kielitoimiston sanakirja: nur Link (config `external_links.kielitoimisto`); URL-Format von Hand prüfen.

## Nächster Schritt
- dewikt-Parser, dann apertium/wikidata einlesen, dann Phase 3 (`merge`: direkte Paare inkl. fiwikt/
  wikidata als Quellfamilien, Pivot, Konfidenz, Herkunftsbericht mit „erstmals übersetzt durch …“).
