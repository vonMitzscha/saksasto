# Gemeldete Fehler in Quellen (Upstream)

| Datum | Quelle | Issue | Inhalt | Umgang bei uns |
|---|---|---|---|---|
| 2026-12-13 | apertium/apertium-fin-deu | [#3](https://github.com/apertium/apertium-fin-deu/issues/3) | 11 falsche bidix-Einträge (z. B. kuusi→Tanne, todellinen→aktuell, tapa→Begriff), Frage zu 1 370 kleingeschriebenen RL-Substantiven | Apertium allein wird nicht angezeigt; kuusi→Tanne per `data/overrides.yaml` entfernt |
| 2026-12-13 | flammie/omorfi | – | geprüft, kein Fehler: das kompakte `analyse`-Modell lässt produktive Ableitungen (*ostava*, *ostaminen*) absichtlich weg; `describe` kennt sie | – |

Wiktionary-Fehler (DBnary/kaikki) werden nicht als Issue gemeldet, sondern wären direkt im Wiktionary zu
korrigieren (z. B. *syntymäpäivä* → „Hochzeitstag“ in fi.wiktionary).
