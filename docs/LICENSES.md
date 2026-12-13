# Lizenzen der Quellen

Geprüft am 2026-12-13 auf den Originalseiten. Zitate gekürzt auf je einen Satz.

## Übersicht

| Quell-ID | Quelle | Lizenz | Rechteinhaber | weitergabefähig? |
|---|---|---|---|---|
| `enwikt` | Englisches Wiktionary über kaikki.org (finnische Einträge + englische Einträge mit Übersetzungstabellen) | CC BY-SA 4.0 (+ GFDL; ältere Beiträge CC BY-SA 3.0) | Wiktionary-Autor:innen | ja |
| `dewikt` | Deutsches Wiktionary über kaikki.org (`dewiktionary/raw-wiktextract-data.jsonl.gz`) | CC BY-SA 4.0 (+ GFDL; ältere Beiträge CC BY-SA 3.0) | Wiktionary-Autor:innen | ja |
| `fiwikt` | Finnisches Wiktionary | CC BY-SA 4.0 | Wikisanakirjan tekijät | **nicht verwendet** – kaikki.org bietet keinen Extrakt an (`/fiwiktionary/rawdata.html` → HTTP 404) |
| `kotus` | Kotus, *Nykysuomen sanalista 2024* (TXT, aktualisiert 11. 4. 2025) | CC BY 4.0 | Kotimaisten kielten keskus | ja |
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

### Kotus

- <https://kotus.fi/sanakirjat/kielitoimiston-sanakirja/nykysuomen-sana-aineistot/nykysuomen-sanalista/>:
  „Sanalista julkaistaan lisenssillä Creative Commons Nimeä 4.0 Kansainvälinen (CC BY 4.0).“
- Download: <https://kaino.kotus.fi/lataa/nykysuomensanalista2024.txt>. Der Server verlangt eine
  Browserprüfung (Cloudflare); die Datei wird daher **manuell** nach
  `data/raw/kotus/nykysuomensanalista2024.txt` gelegt, `sanasilta fetch` prüft und verzeichnet sie.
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
(`src/sanasilta/licensing.py`, Regeln in `config.yaml` → `licenses`):

| Quellen | Ausgabelizenz | Dateiname |
|---|---|---|
| enwikt, dewikt, kotus, apertium | **GPL-3.0** | `sanasilta_fi-de_gpl_<JJJJ-MM>.zim` |
| enwikt, dewikt, kotus (`--exclude-source apertium`) | **CC BY-SA 4.0** | `sanasilta_fi-de_ccbysa_<JJJJ-MM>.zim` |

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
3. Corresponding Source `dist/sanasilta_source_<JJJJ-MM>.tar.zst` für die GPL-Ausgabe.
4. Jede Eintragsseite verlinkt ihre Wiktionary-Quellseite(n).

## Ausgeschlossen

dict.cc, Kielitoimiston sanakirja (Wörterbuch selbst; nur die separat CC-BY-lizenzierte Wortliste wird
genutzt), RedFox, MOT/sanakirja.fi, Glosbe und alle übrigen Quellen ohne offene Lizenz.
