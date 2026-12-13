# Lizenzen der Quellen

Geprüft am 2026-12-13 auf den Originalseiten. Zitate gekürzt auf je einen Satz.

## Übersicht

| Quell-ID | Quelle | Lizenz | Rechteinhaber | weitergabefähig? |
|---|---|---|---|---|
| `enwikt` | Englisches Wiktionary über kaikki.org (finnische Einträge + englische Einträge mit Übersetzungstabellen) | CC BY-SA 4.0 (+ GFDL; ältere Beiträge CC BY-SA 3.0) | Wiktionary-Autor:innen | ja |
| `dewikt` | Deutsches Wiktionary über kaikki.org (`dewiktionary/raw-wiktextract-data.jsonl.gz`) | CC BY-SA 4.0 (+ GFDL; ältere Beiträge CC BY-SA 3.0) | Wiktionary-Autor:innen | ja |
| `fiwikt` | Finnisches Wiktionary über **DBnary** (`fi_dbnary_*_2026-12-01.ttl.bz2`, beruht auf fi-Dump 20261201) | CC BY-SA 4.0 | Wikisanakirjan tekijät; Extraktion DBnary (Gilles Sérasset, GETALP) | ja |
| `fiwikt_dump` | Finnisches Wiktionary, offizieller Wikimedia-Dump `fiwiktionary-20261201-pages-articles.xml.bz2` (Gegenprobe/Ausweichweg) | CC BY-SA 4.0 (ältere Beiträge 3.0) | Wikisanakirjan tekijät | ja |
| `wikidata` | Wikidata-Lexeme, Dump `wikidata-20261209-lexemes.json.bz2` (nur finnische + deutsche Lexeme) | CC0 1.0 | Wikidata-Mitwirkende | ja (keine Bedingungen) |
| `kotus` | Kotus, *Nykysuomen sanalista 2024* (TXT, aktualisiert 11. 4. 2025) | CC BY 4.0 (geklärt, siehe unten) | Kotimaisten kielten keskus | ja, beide Ausgaben |
| `ses`, `ses_ssa_de` | Suomen etymologinen sanakirja (kaino.kotus.fi/ses) | CC BY 4.0 | Kotus | lizenzrechtlich ja; **nicht verwendet**, da kein erlaubter Massenzugang (Cloudflare-Prüfung) |
| `compound_enwikt` | aus enwikt abgeleitete Komposita-Formen | CC BY-SA 4.0 | Wiktionary-Autor:innen | ja |
| `omorfi` | Omorfi 0.9.12, generierte Formen (`omorfi-hfst-models-0.9.12`) | **GPL-3.0-only** („not later“, README) | Tommi A. (Flammie) Pirinen u. a. | ja, **nur GPL-Ausgabe** |
| – | Kielitoimiston sanakirja | urheberrechtlich geschützt | Kotus | **nein** – nur Link je Eintragsseite |
| `apertium` | Apertium `apertium-fin-deu`, Commit `427758377b22eacf59006a872e3be431e79ac593` | GPL-3.0 | Tommi A. (Flammie) Pirinen | ja (erzwingt GPL-3.0 für die Gesamtausgabe) |

## Belege

### Wiktionary (enwikt, dewikt)

- Wikimedia Terms of Use, <https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use>:
  Beiträge stehen unter der „Creative Commons Attribution-ShareAlike 4.0 International License
  ("CC BY-SA 4.0")“ (zusätzlich GFDL).
- <https://en.wiktionary.org/wiki/Wiktionary:Copyrights>: „The original texts of Wiktionary entries are
  dual-licensed to the public under both the Creative Commons Attribution-ShareAlike 4.0 International
  License (CC-BY-SA) and the GNU Free Documentation License (GFDL).“
- <https://de.wiktionary.org/wiki/Wiktionary:Lizenzbestimmungen>: Die Seite nennt noch CC BY-SA 3.0 +
  GFDL (veraltet, Stand der Nutzungsbedingungen von 2009); maßgeblich sind die aktuellen
  Wikimedia-Nutzungsbedingungen (CC BY-SA 4.0). Ältere Beiträge stehen daher teils unter BY-SA 3.0,
  siehe Begründungskette unten.
- kaikki.org (<https://kaikki.org/dictionary/rawdata.html>) nennt **keine eigene Lizenz**; die Daten sind
  eine maschinelle Extraktion aus Wiktionary (Wiktextract, Tatu Ylönen) und tragen daher die
  Wiktionary-Lizenz. Zitierhinweis von kaikki.org: Tatu Ylonen, *Wiktextract: Wiktionary as
  Machine-Readable Structured Data*, LREC 2022.
- Wir nutzen ausschließlich die **CC-BY-SA-Option**, nicht die GFDL.

### fi.wiktionary über DBnary (fiwikt)

- <https://kaiko.getalp.org/about-dbnary/dataset/>, Fußzeile: „DBnary Extractors by Gilles Sérasset
  (Univ. Grenoble Alpes, under MIT Licence), Data derived from Wiktionary under CC BY-SA 4.0“
  (Link auf <https://creativecommons.org/licenses/by-sa/4.0/>).
- Download: <https://kaiko.getalp.org/static/ontolex/fi/> (Dateien `fi_dbnary_ontolex_…`,
  `fi_dbnary_enhancement_…`, `fi_dbnary_statistics_…`). Laut `fi_dbnary_statistics_2026-12-01.ttl`:
  `dbnary:wiktionaryDumpVersion "20261201"`.
- Die Extraktor-Software (MIT) wird nicht weitergegeben, nur die Daten (CC BY-SA 4.0).
- Zitierhinweis: Gilles Sérasset, *DBnary: Wiktionary as a Lemon-Based Multilingual Lexical Resource
  in RDF*, Semantic Web Journal 6(4), 2015, doi:10.3233/SW-140147.

### fi.wiktionary, Wikimedia-Dump (fiwikt_dump)

- <https://dumps.wikimedia.org/legal.html> bzw. Wikimedia Terms of Use: Texte unter CC BY-SA 4.0 (+ GFDL).
- Datei `fiwiktionary-20261201-pages-articles.xml.bz2`, SHA-1 laut `fiwiktionary-latest-sha1sums.txt`:
  `44efc7b161d846223471b0f8e67cd5acab9f21fc` (wird beim Download geprüft).
- DBnary- und Dump-Paare zählen bei der Konfidenz als **eine** Quelle (gleiche Ausgabe des Wiktionary).

### Wikidata-Lexeme (wikidata)

- <https://dumps.wikimedia.org/legal.html>: „Copyrights of structured data in the main, Property, Lexeme,
  and EntitySchema namespaces are waived using the Creative Commons Zero (CC0) public domain dedication.“
- Keine Namensnennungspflicht; wir nennen Wikidata trotzdem auf der Lizenzseite.
- CC0 ist mit CC BY-SA 4.0 und GPL-3.0 vereinbar → keine Änderung der Ausgabelizenzen.

### Kotus – Lizenzlage (Stand 2026-12-13)

- Die vom Nutzer genannte Seite
  <https://kotus.fi/en/corpora_and_other_material/about_the_corpora_and_other_material/open_data_and_licensing>
  nennt laut Nutzer „GNU LGPL, EUPL v. 1.1, CC BY-ND 3.0“. Sie liefert heute **HTTP 404**; die
  Archivkopie (web.archive.org, 2023-02-09) ließ sich von hier nicht abrufen → nicht selbst verifiziert.
- Die **heruntergeladene Datei** enthält **keinen Lizenzvermerk** (nur Kopfzeile + Wörter; die Treffer
  für „lisenssi“ sind Stichwörter).
- Die **aktuelle Downloadseite der Ausgabe 2024** nennt CC BY 4.0 (Zitat unten).
- **Klärung:** „Aineistot verkossa“ (<https://kotus.fi/kotus/kieliaineistot/aineistot-verkossa/>):
  „Nykysuomen sanalista (lisenssi CC BY 4.0)“; „Aiemmin Kotus on käyttänyt myös GNU- ja EUPL-lisenssejä.“
  → Ausgabe 2024 = CC BY 4.0. Die Übergangsregel unten ist damit aufgehoben, bleibt aber schaltbar.
- **Übergangsregel (Nutzerentscheidung, aufgehoben):** `kotus` wird über die **LGPL** genutzt und nur in die
  **GPL-Ausgabe** aufgenommen (LGPL → GPL-3.0 zulässig; LGPL → CC BY-SA nicht). Die CC-BY-SA-Ausgabe
  schließt `kotus` automatisch aus (`auto_exclude_if_incompatible` in `config.yaml`,
  `licensing.resolve_edition`). Wird CC BY 4.0 bestätigt: `sources.kotus.license: CC-BY-4.0` →
  `kotus` ist automatisch wieder in beiden Ausgaben.

### Suomen etymologinen sanakirja (ses)

- Fußzeile jeder Artikelseite: „Aineisto on julkaistu Creative Commons Nimeä 4.0 Kansainvälinen
  -lisenssillä.“ Bibliografie: Kotimaisten kielten keskuksen verkkojulkaisuja 72, URN:NBN:fi:kotus-202259.
- Kein erlaubter Massenzugang (Cloudflare-Prüfung, kein Download-Paket) → Quelle ausgeschaltet.
- Handgepflegte Links `data/ses_links.yaml` (nur URLs) sind erlaubt und werden als
  „Etymologie bei Kotus (SES, online)“ angezeigt; die Datei ist leer.

### Kotus (Nykysuomen sanalista)

- <https://kotus.fi/sanakirjat/kielitoimiston-sanakirja/nykysuomen-sana-aineistot/nykysuomen-sanalista/>:
  „Sanalista julkaistaan lisenssillä Creative Commons Nimeä 4.0 Kansainvälinen (CC BY 4.0).“
- Download: <https://kaino.kotus.fi/lataa/nykysuomensanalista2024.txt>. Der Server verlangt eine
  Browserprüfung (Cloudflare); die Datei wird daher **manuell** nach
  `data/raw/kotus/nykysuomensanalista2024.txt` gelegt, `saksasto fetch` prüft und verzeichnet sie.
- Hinweis: CLAUDE.md erwartete XML; die aktuelle Ausgabe ist TXT (UTF-8). Wir verwenden die aktuelle.
- FSF (<https://www.gnu.org/licenses/license-list.html#ccby>): CC BY 4.0 „is compatible with all versions
  of the GNU GPL“; CC BY 4.0 ist zudem mit BY-SA 4.0 kombinierbar.

### Apertium apertium-fin-deu

- `LICENSE` und `COPYING`: vollständiger Text der GNU GPL Version 3.
- `CITATION.cff`: `license: GPL-3.0`, Autor „Flammie A Pirinen“.
- `AUTHORS`: „The guys who have the rights to re-license this data: Tommi A Pirinen“.
- `apertium-fin-deu.fin-deu.dix`: **kein** eigener Lizenzkopf; es gilt die Repository-Lizenz GPL-3.0.
- GitHub-API meldet ebenfalls `GPL-3.0`. Umfang: 20 008 `<e…>`-Einträge (Stand Commit oben).

## Lizenz der Ausgaben

Die Ausgabelizenz wird automatisch aus den enthaltenen Quellen bestimmt
(`src/saksasto/licensing.py`, Regeln in `config.yaml` → `licenses`):

| Quellen | Ausgabelizenz | Dateiname |
|---|---|---|
| enwikt, dewikt, fiwikt, fiwikt_dump, wikidata, kotus, apertium | **GPL-3.0** | `saksasto_fi-de_gpl_<JJJJ-MM>.zim` |
| dieselben ohne apertium (`--exclude-source apertium`) | **CC BY-SA 4.0** | `saksasto_fi-de_ccbysa_<JJJJ-MM>.zim` |

`wikidata` (CC0) und die beiden fi.wiktionary-Wege (CC BY-SA 4.0) ändern an keiner Ausgabe etwas.

Stimmt der Rechteinhaber von Apertium einer Zusatzlizenz CC BY-SA 4.0 zu, genügt
`sources.apertium.license: CC-BY-SA-4.0` in `config.yaml`.

## Begründungskette für die GPL-Ausgabe

**Einschätzung: vertretbar, aber nicht völlig eindeutig.** Keine Rechtsberatung.

1. **CC BY-SA 3.0 → CC BY-SA 4.0:** BY-SA 3.0 (Abschnitt 4(b), <https://creativecommons.org/licenses/by-sa/3.0/legalcode>)
   erlaubt, Bearbeitungen unter einer späteren Version derselben Lizenz mit denselben
   Lizenzelementen weiterzugeben. Ältere Wiktionary-Beiträge können als Teil unserer Bearbeitung
   daher unter BY-SA 4.0 stehen. (Wikimedia selbst lizenziert seit 2023 unter BY-SA 4.0.)
2. **CC BY-SA 4.0 → GPLv3:** Creative Commons hat am 8. 10. 2015 GPLv3 als kompatible Lizenz für
   BY-SA 4.0 erklärt (<https://creativecommons.org/2015/10/08/cc-by-sa-4-0-now-one-way-compatible-with-gplv3/>,
   Liste: <https://creativecommons.org/share-your-work/licensing-considerations/compatible-licenses/>).
   FSF (<https://www.gnu.org/licenses/license-list.html#ccbysa>): „you may license your modified
   versions of CC BY-SA 4.0 materials under GNU GPL version 3“.
3. **CC BY 4.0 (Kotus) → GPLv3 bzw. BY-SA 4.0:** laut FSF mit allen GPL-Versionen kompatibel.
   **CC0 (Wikidata)** stellt keine Bedingungen.
4. **GPL-3.0 (Apertium)** bleibt GPL-3.0 → Gesamtausgabe GPL-3.0.

**Unsicherheiten:**
- Die Kompatibilität ist **einseitig**: GPL-Material (Apertium) kann nicht zurück nach BY-SA.
- Ob BY-SA-3.0-Beiträge „Bearbeitungen“ im Sinne der Lizenz sind, wenn wir sie nur extrahieren
  und neu zusammenstellen, ist nicht ganz eindeutig; wir behandeln die ZIM-Datei als Bearbeitung
  (Daten werden gefiltert, zusammengeführt und neu formatiert) und kennzeichnen sie als „verändert“.
- Die Anwendung der GPL („Corresponding Source“) auf eine Datensammlung ist ungewohnt; wir erfüllen
  sie großzügig mit Build-Code, Konfiguration, Manifest und Datenbank-Export.

## Pflichten, die die Pipeline umsetzt

1. Lizenzseite + vollständiger Lizenztext (GPL-3.0 bzw. Verweis/Volltext CC BY-SA 4.0) in der ZIM-Datei;
   Metadatum `License`.
2. Namensnennung aller Quellen mit Hinweis „verändert“ (Texte in `config.yaml` → `attribution`).
3. Corresponding Source `dist/saksasto_source_<JJJJ-MM>.tar.zst` für die GPL-Ausgabe.
4. Jede Eintragsseite verlinkt ihre Wiktionary-Quellseite(n).

## Ausgeschlossen

dict.cc, Kielitoimiston sanakirja (Wörterbuch selbst; nur die separat CC-BY-lizenzierte Wortliste wird
genutzt), RedFox, MOT/sanakirja.fi, Glosbe und alle übrigen Quellen ohne offene Lizenz.
