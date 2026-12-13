# Sanasilta – Finnisch-Deutsch-Wörterbuch für offline (ZIM)

*Sanasilta* (finn. „Wortbrücke“) baut aus freien Quellen ein Finnisch-Deutsch-Lernwörterbuch als
**ZIM-Datei** für [Kiwix](https://kiwix.org) (Android, iOS, Windows, macOS, Linux), optional
zusätzlich als StarDict-Wörterbuch.

Pro finnischem Wort gibt es deutsche Entsprechungen, Bedeutungen mit Stilangaben
(umgangssprachlich, veraltet, abwertend …), Beispiele, Deklinations- bzw. Konjugationstabellen,
den Kotus-Beugungstyp mit Stufenwechsel und die Etymologie. **Gebeugte Formen sind direkt
suchbar**: `talossa` führt zu *talo*, `menin` zu *mennä*; mehrdeutige Formen wie `kuusi` führen
auf eine Auswahlseite.

Weil die Datei weitergegeben werden soll, stammen alle Daten aus Quellen mit offener Lizenz.

## Quellen und Lizenz

| Quelle | Verwendung |
|---|---|
| Englisches Wiktionary über kaikki.org (Wiktextract) | Bedeutungen, Stilangaben, Formen, Beispiele, Etymologie, Übersetzungstabellen |
| Deutsches Wiktionary (über kaikki.org) | direkte Finnisch-Deutsch-Paare |
| Finnisches Wiktionary (über DBnary, Gegenprobe mit eigenem Parser auf dem Wikimedia-Dump) | direkte Paare, finnische Erklärungen, Stilangaben |
| Wikidata-Lexeme (CC0) | direkte Paare, zusätzliche Wortformen |
| Kotus: *Nykysuomen sanalista* | Beugungstyp und Stufenwechsel |
| Apertium *apertium-fin-deu* (Tommi/Flammie A. Pirinen) | rund 20 000 handgepflegte Finnisch-Deutsch-Wortpaare |

Namensnennung: Wiktionary-Autor:innen (en, de, fi), kaikki.org/Wiktextract (Tatu Ylönen),
DBnary (Gilles Sérasset, GETALP), Wikidata-Mitwirkende, Kotus, Tommi A. (Flammie) Pirinen (Apertium).

Es entstehen **zwei Ausgaben**:

| Datei | Quellen | Lizenz |
|---|---|---|
| `sanasilta_fi-de_gpl_<JJJJ-MM>.zim` | alle, inkl. Apertium | **GPL-3.0** |
| `sanasilta_fi-de_ccbysa_<JJJJ-MM>.zim` | ohne Apertium | **CC BY-SA 4.0** |

Die GPL-Ausgabe ist möglich, weil CC BY-SA 4.0 einseitig mit GPLv3 kompatibel ist. Wer sie
weitergibt, muss das Quellpaket (`sanasilta_source_<JJJJ-MM>.tar.zst`: Build-Code, Konfiguration,
Datenbank-Export) mitliefern oder zugänglich machen. Die Begründung und die genauen
Lizenzangaben jeder Quelle stehen in `docs/LICENSES.md`.
Nicht verwendet werden dict.cc, Kielitoimiston sanakirja, RedFox und andere Wörterbücher ohne
offene Lizenz.

**Herkunft:** Jeder Datensatz speichert, aus welcher Quelle und Version er stammt; jede Seite
nennt ihre Quellen. Eine Quelle lässt sich daher jederzeit herausfiltern
(`--exclude-source <id>`), und die Lizenz der Ausgabe wird dabei automatisch angepasst.
Bei jedem Build zeigt `reports/provenance_*.md`, wie viel jede Quelle beiträgt.

**Wie die deutschen Übersetzungen entstehen:** Direkte Paare aus Apertium, dem deutschen
und finnischen Wiktionary sowie Wikidata werden ergänzt durch Paare „über Englisch“. Das sind finnische und deutsche Wörter, die
im englischen Wiktionary in derselben Übersetzungstabelle für dieselbe Bedeutung stehen. Jedes
Paar hat einen Konfidenzwert. Paare über Englisch werden in der Anzeige gekennzeichnet; unsichere
Paare werden nicht angezeigt.

## Voraussetzungen

- **Python 3.11+** und **[uv](https://docs.astral.sh/uv/)**
- **VS Code** mit der **Claude-Code-Erweiterung** (oder Claude Code im Terminal)
- **zim-tools** für `zimcheck`: `sudo apt install zim-tools`, `brew install zim-tools` oder Docker
  (`ghcr.io/openzim/zim-tools`)
- Etwa **30 GB freier Speicher** für Rohdaten und Zwischenstände, Internet für die Downloads
- **Windows:** Falls `libzim` sich nicht installieren lässt, das Projekt in **WSL** öffnen
  (VS Code: „WSL: Ordner öffnen“).

### Kotus-Wortliste manuell laden

Der Kotus-Server verlangt eine Browserprüfung, deshalb diese eine Datei bitte im Browser laden:
<https://kaino.kotus.fi/lataa/nykysuomensanalista2024.txt>
(Infoseite: <https://kotus.fi/sanakirjat/kielitoimiston-sanakirja/nykysuomen-sana-aineistot/nykysuomen-sanalista/>)
und unverändert ablegen als `data/raw/kotus/nykysuomensanalista2024.txt`.

## Start in VS Code

1. Einen leeren Ordner `sanasilta` anlegen und `CLAUDE.md` sowie diese `README.md` hineinlegen.
2. Den Ordner in VS Code öffnen und Claude Code starten.
3. Eingeben:

   > Lies CLAUDE.md und arbeite die Phasen ab. Beginne mit Phase 0.

Claude Code richtet dann das Projekt ein, prüft die Lizenzen, lädt die Daten, baut eine
Probeversion und **hält beim Design an**. Dort bekommst du drei Designvorschläge
(Beispielseiten in `docs/design/`) und entscheidest über Variante, Farben, Schrift, Reihenfolge
der Abschnitte und die Startseite. Danach läuft der Rest ohne Rückfragen: Vollbau, automatische
Prüfungen, Nachkontrolle einer Stichprobe durch Claude und Release.

Bei einer Unterbrechung reicht in einer neuen Sitzung:

> Lies CLAUDE.md, reports/progress.md und docs/DECISIONS.md und mach weiter.

## Befehle (manuell)

```bash
uv sync                                 # Umgebung einrichten
uv run sanasilta all                    # alles: fetch → parse → merge → render → build → check
uv run sanasilta all --sample 3000      # schneller Probelauf
uv run sanasilta fetch | parse | merge | render | build | check   # einzelne Schritte
uv run sanasilta build --stardict       # zusätzlich StarDict ausgeben
uv run sanasilta build --exclude-source apertium   # CC-BY-SA-Ausgabe ohne Apertium
uv run sanasilta review-sample --n 300  # Stichprobe für die Nachkontrolle erzeugen
uv run pytest                           # Tests inkl. Referenzwörtern (tests/golden.yaml)
```

Einstellungen (Schwellenwerte für Übersetzungen, Umfang der Formen, Quellen) stehen in
`config.yaml`.

## Qualitätssicherung

- **Automatisch:** `zimcheck`, Prüfung aller Weiterleitungen, Abdeckungszahlen, Referenztests mit
  rund 100 Wörtern, Vergleich mit dem vorigen Lauf → `reports/check_*.md`
- **Nachkontrolle durch Claude:** Eine geschichtete Stichprobe von 300 Einträgen (häufige Wörter,
  Grenzfälle bei den Übersetzungen, mehrdeutige Formen, Zufall) wird nach festem Raster bewertet →
  `reports/review_*.md`. Fehler werden systematisch im Code behoben, nicht durch erfundene
  Einträge. Optional ist eine größere Stichprobe über die API möglich
  (`ANTHROPIC_API_KEY`, in `config.yaml` freischalten).

## Ergebnis aufs Handy bringen

In `dist/` liegen die beiden ZIM-Dateien (GPL und CC BY-SA), das Quellpaket, `SHA256SUMS` und
`RELEASE_NOTES.md`. Für den eigenen Gebrauch genügt eine der beiden ZIM-Dateien.

- **Android:** Die ZIM-Datei aufs Gerät kopieren und in Kiwix über „Lokale Dateien“ öffnen.
- **iOS/iPadOS:** Die Datei in der Dateien-App ablegen und in Kiwix importieren.
- **StarDict (optional):** Das Archiv in einer StarDict-fähigen App oder in KOReader einbinden.

## Versionierung und Ablage

Das Projekt wird mit **Git** versioniert: Code, Konfiguration, Dokumentation und Berichte sind
im Repository; Rohdaten, Datenbanken und fertige Dateien nicht (sie lassen sich über
`data/raw/MANIFEST.json` und den Code neu erzeugen). Jede Veröffentlichung bekommt ein Tag
(`v<JJJJ.MM>`), und der Commit-Hash steht in der ZIM-Datei.

**Alle Projektdateien liegen im Projektordner** – auch Pläne, Notizen, Caches und die
Python-Umgebung (`.venv/`). Claude Code legt nichts Projektbezogenes in `~/.claude/` oder
einem `.claude/`-Ordner ab.

## Projektaufbau

```
src/sanasilta/   Pipeline (Abrufen, Einlesen, Zusammenführen, Rendern, Bauen, Prüfen)
templates/ static/   HTML-Vorlagen, CSS, Icon
tests/           Tests und Referenzwörter
data/            Rohdaten und SQLite (nicht im Repo)
dist/            fertige Dateien (nicht im Repo)
reports/         Fortschritt, Prüf- und Review-Berichte
docs/            Entscheidungen, Lizenzen, Designvorschläge
```

## Grenzen und Hinweise

- Die Lizenzbegründung für die GPL-Ausgabe (BY-SA 3.0 → 4.0 → GPLv3 bei älteren
  Wiktionary-Beiträgen) gilt als vertretbar, ist aber keine Rechtsberatung. Stimmt der
  Rechteinhaber von Apertium einer Zusatzlizenz CC BY-SA 4.0 zu, kann die Gesamtausgabe
  über `config.yaml` auf CC BY-SA 4.0 umgestellt werden.

- Die Bedeutungserklärungen sind englisch (aus dem englischen Wiktionary). Deutsch sind die
  Übersetzungen, die Stilangaben und die Oberfläche.
- Seltene Wörter haben teils keine deutsche Übersetzung, aber trotzdem Erklärung und Beugung.
- Die Daten sind so gut wie Wiktionary. Fehler kann man dort korrigieren und beim nächsten Bau
  übernehmen.
