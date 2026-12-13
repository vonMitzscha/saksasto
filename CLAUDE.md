# CLAUDE.md – Projekt „Sanasilta“ (Finnisch → Deutsch, offline als ZIM)

Diese Datei steuert Claude Code in diesem Repository. Lies sie vollständig, bevor du etwas tust,
und halte dich an die Phasen, Regeln und Haltepunkte unten.

## Ziel

Eine **frei weitergebbare** ZIM-Datei (für Kiwix auf Android/iOS/Desktop), die als
Finnisch-Deutsch-Lernwörterbuch funktioniert:

- Pro finnischer Grundform eine Seite mit: deutschen Entsprechungen, Bedeutungen mit
  Stil-/Registerangaben (umgangssprachlich, veraltet, abwertend …), Beispielen, Beugungstabelle
  (Deklination/Konjugation), Kotus-Beugungstyp + Stufenwechsel, Etymologie, Quellenlink.
- Jede gebeugte Form ist suchbar und führt zur Grundform (`talossa` → *talo*, `menin` → *mennä*).
  Mehrdeutige Formen (`kuusi`, `voi`, `kuin` …) führen auf eine Auswahlseite, nicht auf ein
  willkürliches Ziel.
- Optional zusätzlich eine StarDict-Ausgabe aus derselben Datenbank (für Wörterbuch-Apps).

Nebenziel: alles reproduzierbar mit **einem Befehl** (`sanasilta all`) neu bauen können.

## Arbeitsweise (wichtig)

- **Arbeite autonom.** Der Nutzer will nur beim **Design** mitreden (Haltepunkt H2). Alles andere
  entscheidest du selbst, dokumentierst die Entscheidung in `docs/DECISIONS.md` (Datum, Entscheidung,
  Begründung, Alternativen) und machst weiter.
- Echte Haltepunkte (nur diese, sonst nicht anhalten):
  - **H1 – Lizenzproblem:** Wenn eine Quelle nicht weitergabefähig oder mit GPL-3.0 bzw.
    CC BY-SA 4.0 unvereinbar ist, Quelle weglassen, begründen und kurz melden. Nur anhalten, wenn dadurch das Projektziel
    nicht mehr erreichbar wäre.
  - **H2 – Design:** nach dem Probelauf (siehe Phase 4). Hier auf die Wahl des Nutzers warten.
  - **H3 – Release:** vor dem finalen Vollbau kurze Zusammenfassung + Kennzahlen zeigen, dann bauen
    (nicht auf Antwort warten, außer etwas ist auffällig schlecht).
- Kommuniziere mit dem Nutzer auf **Deutsch**. Code, Bezeichner, Commit-Messages auf Englisch.
- Langlaufende Schritte (Downloads, Vollbau) im Hintergrund/mit Fortschrittsanzeige starten und
  Zwischenstände in `reports/progress.md` festhalten, damit ein Neustart der Sitzung weitermachen kann.
- Wenn du eine Sitzung neu beginnst: zuerst `reports/progress.md` und `docs/DECISIONS.md` lesen.

### Ablageort: alles im Projektordner

- **Alle Dateien, die zum Projekt gehören, liegen im Projektordner** (dem Ordner dieser
  `CLAUDE.md`): Code, Konfiguration, Daten, Zwischenstände, Berichte, Pläne, Notizen,
  Designentwürfe, Screenshots, Skripte, Ausgaben.
- **Nichts Projektbezogenes in ein Claude-Verzeichnis** – weder in `~/.claude/` noch in einen
  `.claude/`-Ordner im Projekt (Ausnahme nur für reine Claude-Code-Einstellungen, falls technisch
  nötig). Pläne, Aufgabenlisten und Arbeitsnotizen gehören nach `docs/` bzw.
  `reports/progress.md`, nicht in Claude-eigene Speicher oder Memory-Dateien.
- Auch keine dauerhaften Dateien in `/tmp`, im Home-Verzeichnis oder in globalen Caches:
  - Python-Umgebung: `.venv/` im Projekt (Standard bei `uv`).
  - Caches im Projekt: `.cache/` (z. B. `PLAYWRIGHT_BROWSERS_PATH=.cache/ms-playwright`,
    `UV_CACHE_DIR` darf global bleiben, da es nur Pakete enthält).
  - Temporäre Dateien: `data/tmp/` (in `.gitignore`), am Ende eines Laufs aufräumen.
- Pfade im Code immer relativ zum Projektordner auflösen (z. B. über eine Konstante
  `PROJECT_ROOT`), nie fest kodierte absolute Pfade.

### Versionierung mit Git

- Gleich in Phase 0: `git init` (Branch `main`), sinnvolle `.gitignore`
  (`.venv/`, `.cache/`, `data/raw/`, `data/work/`, `data/tmp/`, `dist/`, `.env`, `__pycache__/`).
- **Versioniert** werden: Code, `config.yaml`, `pyproject.toml`, `uv.lock`, Vorlagen, CSS,
  Tests, `docs/` (inkl. Designvorschläge), `reports/` (Textberichte; große Dateien nicht),
  `data/raw/MANIFEST.json` und `data/overrides.yaml`. **Nicht** versioniert: Rohdaten,
  Datenbanken, ZIM-/StarDict-Dateien (sie sind über Manifest + Code reproduzierbar).
- Kleine, thematische Commits mit aussagekräftiger Nachricht auf Englisch
  (z. B. `feat(merge): add apertium direct pairs with provenance`), mindestens ein Commit nach
  jeder abgeschlossenen Phase und vor jedem Vollbau. Nicht mit fehlschlagenden Tests committen.
- Größere Umbauten oder Experimente (z. B. neue Konfidenzformel) auf einem eigenen Branch,
  nach grünen Tests in `main` zusammenführen.
- Jede veröffentlichte Ausgabe bekommt ein **Tag** (`v<JJJJ.MM>` bzw. `v<JJJJ.MM>.<n>`); der
  Commit-Hash wird in die ZIM-Metadaten (`Description`/Lizenzseite) und in `RELEASE_NOTES.md`
  geschrieben, damit jede Datei einem Code-Stand zugeordnet werden kann.
- Kein Push zu einem entfernten Repository, solange der Nutzer keins angibt.

## Quellen – nur weitergabefähige Daten

| Quelle | Inhalt | Lizenz (in Phase 0 verifizieren!) | Rolle |
|---|---|---|---|
| kaikki.org, Finnisch aus dem **englischen** Wiktionary (Wiktextract-JSONL) | Bedeutungen, Tags, Formen, Beispiele, Etymologie | CC BY-SA 4.0 (+ GFDL) | Kern |
| kaikki.org, **englische** Einträge des englischen Wiktionary | Übersetzungstabellen je Bedeutung (fi + de nebeneinander) | CC BY-SA 4.0 | Pivot FI→EN-Sinn→DE |
| kaikki.org-Extrakt des **deutschen** Wiktionary (falls angeboten) | deutsche Einträge mit finnischen Übersetzungen | CC BY-SA 4.0 | direkte DE↔FI-Paare |
| **DBnary**-Auszug des **finnischen** Wiktionary (`fiwikt`, Turtle von kaiko.getalp.org) | finnische Einträge, Bedeutungen, Beispiele, deutsche Übersetzungen | CC BY-SA 4.0 | direkte FI↔DE-Paare (Hauptweg) |
| Wikimedia-Dump des **finnischen** Wiktionary (`fiwikt_dump`) | wie oben + Registervorlagen, Kotus-Kopfvorlagen | CC BY-SA 4.0 | Gegenprobe, Ausweichweg, Registerangaben |
| **Wikidata-Lexeme** (`wikidata`, Lexem-Dump, nur fi/de) | Formen mit Merkmalen, Bedeutungen, Übersetzungen (P5972) | CC0 | direkte Paare, Ergänzung Formenindex (abschaltbar) |
| Kotus *Nykysuomen sanalista* (TXT 2024, manuell geladen) | Beugungstyp (1–78), Stufenwechsel (A–M …) | offen; genaue Lizenz verifizieren | Zusatzangaben |
| Apertium **apertium-fin-deu** (GitHub, `apertium-fin-deu.fin-deu.dix`) | ca. 20 000 handgepflegte FI↔DE-Wortpaare mit Wortart, Genus | GPL-3.0 (Rechteinhaber laut `AUTHORS`: Tommi/Flammie A. Pirinen) | direkte FI↔DE-Paare |

**Ausgeschlossen:** dict.cc (keine Weitergabe erlaubt), Kielitoimiston sanakirja, RedFox,
MOT/sanakirja.fi, Glosbe und alles andere ohne offene Lizenz. Auch keine „Inspiration“ durch
Abfragen dieser Seiten.

**Kielitoimiston sanakirja** (kielitoimistonsanakirja.fi) ist urheberrechtlich geschützt, ohne
offene Lizenz:
- keine Inhalte übernehmen, keine automatisierten Abrufe – auch nicht zur Prüfung oder für die
  LLM-Nachkontrolle;
- erlaubt ist nur **ein Link je Eintragsseite**: „Kielitoimiston sanakirja (online)“ →
  `https://www.kielitoimistonsanakirja.fi/#/<lemma>` (URL-kodiert; Format einmal von Hand im
  Browser prüfen, nicht per Skript). Abschaltbar über `config.yaml` → `external_links.kielitoimisto`
  (Standard: an).

**SES** (Suomen etymologinen sanakirja, Kotus) steht unter CC BY 4.0 (Fußzeile der Artikelseiten),
ist aber nur über kaino.kotus.fi erreichbar, das automatische Clients mit einer
Cloudflare-Browserprüfung abweist. Diese Prüfung wird nicht umgangen (keine Browser-Cookies,
kein Headless-Browser, kein vorgetäuschter User-Agent). Quelle `ses` bleibt aus, bis Artikel auf
erlaubtem Weg vorliegen (z. B. Export von Kotus).

### Lizenzmodell: Gesamtausgabe unter GPL-3.0 (Entscheidung des Nutzers)

Apertium wird verwendet. Deshalb steht die **Standardausgabe unter GPL-3.0**. Grundlage:
CC BY-SA 4.0 ist laut Creative Commons (Erklärung vom 8. 10. 2015) einseitig kompatibel mit
GPLv3; Bearbeitungen von BY-SA-4.0-Material dürfen unter GPLv3 stehen.

Pflichten, die du umsetzen musst:
1. **Lizenztexte** in die ZIM-Datei aufnehmen (Seite „Über / Lizenz“ + vollständiger GPL-3.0-Text
   als eigene Seite) und `License`-Metadatum `GPL-3.0` setzen.
2. **Namensnennung aller Quellen** erhalten: Wiktionary-Autor:innen (mit Hinweis auf die
   ursprüngliche Lizenz CC BY-SA 4.0 bzw. ältere Beiträge CC BY-SA 3.0), Kotus, Apertium/Pirinen.
   Hinweis „verändert“ angeben (Daten wurden extrahiert, zusammengeführt, umformatiert).
3. **„Corresponding Source“** bereitstellen: Build-Code, `config.yaml`, `data/raw/MANIFEST.json`
   und ein Export der Zwischendatenbank (`dist/sanasilta_source_<JJJJ-MM>.tar.zst` mit SQLite-Datei
   bzw. JSONL-Export). Die ZIM-Datei nennt auf der Lizenzseite, wo diese Quellen erhältlich sind
   (Platzhalter-URL in `config.yaml`, vom Nutzer später einzutragen; bis dahin den Hinweis
   „Quellpaket wird zusammen mit dieser Datei weitergegeben“ verwenden).
4. In `docs/LICENSES.md` die Begründungskette dokumentieren: BY-SA 3.0 erlaubt Bearbeitungen unter
   späteren BY-SA-Versionen → BY-SA 4.0 → GPLv3. Dazu Links auf die Erklärungen von Creative
   Commons und FSF. Diese Kette als „vertretbar, aber nicht völlig eindeutig“ kennzeichnen.

**Zweite Ausgabe ohne Apertium:** Die Pipeline muss jederzeit eine Ausgabe **ohne** Apertium
erzeugen können (`sanasilta build --exclude-source apertium`), die dann automatisch unter
**CC BY-SA 4.0** steht (Metadaten, Lizenzseite, Dateiname `…_ccbysa_….zim`). Das setzt die
Herkunftsdokumentation unten voraus. Beide Ausgaben in den Tests bauen (Probelauf genügt).

Falls Pirinen später einer Zusatzlizenz CC BY-SA 4.0 zustimmt, genügt eine Änderung in
`config.yaml` (`sources.apertium.license`), um die Gesamtausgabe unter CC BY-SA 4.0 zu stellen.

### Herkunftsdokumentation (Pflicht, Grundlage für späteres Herausfiltern)

- Jede Quelle hat eine feste **Quell-ID** (`enwikt`, `dewikt`, `fiwikt`, `fiwikt_dump`, `wikidata`,
  `kotus`, `apertium`; `fiwikt` + `fiwikt_dump` bilden für die Konfidenz eine Quellfamilie) und
  einen Eintrag in `data/raw/MANIFEST.json` (URL bzw. Git-Commit, Abrufdatum, Größe, SHA-256,
  Lizenz, Rechteinhaber).
- **Jeder Datensatz** in der Datenbank trägt `source_id` und `source_version` (Manifest-Schlüssel),
  bei Wiktionary zusätzlich den Seitentitel/die Quell-URL, bei Apertium die Zeilennummer in der
  `.dix`-Datei. Abgeleitete Datensätze (z. B. Pivot-Paare, zusammengeführte Paare) speichern **alle**
  beteiligten Quellen in `evidence_json`; ein Paar bleibt nach dem Herausfiltern einer Quelle nur
  erhalten, wenn es auch ohne diese Quelle belegt ist (Konfidenz dann neu berechnen).
- Jede Seite in der ZIM-Datei bekommt einen unsichtbaren Herkunftsblock
  (`<meta name="sanasilta:sources" content="enwikt,apertium">`) und einen sichtbaren, dezenten
  Quellenhinweis (Gestaltung in H2 klären).
- Bericht `reports/provenance_<datum>.md` bei jedem Build: Anteil der Seiten, Übersetzungen und
  Formen je Quelle; wie viele Übersetzungen **nur** aus Apertium stammen; wie viele Seiten beim
  Herausfiltern einer Quelle ihre letzte deutsche Übersetzung verlieren würden.
- Allgemeiner Filter: `--exclude-source <id>` (mehrfach möglich) für `merge`, `render`, `build`.
  Lizenz der Ausgabe wird aus den verbleibenden Quellen automatisch bestimmt (Regeln in
  `config.yaml`), nie von Hand.

Konkrete Download-URLs nicht raten: von `https://kaikki.org/dictionary/rawdata.html` und den
Sprachseiten ermitteln, in `config.yaml` eintragen, mit SHA-256 in `data/raw/MANIFEST.json`
festhalten (URL, Datum, Größe, Hash, Lizenz).

## Technik

- Python ≥ 3.11, Paketverwaltung mit `uv` (`uv sync`, `uv run …`). Abhängigkeiten in `pyproject.toml`.
- Bibliotheken: `libzim` (python-libzim) zum Schreiben, `jinja2`, `lxml`, `orjson`, `typer` (CLI),
  `rich` (Fortschritt), `pyyaml`, `pytest`. Optional `pyglossary` (StarDict).
  Falls `libzim` unter Windows nicht installierbar ist: WSL verwenden und das im README vermerken.
- Prüfwerkzeug: `zimcheck` aus *zim-tools* (apt/brew oder Docker-Image `ghcr.io/openzim/zim-tools`).
- Zwischenspeicher: **SQLite** (`data/work/sanasilta.sqlite`). Große JSONL-Dateien immer
  zeilenweise streamen, nie komplett in den Speicher laden.
- Kein Netzwerkzugriff während Render/Build; alle Seiten offline-fähig, keine externen Fonts,
  Skripte oder Bilder. JavaScript nur sparsam und so, dass alles ohne JS lesbar bleibt.

### Projektstruktur (anlegen, falls noch nicht vorhanden)

```
sanasilta/
├─ CLAUDE.md  README.md  pyproject.toml  config.yaml
├─ src/sanasilta/
│  ├─ cli.py           # typer: fetch, parse, merge, render, build, check, review-sample, all
│  ├─ fetch.py         # Downloads + MANIFEST
│  ├─ parse_kaikki.py  # JSONL → SQLite (lemmas, senses, tags, forms, examples, etym)
│  ├─ parse_kotus.py   # TXT → SQLite (inflection type, gradation)
│  ├─ parse_fiwikt.py  # DBnary Turtle → Oxigraph → SPARQL (queries/*.rq) → SQLite
│  ├─ parse_fiwikt_dump.py  # eigener fi.wiktionary-Dump-Parser (Gegenprobe)
│  ├─ parse_wikidata.py     # Wikidata-Lexem-Dump (fi/de)
│  ├─ crosscheck.py    # DBnary vs. Dump-Parser
│  ├─ translations.py  # direkte Paare + Pivot, Konfidenz
│  ├─ forms.py         # Formenindex, Mehrdeutigkeiten
│  ├─ render.py        # Jinja2 → HTML
│  ├─ build_zim.py     # libzim Creator, Redirects, Metadaten
│  ├─ build_stardict.py
│  └─ checks.py        # automatische Prüfungen
├─ queries/  (SPARQL für DBnary, versioniert)
├─ templates/  static/ (CSS, Icon 48×48 PNG)
├─ tests/  (inkl. tests/golden.yaml)
├─ data/raw/  data/work/      # in .gitignore
├─ dist/                       # fertige .zim/.ifo usw., in .gitignore
├─ reports/                    # progress.md, check_*.md, review_*.md
└─ docs/DECISIONS.md  docs/LICENSES.md  docs/design/
```

## Datenmodell (Mindestumfang)

- `lemma(id, word, pos, kotus_type, gradation, etymology, source_url)`
- `sense(id, lemma_id, gloss_en, tags_json, raw_tags_json, examples_json, order)`
- `form(form, lemma_id, tags_json)` – Index für Suche/Redirects
- `translation_de(id, lemma_id, sense_id NULL, de_term, de_gender, origin, confidence, evidence_json)`
  - `origin` ∈ `dewikt_direct`, `fiwikt_direct`, `wikidata_direct`, `enwikt_pivot`, `apertium_direct`
- Staging (Phase 2, je Quelle, mit Herkunft): `fiwikt_entry/sense/translation` (Spalte `path` =
  `dbnary` | `dump`; Sense mit `definition_fi`, `labels_json`, `tags_json`), `wikidata_lexeme/form/
  sense/translation`. Finnische Definitionen = Abschnitt „Selitys (fi.wiktionary)“.
- `source(source_id, name, license, rights_holder, url, version, sha256, fetched_at)`
- Alle Tabellen: Spalten `source_id`, `source_version`, `source_ref` (Seitentitel, URL oder
  Dateizeile). Keine Zeile ohne Herkunft.

## Pipeline und Phasen

### Phase 0 – Einrichten & Lizenzen
1. Projektstruktur, `pyproject.toml`, `config.yaml`, `.gitignore`, `git init`.
2. Lizenzen aller Quellen auf den Originalseiten nachlesen, Ergebnis in `docs/LICENSES.md`
   (mit Link und Zitat der Lizenzangabe ≤ 1 Satz). Bei Apertium `COPYING`/`LICENSE`, `AUTHORS`
   und Lizenzköpfe der `.dix`-Dateien prüfen. Bei Problemen → H1.
3. Lizenzregeln in `config.yaml` anlegen (welche Quellenkombination ergibt welche
   Ausgabelizenz; Standard mit Apertium: GPL-3.0, ohne Apertium: CC BY-SA 4.0) und
   Namensnennungstexte für beide Fälle entwerfen.

### Phase 1 – Abrufen
`sanasilta fetch` lädt alle Quellen nach `data/raw/`, fortsetzbar, mit Hash-Prüfung. Bereits
vorhandene Dateien mit passendem Hash nicht erneut laden.

### Phase 2 – Einlesen
`sanasilta parse` füllt SQLite. Wiktextract-Felder: `word`, `pos`, `senses[].glosses`, `tags`,
`raw_tags`, `examples`, `forms[]` (mit `tags`), `etymology_text`, `head_templates`,
`inflection_templates`. Tags auf deutsche Anzeigebezeichnungen abbilden
(`colloquial` → „umgangssprachlich“, `dated` → „veraltend“, `archaic` → „veraltet“,
`pejorative`/`derogatory` → „abwertend“, `slang` → „Slang“, `dialectal` → „mundartlich“,
`formal` → „gehoben“, `rare` → „selten“ usw.). Unbekannte Tags zählen und in
`reports/unmapped_tags.md` auflisten; häufige ergänzen.

### Phase 3 – Deutsche Übersetzungen
`sanasilta merge`:
- **Direkt**: Paare aus de.wiktionary (deutsch → finnisch), fi.wiktionary (finnisch → deutsch; DBnary
  als Hauptweg, eigener Dump-Parser als Gegenprobe, beide zusammen = eine Quelle) und Wikidata-Lexemen
  (P5972 auf Bedeutungsebene). Gleiche Paare in fiwikt und dewikt stärken sich (verschiedene Ausgaben).
  Mehrteilige DBnary-Terme, die der Dump-Parser in Einzelterme zerlegt, werden verworfen (gezählt).
  Wikidata-Formen nur als Ergänzung zum Formenindex; Widersprüche zählen, nicht übernehmen.
- **Apertium**: `apertium-fin-deu.fin-deu.dix` mit `lxml` einlesen (`<e>` mit `<l>` = Finnisch,
  `<r>` = Deutsch; `<s n="…"/>` für Wortart und Genus; Richtungsbeschränkungen `r="LR"`/`r="RL"`
  beachten; mehrere Übersetzungen eines Lemmas behalten). Wortarten auf das Wiktionary-Schema
  abbilden. Weil Apertium teilweise aus Wiktionary übernommen wurde, zählt ein Treffer in
  Apertium + Wiktionary bei der Konfidenz als **bestätigend, aber nicht voll unabhängig**.
- **Pivot**: In englischen Einträgen stehen je Bedeutung (Übersetzungstabelle mit eigenem Gloss)
  finnische und deutsche Übersetzungen. Kandidat = (fi, de) aus **derselben** Tabelle.
  Dem finnischen Lemma-Sinn zuordnen, wenn möglich (Gloss-Ähnlichkeit, gleiche Wortart).
- **Konfidenz** (0–1), nachvollziehbar in `evidence_json`: Anzahl unabhängiger Quellen, direkte vs.
  Pivot, gleiche Wortart, Länge der Übersetzungsliste (lange Listen = unschärfer), Zahl der
  englischen Bedeutungen. Schwellenwerte in `config.yaml`.
- Anzeige: direkte Paare normal, Pivot-Paare gekennzeichnet („über Englisch erschlossen“),
  unter dem Schwellenwert nicht anzeigen, aber in der Datenbank behalten.
- **Keine maschinellen Übersetzungen** und keine von dir/einem LLM frei erfundenen Übersetzungen
  in die Daten schreiben. Englische Glossen bleiben englisch. (Eine spätere LLM-Übersetzung der
  Glossen wäre eine Nutzerentscheidung → nur als Option in DECISIONS.md vermerken.)

### Phase 4 – Probelauf + Design (Haltepunkt H2)
1. Kompletter Durchlauf mit `--sample 3000` (Auswahl: häufige Wörter, alle Wörter aus
   `tests/golden.yaml`, zufällige Stichprobe, mehrdeutige Formen).
2. Lege in `docs/design/` **drei klar unterschiedliche Designvorschläge** an (je eigene CSS +
   gerenderte Beispielseiten für `talo`, `olla`, `kuusi`, eine Auswahlseite und die Startseite;
   je ein Screenshot in Handybreite 390 px und hell/dunkel, falls Playwright verfügbar).
   Pflicht für alle Vorschläge: mobil zuerst, gut lesbar, Dunkelmodus über
   `prefers-color-scheme`, Beugungstabellen horizontal scrollbar oder aufklappbar, Übersetzungen
   ganz oben.
3. Dem Nutzer die drei Vorschläge mit je 2–3 Sätzen vorstellen und fragen:
   Variante, Farben/Schrift, Reihenfolge der Abschnitte, Tabellen auf- oder zugeklappt,
   Startseite (Suche, Wort des Tages, Kurzanleitung?). **Warten.**
4. Wünsche umsetzen, Entscheidung in `docs/DECISIONS.md`.

### Phase 5 – Rendern & Bauen
- `sanasilta render` → HTML; `sanasilta build` → `dist/sanasilta_fi-de_gpl_<JJJJ-MM>.zim`;
  `sanasilta build --exclude-source apertium` → `dist/sanasilta_fi-de_ccbysa_<JJJJ-MM>.zim`.
- Pfade: `A/<lemma>` bzw. eindeutige URL-sichere Pfade; Titel = Lemma.
- Redirects für alle Formen (Umfang über `forms.level` in `config.yaml`: `core` = Kasus Sg/Pl,
  wichtige Verbformen; `all` = inkl. Possessivsuffixe/Klitika). Standard: `core`, danach Größe
  messen; `all` nur, wenn die Datei < 1 GB bleibt.
- Mehrdeutige Formen → Auswahlseite mit kurzer Angabe, zu welchem Lemma/welcher Form sie gehört.
- Volltextindex und Titelindex aktivieren. Pflicht-Metadaten: Name, Title, Description,
  LongDescription, Language (`fin,deu`), Creator („Wiktionary-Autor:innen; Sanasilta“),
  Publisher, Date, License, Source, Tags, Illustration_48x48@1.
- Seite „Über / Lizenz“ mit Quellen, Versionen (aus MANIFEST), Lizenz, Namensnennung; jede
  Eintragsseite verlinkt ihre Wiktionary-Quellseite(n).
- Optional `sanasilta build --stardict` (Formen als Synonyme).

### Phase 6 – Automatische Prüfungen
`sanasilta check` schreibt `reports/check_<datum>.md` und bricht bei Fehlern ab:
- `zimcheck` ohne Fehler.
- Alle Redirect-Ziele existieren; keine leeren Seiten; HTML wohlgeformt.
- Abdeckung: Anteil Lemmata mit ≥ 1 deutscher Übersetzung (gesamt und für die häufigsten
  5 000), Anteil mit Beugungstabelle, Anteil mit Kotus-Typ.
- `pytest` inkl. `tests/golden.yaml` (≈ 100 Fälle, z. B. `talo`→Haus, `talossa`→talo,
  `menin`→mennä, `olen`→olla, `kävin`→käydä, `kuusi` mehrdeutig, `voi` mehrdeutig,
  Registertags bei typischen Umgangswörtern wie `mutsi`, `kämppä`).
- Größe, Bauzeit, Anzahl Seiten/Redirects. Vergleich mit dem vorigen Lauf (Regressionen markieren).
- Gegenprobe fi.wiktionary: `sanasilta crosscheck-fiwikt` → `reports/fiwikt_crosscheck_<datum>.md`
  (500 Wörter; Hauptwegregel: DBnary, außer > 10 % Verlust oder Grundlage > 6 Monate alt).
- Widersprüche Wikidata-Formen vs. Wiktionary-Formen; Kotus-Typ aus fi.wiktionary-Kopfvorlage vs.
  Kotus-Liste (nur Gegenprobe).
- Herkunftsbericht zusätzlich: Anteil fiwikt/wikidata; Lemmata, die erst durch sie eine deutsche
  Übersetzung bekommen.

### Phase 7 – LLM-Nachkontrolle (durch dich, Claude Code)
`sanasilta review-sample --n 300` erzeugt `reports/review_input_<datum>.jsonl`, geschichtet:
100 häufige Lemmata, 75 Pivot-Übersetzungen nahe am Schwellenwert, 50 mehrdeutige Formen,
75 Zufall, zusätzlich 50 Einträge nur aus fiwikt/wikidata. Dann **prüfst du selbst** jeden Eintrag nach diesem Raster und schreibst
`reports/review_<datum>.md`:
- Deutsche Übersetzung passt zur Bedeutung? (ok / zweifelhaft / falsch)
- Registerangabe korrekt dargestellt?
- Beugungstabelle plausibel (Stichprobe 3 Formen), Kotus-Typ passt zum Wort?
- Darstellung/Verlinkung in Ordnung?

Auswertung: Fehlerquoten je Kategorie. **Korrigiert wird systematisch im Code** (Regel,
Schwellenwert, Tag-Abbildung), dann Prüfung wiederholen (höchstens 3 Runden). Einzelkorrekturen
nur über `data/overrides.yaml` und nur zum **Entfernen/Herabstufen** falscher Paare, nie zum
Hinzufügen selbst erdachter Übersetzungen (Herkunft und Lizenz müssen sauber bleiben).
Ziel: < 5 % „falsch“ bei häufigen Lemmata, < 10 % bei Pivot-Paaren. Wird das nicht erreicht,
Schwellenwert anheben und im Bericht begründen.

Optional (nur wenn `ANTHROPIC_API_KEY` gesetzt ist und der Nutzer es in `config.yaml` erlaubt):
`scripts/llm_review.py` für größere Stichproben per API mit demselben Raster.

### Phase 8 – Release (Haltepunkt H3)
Vollbau, alle Prüfungen grün, dann in `dist/`:
- `sanasilta_fi-de_gpl_<JJJJ-MM>.zim` (mit Apertium, GPL-3.0)
- `sanasilta_fi-de_ccbysa_<JJJJ-MM>.zim` (ohne Apertium, CC BY-SA 4.0)
- `sanasilta_source_<JJJJ-MM>.tar.zst` (Corresponding Source für die GPL-Ausgabe)
- ggf. StarDict-Archive (je Lizenzvariante), `SHA256SUMS`,
- `RELEASE_NOTES.md` (Quellen + Versionen, Lizenz je Datei, Kennzahlen je Quelle aus dem
  Herkunftsbericht, Unterschied zwischen beiden Ausgaben, bekannte Grenzen). Dem Nutzer
kurz melden: Dateiname, Größe, Abdeckung, Fehlerquoten aus Phase 7, wie aufs Handy bringen.

## Qualitätsregeln

- Jede Zahl im Bericht stammt aus einem Skript, nicht aus Schätzung.
- Jede angezeigte Übersetzung hat eine nachvollziehbare Herkunft (`origin`, `evidence_json`,
  `source_id`). Test: Ein Build mit `--exclude-source apertium` enthält **keinen** Datensatz,
  dessen einziger Beleg Apertium ist (automatisch in `checks.py` prüfen).
- Keine stillen Datenverluste: verworfene Datensätze zählen und begründen.
- Tests vor jedem Vollbau; Commits nach jeder abgeschlossenen Phase (siehe „Versionierung mit Git“).
- Keine Geheimnisse ins Repo; `data/`, `dist/` und `.env` in `.gitignore`.
