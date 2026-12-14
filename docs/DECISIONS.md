# Entscheidungen

Format: Datum – Entscheidung – Begründung – Alternativen.

## 2026-12-13 – fiwikt zunächst entfallen (überholt, siehe unten)
- kaikki.org bietet keinen Extrakt des finnischen Wiktionary (HTTP 404). Durch die Ergänzung
  „fiwikt über DBnary + eigenen Dump-Parser“ (Nutzervorgabe, Branch `feat/fiwikt-sources`) ersetzt.

## 2026-12-13 – Englisches Wiktionary: nachbearbeitete Sprachdateien statt Gesamt-Rohdaten
- **Entscheidung:** `kaikki.org-dictionary-Finnish.jsonl.gz` (273 MB) und
  `kaikki.org-dictionary-English.jsonl.gz` (534 MB) statt `raw-wiktextract-data.jsonl.gz` (3,1 GB).
- **Begründung:** enthalten genau die benötigten Sprachen inkl. Übersetzungstabellen, deutlich kleiner.
- **Alternativen:** Gesamt-Rohdaten (alle Sprachen) – nur nötig, falls Felder fehlen.
- Beide Dateien laufen unter der Quell-ID `enwikt` (CLAUDE.md legt die IDs fest); unterschieden
  über den Manifest-Schlüssel und `source_ref`.

## 2026-12-13 – Kotus: TXT-Ausgabe 2024, manueller Download
- **Entscheidung:** *Nykysuomen sanalista 2024* (TXT, CC BY 4.0) statt der in CLAUDE.md erwarteten XML.
  Download manuell durch den Nutzer nach `data/raw/kotus/`; `fetch` prüft nur und schreibt das Manifest.
- **Begründung:** Aktuelle offizielle Ausgabe ist TXT; der Server schützt den Download mit einer
  Cloudflare-Browserprüfung, die wir nicht umgehen.
- **Alternativen:** alte XML-Ausgabe 2007 (veraltet, andere Lizenzlage) – verworfen.

## 2026-12-13 – Apertium auf festen Commit gepinnt
- **Entscheidung:** Download über `raw.githubusercontent.com` mit Commit
  `427758377b22eacf59006a872e3be431e79ac593`.
- **Begründung:** Reproduzierbarkeit; die Version steht im Manifest und auf der Lizenzseite.

## 2026-12-13 – Ausgabelizenz per Kompatibilitätsregeln
- **Entscheidung:** Je Eingangslizenz eine Liste erlaubter Ausgabelizenzen; Schnittmenge über alle
  Quellen, dann Präferenz `CC-BY-SA-4.0` vor `GPL-3.0`. Leere Schnittmenge → Abbruch.
- **Begründung:** ergibt automatisch GPL-3.0 mit Apertium und CC BY-SA 4.0 ohne; eine Lizenzänderung
  bei Apertium wirkt sich ohne Codeänderung aus.

## 2026-12-13 – Werkzeuge
- **Python 3.12** über `uv` (`.python-version`), weil das System-Python 3.15 für `libzim` u. U.
  keine Wheels hat. `uv` per Homebrew installiert.
- **zimcheck:** `zim-tools` gibt es nicht als Homebrew-Formel → Docker-Image
  `ghcr.io/openzim/zim-tools` (Docker ist vorhanden).

## 2026-12-13 – fi.wiktionary über DBnary, eigener Dump-Parser als Gegenprobe
- **Entscheidung:** `fiwikt` = DBnary (Turtle, Oxigraph, SPARQL in `queries/`); `fiwikt_dump` =
  eigener Parser (`parse_fiwikt_dump.py`) auf dem Wikimedia-Dump 20261201. Beide Wege schreiben in
  dieselben Staging-Tabellen (`fiwikt_*`, Spalte `path` = `dbnary` | `dump`) mit eigener `source_id`.
  Bei der Konfidenz zählen sie als **eine** Quellfamilie `fiwikt`.
- **Registerangaben:** DBnary übernimmt Vorlagen wie `{{yhteys|k=fi|slangia}}` nicht (nur 514 von
  133 347 Bedeutungen haben eine Registerangabe, nur aus Klammern im Text). Register- und
  Sachgebietsangaben kommen daher aus dem Dump-Parser, unabhängig davon, welcher Weg Hauptweg ist.
- **Verklebte Terme:** DBnary fügt mehrere Links einer Übersetzungszeile teils zu einem Term zusammen
  („Mutter Mutti“ aus `[[Mutter]] {{f}}; ''ark.'' [[Mutti]]`). Betroffen sind höchstens die 764
  mehrteiligen Terme (4,5 %). Beim Zusammenführen wird ein mehrteiliger DBnary-Term
  verworfen, wenn der Dump-Parser für dasselbe Wort genau seine Bestandteile als getrennte Terme
  liefert (gezählt, nicht still).
- **Hauptweg-Regel** (Nutzervorgabe): DBnary, außer DBnary verliert > 10 % der Dump-Paare oder die
  DBnary-Grundlage ist > 6 Monate alt. Ergebnis: siehe `reports/fiwikt_crosscheck_*.md` und den
  Nachtrag unten.
- **Sachgebiete** (lääketiede, kasvitiede …) sind keine Registerangaben; sie bleiben roh in
  `labels_json` und werden später ggf. auf Wiktextract-Themen-Tags abgebildet.

## 2026-12-13 – Wikidata-Lexeme
- Dump `wikidata-20261209-lexemes.json.bz2` statt des Abfragedienstes (Nutzervorgabe), gestreamt,
  Vorfilter auf finnische (Q1412) und deutsche (Q188) Lexeme. Übersetzungen über P5972 auf
  Bedeutungsebene in **beiden** Richtungen (fi→de und de→fi).
- Merkmals-QIDs nur nach Prüfung gegen Wikidata-Labels zugeordnet; meine erste, aus dem Gedächtnis
  geschriebene Liste enthielt mehrere falsche QIDs (z. B. Q2001757 ist eine Mottenart, nicht der Inessiv)
  und wurde ersetzt. Unbekannte QIDs bleiben roh und werden gezählt.
- Formen nur als Ergänzung zum Formenindex; Widersprüche zu Wiktionary-Formen werden in Phase 6
  gezählt und berichtet, nicht übernommen.

## 2026-12-13 – Darstellung finnischer Definitionen
- Gespeichert als `fiwikt_sense.definition_fi` (Abschnitt „Selitys (fi.wiktionary)“). Die Anzeige wird
  in H2 (Design) mit entschieden – das Design ist noch nicht festgelegt, daher kommt die Frage dort mit.

## 2026-12-13 – Kotus-Wortliste vorläufig unter LGPL, nur GPL-Ausgabe
- **Entscheidung (Nutzer):** bis zur Klärung `kotus` über die LGPL, nur GPL-Ausgabe; die CC-BY-SA-Ausgabe
  schließt `kotus` automatisch aus. Umgesetzt über `auto_exclude_if_incompatible`: Die Lizenz wird aus
  den übrigen Quellen bestimmt, flexible Quellen bleiben nur, wenn sie mit dieser Lizenz vereinbar sind.
- **Befund:** Downloadseite 2024 nennt CC BY 4.0, Datei selbst nennt nichts, die zitierte
  Open-Data-Seite ist heute 404. → Klärung bei Kotus empfohlen.
- **Folge für die CC-BY-SA-Ausgabe:** keine Kotus-Beugungstypen/Stufenwechsel; es bleiben die
  Angaben aus enwikt (Klasse „9/kala“ u. ä.) und fi.wiktionary-Kopfvorlagen. Umfang im Herkunftsbericht.

## 2026-12-13 – Kielitoimiston sanakirja: nur Link
- **Entscheidung (Nutzer):** keine Inhalte, keine automatisierten Abrufe (auch nicht zur Prüfung oder
  LLM-Nachkontrolle). Je Eintragsseite ein Link „Kielitoimiston sanakirja (online)“ auf
  `https://www.kielitoimistonsanakirja.fi/#/<lemma>` (URL-kodiert), abschaltbar über
  `external_links.kielitoimisto.enabled` (Standard an). Umsetzung: `src/saksasto/external_links.py`.
- **Offen:** URL-Format einmal von Hand im Browser prüfen. Hinweis: Eine (auskommentierte) Stelle in
  der SES-Artikelseite verwendet die Form `https://www.kielitoimistonsanakirja.fi/ostaa` ohne `#/` –
  bitte beide Formen im Browser testen; Änderung nur in `config.yaml`.

## 2026-12-13 – Kotus-Wortliste: CC BY 4.0 (Übergangsregel aufgehoben)
- **Befund:** Die offizielle Kotus-Übersicht „Aineistot verkossa“
  (<https://kotus.fi/kotus/kieliaineistot/aineistot-verkossa/>) nennt „Nykysuomen sanalista (lisenssi
  CC BY 4.0)“ und erklärt: „Aiemmin Kotus on käyttänyt myös GNU- ja EUPL-lisenssejä.“ Die Downloadseite
  2024 nennt ebenfalls CC BY 4.0. LGPL/EUPL/CC BY-ND 3.0 betraf die alte Liste von 2007.
- **Entscheidung:** Damit ist die Klärung erfolgt, die die Übergangsregel vorsah → `kotus` = CC BY 4.0, in
  **beiden** Ausgaben. Der Mechanismus `auto_exclude_if_incompatible` bleibt; Rückkehr zur Übergangsregel
  mit `sources.kotus.license: LGPL` (Test vorhanden).

## 2026-12-13 – SES: Lizenz geklärt, Abruf blockiert
- **Lizenz:** CC BY 4.0 laut Fußzeile jeder Artikelseite („Aineisto on julkaistu Creative Commons Nimeä 4.0
  Kansainvälinen -lisenssillä“, „Viimeksi päivitetty 19.2.2026“).
- **Abruf:** kaino.kotus.fi antwortet automatischen Clients – auch auf `/robots.txt` und `/ses/` – mit einer
  Cloudflare-Browserprüfung (HTTP 403 „Just a moment…“). Der Betreiber schließt damit automatisierte Zugriffe
  aus; wir umgehen das nicht (keine Cookies aus der HAR-Datei, kein Headless-Browser, kein vorgetäuschter
  Browser-User-Agent). Kotus bietet für SES – anders als für Álgu, VKS, SMS u. a. – kein Download-Paket an.
- **Stand:** Parser (`parse_ses.py`, Tabellen `ses_entry`, `ses_section`, `ses_abbreviation`) und Quellen
  `ses` / `ses_ssa_de` (origin `ses_direct`) sind fertig und getestet (Fixture `ses_ostaa.html` aus der HAR,
  ohne Cookies), aber ausgeschaltet. Indexgröße, Artikelzahl und Anteil deutscher Glossen können erst
  ermittelt werden, wenn Daten auf erlaubtem Weg vorliegen.
- **Weg nach vorn:** Kotus um einen Export bitten (z. B. XML wie bei den anderen Wörterbüchern) oder um eine
  Freigabe für einen gedrosselten Abruf mit Kontaktadresse; Kontakt laut Kotus-Seite:
  <https://kotus.fi/palaute-suomen-etymologisesta-sanakirjasta/>.

## 2026-12-13 – SES zurückgestellt, nur Link
- **Entscheidung (Nutzer):** SES vorerst beiseite; keine Daten, nur Verlinkung. Kein Umgehen der
  Cloudflare-Prüfung (auch nicht mit dem Cookie aus der HAR-Datei).
- **Umsetzung:** `external_links.ses` – zuerst handgepflegte Links aus `data/ses_links.yaml`, sonst eine
  URL-Vorlage, falls eine stabile Such-URL von Hand im Browser gefunden wird (`url_template`, derzeit leer).
  Parser und Quellen `ses`/`ses_ssa_de` bleiben vorbereitet und ausgeschaltet.

## 2026-12-13 – H2: Design A („iOS-Gruppen“) mit Nutzerwünschen
- **Wahl (Nutzer):** Variante A, Grundlage Apple Human Interface Guidelines (Systemschrift, große Titel,
  gruppierte Abschnitte, Segmented Controls, 44-pt-Tippflächen, Hell/Dunkel). Vorbilder: DWDS (Gliederung),
  Kielitoimiston sanakirja (Stammformen, Beispiele mit Linie), sanakirja.fi (Übersetzung zuerst) – nur als
  Gestaltungsprinzipien (Screenshots vom Nutzer, DWDS-ZIM lokal); keine Inhalte/CSS übernommen, keine Abrufe.
- **Umgesetzt nach Nutzerwunsch:**
  - Reiter oben bei mehreren Wortarten, beschriftet mit Hauptübersetzung + Wortart (kuusi: „sechs“ | „Fichte, Tanne“).
  - Inhaltsverzeichnis je Artikel (Chips); Sprung öffnet zugeklappte Abschnitte und wählt den Reiter (JS, ohne JS
    funktionieren die Anker weiterhin).
  - Keine Dopplungen: kein hochgestellter Kotus-Typ, kein Formteil-Block, keine Übersetzungen an den Bedeutungen.
    Beugungstyp (+ Musterwort, Stufenwechsel) steht nur im Abschnitt Deklination/Konjugation; dort immer die
    Stammformen, „Alle Formen“ klappt die vollständige Tabelle auf (Verben: Segmented Control je Tempus/Modus).
  - Übersetzungen sind anklickbar → deutsche Stichwortseite (`de/<Wort>`) mit allen finnischen Entsprechungen.
    Damit funktioniert auch die Titelsuche zweisprachig. Gleich geschriebene Titel bekommen „(deutsch)“.
  - Farben: Apple-HIG-Systemfarben mit Hell-/Dunkelvarianten, semantisch: Stilangaben (umgangssprachlich orange,
    Slang pink, veraltet braun, abwertend rot, gehoben indigo, mundartlich teal, fachsprachlich cyan, scherzhaft gelb …),
    Abschnitte im Inhaltsverzeichnis, Wortarten in den Reitern, Übersetzungen blau, über Englisch lila (gestrichelt).
    Getönte Flächen via `color-mix()`, Fallback ohne `color-mix()` vorhanden.
  - Finnische Erklärungen (fi.wiktionary) als zuklappbarer Abschnitt „Selitys“ unter den englischen Bedeutungen.
- **Farben grammatischer Marken (Nutzer):** Nominativ rot, Genitiv grün, Partitiv gelb, innere Lokalfälle
  orange, äußere Lokalfälle gelb, Essiv mint, Translativ türkis, Instruktiv lila, Abessiv indigo, Komitativ
  cyan, Akkusativ braun (ergänzt); Singular blau, Plural rot. Kasus gefüllt, Numerus umrandet, damit gleiche
  Farben (rot, gelb) unterscheidbar bleiben. Reiter und Übersetzungs-Chips neutral (Korrektur des Nutzers:
  „mehr Farben“ meinte die grammatischen Marken, nicht die Reiter). Genus: m blau, f pink, n grün.
- **Name:** Die App heißt **saksasto** (Arbeitsname war „Sanasilta“) – Paket, Befehl, ZIM-Titel und Dateinamen umbenannt.
- **Bediensprache:** durchgehend Deutsch (Texte zentral in `ui_strings.py`; „Erklärung (finnisch)“ statt
  „Selitys“). Zweisprachige Oberfläche bewusst nicht: Zielgruppe sind Deutschsprachige; eine finnische
  Oberfläche wäre später über `UI["fi"]` möglich.
- **Reihenfolge der Abschnitte:** Deutsch → Bedeutungen → Selitys → Deklination/Konjugation → Herkunft → Quellen.
- **Startseite:** Kurzanleitung, Wort des Tages (aus eingebetteter Liste, ohne JS fester Eintrag), Beispielwörter.
- Varianten B und C bleiben als Dokumentation in `docs/design/` (nicht weiterentwickelt).
- Screenshots: Playwright mit Brave (Chromium; der mitgelieferte Headless-Chromium stürzt unter macOS 27 ab).

## 2026-12-13 – Formenindex verbreitert (Nutzerauftrag)
- **Formquellen je Datensatz:** `enwikt` (Tabelle `form`), `compound_enwikt` und `omorfi` (Tabelle
  `form_extra`, je mit source_id/version/ref), `wikidata` (Ergänzung). `--exclude-source` wirkt auf alle.
- **Befund:** Nur 2 469 beugbare Lemmata (Substantiv, Adjektiv, Verb, Name, Numerale) haben keine Wiktionary-
  Tabelle – Wiktionary deckt auch fast alle Komposita ab. Der Zugewinn ist entsprechend klein.
- **Komposita:** letztes Glied aus den Wiktionary-Etymologievorlagen (compound/af/affix/com; 159 Fälle), sonst
  längstes bekanntes Lemma gleicher Wortart am Wortende, wenn das Vorderglied selbst ein Wort oder eine
  Genitivform ist (Fugenprüfung; 9 Fälle). Unsichere Zerlegungen werden gezählt und nicht verwendet.
  **Numerale ausgenommen**: zusammengesetzte Zahlwörter werden in allen Teilen gebeugt
  (*kahdeksankymmenenkolmen*). Ergebnis: 104 Lemmata, 18 647 Formen.
- **Generator: Omorfi 0.9.12** (GPL-3.0-only, `hfst`-Wheels installierbar). **Voikko verworfen**: libvoikko
  bietet keine Formerzeugung (nur Analyse, Rechtschreibung, Silbentrennung). Omorfi nur für Lemmata mit Wortart;
  nur GPL-Ausgabe (`auto_exclude_if_incompatible`); die GPL-Ausgabe steht damit unter GPL-3.0-only.
  Omorfi kennt die meisten Restlemmata nicht (2 130 unbekannt) → 171 Lemmata, 4 361 Formen.
- **Gegenprobe** (2 000 Lemmata mit Tabelle, `reports/forms_crosscheck_2026-12-13.md`): 95,0 % aller erzeugten
  Formen stimmen mit Wiktionary überein – genau an der Schwelle. Unter 95 % würde der Code automatisch nur
  noch Merkmale verwenden, die einzeln ≥ 95 % erreichen. Bei Abweichung gilt immer Wiktionary (Generator nur
  für Lemmata ohne Tabelle).
- **Wiktextract-Tag-Korrektur** auch für die Gegenprobe: verschobene Kopfzeilen der infiniten Formen.
- **Index in SQLite** statt Python-Dicts (core: 4,48 Mio., all: 25,2 Mio. eindeutige Formen); Weiterleitungen
  werden gestreamt. Beitrag je Formquelle („nur durch diese Quelle suchbar“) steht in `reports/build_stats.json`
  und im Build-Bericht.

## 2026-12-13 – Formenstufe: core (gemessen)
- **Messung (GPL-Ausgabe, voller Datenbestand):** `core` 4 281 457 Weiterleitungen, 316,7 MB, 5 min;
  `all` (inkl. Possessivsuffixe/Klitika) 24 872 865 Weiterleitungen, **1 160,3 MB**, 9,5 min.
- **Entscheidung:** `all` überschreitet 1 GB → Standard bleibt `core` (Regel aus CLAUDE.md). `all` ist weiter
  mit `saksasto build --forms-level all` baubar (Datei `…_formsall.zim`).

## 2026-12-13 – Icon
- **Entscheidung (Nutzer):** weißes kleines „s“ auf einem abgerundeten Quadrat in Apple-systemBlue (Entwurf A,
  „ä“ durch „s“ ersetzt). ZIM-Illustration 48 px (@1) und 96 px (@2), erzeugt mit `scripts/icon_s.py`.
- **Verworfen:** Sprechblasen fi/de, „sa“ mit Kasusfarben, Krüppelkieferzweig in S-Form (mehrere Iterationen,
  „zu verspielt“). Entwürfe in `docs/design/icons/`.
- Vorher war es eine generierte Pixel-„Brücke“ aus dem Arbeitsnamen Sanasilta.

## 2026-12-13 – Hover nur auf dem Wort
- Links mit Marken (Auch eine Form von, Auswahlseiten, deutsche Seiten) unterstreichen beim Hover nur das Wort,
  nicht die Kasus-/Numerus-Marken (Nutzerhinweis).

## 2026-12-13 – Konjugationstabellen nach Modus gegliedert
- **Nutzerwunsch:** Reiter besser gliedern; Vorbild war die Gliederung der Redfox-Konjugationstabelle (nur der
  Aufbau aus einem vom Nutzer bereitgestellten PDF; Redfox ist als Quelle ausgeschlossen, keine Inhalte übernommen).
- **Umsetzung:** Reiter je Modus (Indikativ, Konditional, Potential, Imperativ, Infinite Formen); je Modus
  einfache und zusammengesetzte Zeit nebeneinander (breit) bzw. untereinander (Handy); Zeilen minä … he + Passiv,
  Spalten bejaht/verneint; infinite Formen als Tabellen Infinitive und Partizipien mit aktiv/passiv
  (Passivformen über den Stamm des Passiv-Präsens-Partizips erkannt, z. B. ostett- / olt-).
- **Weitere Korrekturen:** Auswahlreiter als Chips (gleicher Radius wie Inhaltsverzeichnis, keine angesetzte Box);
  Marken mit fester Höhe, mittig ausgerichtet (WebKit/Kiwix streckte die erste Marke); Gebrauchsangaben nur umrandet.

## Offene Optionen (Nutzerentscheidung)
- **SES (Suomen etymologinen sanakirja):** Lizenz CC BY 4.0 geklärt; wartet auf einen erlaubten
  Datenzugang (Export/Freigabe durch Kotus). Quelle `ses` vorbereitet, ausgeschaltet. Handgepflegte
  Links in `data/ses_links.yaml` möglich (leer).
- LLM-Übersetzung der englischen Glossen ins Deutsche: nicht umgesetzt (CLAUDE.md: keine maschinellen
  Übersetzungen in die Daten). Nur auf ausdrücklichen Wunsch, dann gekennzeichnet und abschaltbar.

## 2026-12-13 – Startseite neu gestaltet (Nutzerwunsch, Vorbild DWDS)
- **Aufbau:** großer Titel „Saksasto“ + Untertitel „Finnisch – Deutsch · suomi – saksa“, kurze Einleitung,
  Kennzahlen (Stichwörter, suchbare Formen; aus dem Formenindex berechnet), Karte „Wort des Tages“ (Wort,
  Wortart, direkte Übersetzungen, erster englischer Gloss), Beispieleinträge als Kacheln (talo, olla, kuusi,
  talossa, mutsi, Haus), „Was Saksasto kann“ (6 Punkte + Suchhinweis), Quellenübersicht mit Links und Lizenz.
- Quellenliste zeigt nur die in der jeweiligen Ausgabe enthaltenen Quellen (CC-BY-SA-Ausgabe ohne Apertium/Omorfi).
- Obere Leiste entfällt auf der Startseite (Titel steht groß darunter). Ohne JS bleibt das Wort des Tages fest.
- **Über / Lizenz:** neuer Abschnitt „Projekt“: Idee und Ausführung der Aggregation von Marc Eric Mitzscherling
  (mitzscherling.digital); Angaben in `config.yaml` → `project.author`, `project.author_url`.
- Kein Suchfeld auf der Startseite: Kiwix-Apps haben eigene Suche, ein Formular wäre nicht in allen Lesern nutzbar.

## 2026-12-14 – Veröffentlichung auf GitHub, Quartals-Aktualisierung mit Freigabe

- **Entscheidung:** Öffentliches Repo `vonMitzscha/saksasto`. ZIM-Dateien, Quellpaket,
  `SHA256SUMS` und `RELEASE_NOTES.md` als **GitHub-Release** (nicht Packages: Packages sind für
  Paketformate/Container gedacht; Release-Dateien dürfen bis 2 GiB groß sein). Das Quellpaket liegt
  im selben Release wie die GPL-Datei → „Corresponding Source“ erfüllt;
  `project.source_package_url` zeigt auf die Releases-Seite.
- **Aktualisierung:** `.github/workflows/update.yml`, quartalsweise (12. 1./4./7./10.) und von Hand.
  `saksasto update-sources` ermittelt die neuesten datierten Quellstände (DBnary, fi-Dump nur mit
  Status „done“ und veröffentlichter SHA-1, Wikidata-Lexeme, Apertium-Commit) und ersetzt nur die
  Versionsangaben im jeweiligen Block von `config.yaml`; kaikki.org wird über Last-Modified/Größe
  neu geladen (`fetch --refresh`). Omorfi bleibt fest (Release-Modell). Kotus liegt im Repo
  (CC BY 4.0, Download nur mit Browserprüfung).
- **Freigabe:** Build → Entwurf → Environment `release` mit Pflicht-Prüfer (Inhaber) → erst dann
  Veröffentlichung, Merge nach `main`, Produktseite. Benachrichtigung per Freigabe-E-Mail und
  Issue mit Prüfbericht. Keine LLM-Nachkontrolle im automatischen Lauf (Kosten/Schlüssel), dafür
  harte Grenzen in `config.yaml` → `checks.regression_fail` (Vergleich je Ausgabe, unabhängig vom
  Monat im Dateinamen) und Abbruch, wenn sich `COPYING`/`AUTHORS`/`LICENSE` einer Quelle ändert (H1).
- **Monatliche Quellenprüfung** (`upstream.yml`) schreibt `reports/upstream.md`. Nebeneffekt:
  GitHub deaktiviert Zeitpläne nach 60 Tagen ohne Aktivität; ein Quartal ist länger.
- **Produktseite:** GitHub Pages, erzeugt aus dem Release (`saksasto site`), gleiche CSS wie die
  ZIM-Startseite, Screenshots in `site/img/` (`scripts/site_shots.py`).
- **Domain:** Ein Pfad wie `finnisch.mitzscherling.digital/saksasto` ist mit GitHub Pages nur über
  eine eigene Domain auf der Nutzerseite `vonMitzscha.github.io` möglich, was auch die übrigen
  Pages-Projekte (jakobjann, neutron, wikidata-visualization) unter diese Domain verschieben würde.
  Vorerst `vonmitzscha.github.io/saksasto`; Alternativen: Subdomain (`saksasto.mitzscherling.digital`)
  per CNAME oder Weiterleitung/Proxy auf dem eigenen Server.
- **Alternativen verworfen:** vollautomatische Veröffentlichung (Nutzerwunsch: Freigabe);
  selbst gehosteter Runner (erst prüfen, ob der Standard-Runner reicht).

## 2026-12-14 – Produktseite generisch, selbst hostbar

- **Entscheidung (Nutzerwunsch):** Die Seite wird in einem Unterverzeichnis auf dem eigenen Server
  gehostet und muss daher ohne Neuerzeugung je Release stimmen. Jedes Release enthält die Dateien
  zusätzlich unter festen Namen ohne Datum (Hardlinks in `dist/`, `release.stable_aliases`); die Seite
  verlinkt `releases/latest/download/<fester Name>`. Zahlen auf der Seite gerundet („rund 178 000“,
  „ca. 320 MB“), keine Ausgabe-/Datumsangabe. Alle Pfade relativ, keine externen Ressourcen.
- **Alternative verworfen:** Release-Daten beim Seitenaufruf per JavaScript von der GitHub-API laden
  (aktuelle Größe/Version). Grund: Jeder Besuch würde die IP-Adresse an GitHub übertragen
  (Datenschutz bei einem eigenen deutschen Server); feste Dateinamen kommen ohne Skript aus.
- **Kosten:** doppelter Upload je Release (~0,75 GB), kein zusätzlicher Speicher lokal.

## 2026-12-14 – Produktseite: Aufbau nach Nutzerrückmeldung

- **Rückmeldung:** Screenshots abgeschnitten, ohne Handyrahmen, zu dicht; Informationen kamen nicht
  zur Geltung. Vorbild für den Aufbau (nicht für die Gestaltung): replay.software/sleeve.
- **Umsetzung:** HIG-Design A beibehalten. Kopf mit Icon, Titel, zweizeiliger Kernaussage, Knöpfen
  und einem großen Handy; drei Abschnitte je mit Überzeile, kurzer Überschrift, ein bis zwei Sätzen
  und Handybild, abwechselnd links/rechts; danach Dreierzeile, Download, drei Schritte, Quellen als
  ruhige Zeile. Handyrahmen und Dynamic Island in CSS; Screenshots mit Statusleisten-Zone,
  Konjugation von *olla* ausgeklappt ab dem Abschnitt (`scripts/site_shots.py`).

## 2026-12-14 – Produktseite: Scroll-Führung, einheitlicher Rahmen, Auszeichnungsschrift (Test)

- **Scroll-Führung** (Nutzerwunsch): auf breiten Fenstern links die Abschnitte, rechts ein
  feststehendes Handy, dessen Bildschirm per IntersectionObserver wechselt; bei *olla* scrollt der
  Bildschirm durch die Konjugation. Ohne JS, auf schmalen Fenstern und bei „Bewegung reduzieren“:
  jeder Abschnitt mit eigenem Handy bzw. ohne Animation.
- **Rahmen:** einheitlich aus CSS (eine Breite, fester Rand, konzentrische Ecken). Apples
  „Product Bezels“ verworfen: Die Lizenz der Apple Design Resources erlaubt sie nur für Mockups von
  Apps für Apple-Plattformen und keine Weitergabe; ein öffentliches GPL-Repo wäre Weitergabe.
- **Auszeichnungsschrift (Test):** Hovden Stitch (Rasmus Andersson, SIL OFL 1.1) für Titel und
  Abschnittsüberschriften, nur Versalien (`text-transform: uppercase`); enthält Ä/Ö/Ü, kein ẞ/→.
  Selbst gehostet als WOFF2 mit Lizenztext in `site/fonts/`; Nennung im Fuß der Seite.

## 2026-12-14 – Neues Icon: „S“ in Hovden Stitch, Radius passend zu Kiwix

- **Entscheidung (Nutzerwunsch):** weißes „S“ in Hovden Stitch auf systemBlue (`scripts/icon_stitch.py`,
  Glyphe als Vektorpfad). Gilt für ZIM-Illustration (48 px, 96 px @2x), Website und README.
- **Radius:** Kiwix für iOS/macOS zeigt die Illustration mit 20–22 pt und 3 pt Eckenradius (13,6–15 %)
  und legt im Dunkelmodus ein weißes abgerundetes Feld dahinter (kiwix-apple,
  `Views/BuildingBlocks/Favicon.swift`). Das alte Icon (Squircle, 25 %, transparente Ecken) ließ dort
  Weiß durchscheinen. Neues Icon: volle Fläche, 13,5 % Radius – Kiwix' eigener Zuschnitt bestimmt
  die Ecken. Kiwix für Android zeigt das Bild ohne Zuschnitt.
- Wirkt in der ZIM-Datei ab dem nächsten Build (v2026.12.1 trägt noch das alte Icon).

## 2026-12-14 – Texte der Produktseite in `site/content.yaml`

- Alle Texte der Seite stehen in einer YAML-Datei (Nutzerwunsch: Pflege ohne HTML). Platzhalter
  `{words}`, `{forms}`, `{size_gpl}`, `{size_cc}` werden beim Erzeugen eingesetzt; erlaubt sind nur
  `[Text](URL)` und Zeilenumbrüche, alles andere wird maskiert. Die Quellenliste bleibt im Code
  (`HOME_SOURCES`), weil die ZIM-Startseite sie mitbenutzt. Sichtbarer Text vor/nach Umbau identisch.

## 2026-12-14 – Sharing-Karte

- `scripts/sharing_card.py` erzeugt `site/img/share.svg` (Quelle: Icon, Name in Hovden Stitch als
  Umrisse, Untertitel aus `content.yaml`, Handy mit eingebettetem Screenshot) und `share.png`
  (1200×630). Ausgeliefert und in `og:image` verwendet wird das PNG: Plattformen (WhatsApp,
  iMessage, Slack, LinkedIn, X, Facebook) laden keine SVG-Vorschaubilder.
- `og:image` und `og:url` brauchen eine absolute Adresse → `project.site_url` in `config.yaml`
  muss auf die endgültige Adresse der Seite zeigen.

## 2026-12-14 – Produktseite unter saksasto.netzgewoelbe.com, selbst gehostet

- **Entscheidung (Nutzer):** eigene Subdomain `saksasto.netzgewoelbe.com`, statische Dateien aus
  `dist/site/` auf dem eigenen Server (kein DNS-Eintrag zu GitHub). GitHub Pages abgeschaltet,
  `pages.yml` und der Pages-Schritt im Quartals-Workflow entfernt; Repo-Startseite zeigt auf die
  neue Adresse. Nach einem Release muss die Seite nicht neu hochgeladen werden (generische Links),
  nur nach Änderungen an Texten, Bildern oder Gestaltung.
