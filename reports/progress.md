# Fortschritt

## Phase 0 – Einrichten & Lizenzen: abgeschlossen (2026-12-13)
- Projektstruktur, `pyproject.toml`, `config.yaml`, `.gitignore`, Git (`main`).
- Lizenzen verifiziert → `docs/LICENSES.md`; kein H1-Problem.
- Lizenzregeln + Namensnennungstexte in `config.yaml`; `src/saksasto/licensing.py` + Tests (grün).
- `uv run saksasto license-info [--exclude-source apertium]` → GPL-3.0 bzw. CC-BY-SA-4.0.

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
- `saksasto merge`: direkte Paare + Pivot (72 896 englische Tabellen), Konfidenz aus Belegen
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

## Formenindex verbreitert (2026-12-13): umgesetzt, siehe DECISIONS.md; Größenmessung core/all im Vollbau
## (ursprünglicher Auftrag)
1. Formquelle je Datensatz: `enwikt`, `compound_enwikt` (abgeleitet), `omorfi`/`voikko` (generiert);
   Herkunft + `--exclude-source` wie bei allen Quellen.
2. Komposita ohne Tabelle: letztes Glied (Wiktionary-Bestandteile, sonst längstes bekanntes Lemma am
   Wortende mit Fugenprüfung) → Formen übernehmen, Vorderteil voranstellen; unsichere Zerlegungen zählen,
   nicht verwenden.
3. Generator (Omorfi GPL-3.0-only oder Voikko GPL-3.0-or-later) nach Installierbarkeit/Qualität wählen,
   DECISIONS.md; nur Lemmata mit Wortart; Generatorformen nur GPL-Ausgabe (Lizenzregel, CC-BY-SA schließt
   automatisch aus).
4. Gegenprobe 2 000 Lemmata mit Tabelle → `reports/forms_crosscheck_<datum>.md`; Wiktionary gilt;
   < 95 % Übereinstimmung → Generator nur für Kernformen.
5. `forms.level` core (Standard) / all (nur wenn ZIM < 1 GB): Größe + Weiterleitungen für beide messen.
6. Auswahlseiten bleiben; Herkunftsbericht: zusätzliche suchbare Formen je Formquelle (gesamt / nur GPL).

## Phase 4 – Probelauf + Design: abgeschlossen (2026-12-13)
- H2: Design A gewählt (Apple HIG), Nutzerwünsche umgesetzt, unslop-Feinschliff; Name saksasto.
- Probe-ZIM beider Ausgaben (3 000 Lemmata) gebaut, zimcheck Pass.

## Phase 6 – Prüfungen: implementiert (`saksasto check`), Probelauf grün
## Phase 7 – Nachkontrolle: abgeschlossen (2 Runden), reports/review_2026-12-13.md; Upstream-Issue apertium-fin-deu#3
## Phase 8 – Release: abgeschlossen (2026-12-13), Tag v2026.12 @ 30d22cf
- dist/: saksasto_fi-de_gpl_2026-12.zim (315,8 MB), saksasto_fi-de_ccbysa_2026-12.zim (315,4 MB),
  saksasto_source_2026-12.tar.zst (110,4 MB), RELEASE_NOTES.md, SHA256SUMS. Alle Prüfungen grün.
- Offen/optional: StarDict-Ausgabe; URL für das Quellpaket in config.yaml (project.source_package_url);
  SES-Links (data/ses_links.yaml) von Hand.
## Phase 5 – Vollbau: Messläufe (gestartet 2026-12-13 ~20:40)
- Kette im Hintergrund, Log `reports/fullbuild_log.txt`: GPL core → CC BY-SA core → GPL all (Größenmessung).
- Bei Abbruch: einzeln neu starten mit `uv run saksasto build [--exclude-source apertium] [--forms-level all]`.

## Nächster Schritt
- Phase 4: Formenindex (core), Stichprobe 3000, Render + ZIM-Bau (beide Ausgaben), drei Designvorschläge
  → Haltepunkt H2.

## 2026-12-13 22:34 – Release v2026.12.1 @ f75b46a (aktueller Stand)
- Enthält: Icon „s“, Konjugation nach Modus (Redfox-Gliederung), einheitliche Marken (WebKit), Hover nur am Wort,
  Startseite im DWDS-Stil (Sitzung saksasto-33, Commits bace55a/f75b46a).
- dist/: saksasto_fi-de_gpl_2026-12.zim (317,0 MB), saksasto_fi-de_ccbysa_2026-12.zim (316,6 MB),
  saksasto_source_2026-12.tar.zst (112,8 MB), RELEASE_NOTES.md, SHA256SUMS. Alle Prüfungen grün.
- Hinweis: v2026.12 ist durch v2026.12.1 ersetzt (die v2026.12-Dateien in dist/ wurden überschrieben).
- Zwei parallele Sitzungen auf einem Arbeitsverzeichnis haben sich Builds gegenseitig zerstört → künftig nur
  eine Sitzung baut.

## 2026-12-14 – GitHub: Repo, Releases, Produktseite, Quartals-Aktualisierung
- Neu: `saksasto all` (war Platzhalter), `update-sources`, `fetch --refresh`, `site`; harte
  Regressionsgrenzen; Workflows `update.yml` (Quartal, Freigabe über Environment `release`),
  `pages.yml`, `upstream.yml` (monatlich). Siehe DECISIONS.md 2026-12-14.

## 2026-12-15 – Probelauf Quartals-Workflow (GitHub Actions, dry_run): erfolgreich
- Lauf https://github.com/vonMitzscha/saksasto/actions/runs/49360653695, Standard-Runner ubuntu-latest.
- Dauer gesamt 52 Min.: Einrichten 1,5 Min., Quellen ermitteln + laden 3 Min., Vollbau + Prüfungen 40 Min.,
  Release-Dateien 7 Min. (Grenze 6 h – reichlich Reserve). Speicher reicht nach dem Freiräumen.
- Keine neueren datierten Quellstände; Ergebnis identisch mit v2026.12.1 (177 921 Stichwörter,
  4 283 955 / 4 281 458 Weiterleitungen, 317,0 / 316,6 MB, Top-5000 mit Übersetzung 98,2 / 98,1 %),
  zimcheck Pass, alle Prüfungen bestanden → Build reproduzierbar.
- Nächster automatischer Lauf: 12. 1. 2027 (mit Freigabe-Issue und E-Mail).
