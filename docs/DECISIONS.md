# Entscheidungen

Format: Datum – Entscheidung – Begründung – Alternativen.

## 2026-12-13 – fiwikt entfällt
- **Entscheidung:** Quelle `fiwikt` bleibt in `config.yaml` definiert, aber `enabled: false`.
- **Begründung:** kaikki.org bietet keinen Extrakt des finnischen Wiktionary an (HTTP 404); die
  Liste der Editionen auf `rawdata.html` enthält kein `fi`.
- **Alternativen:** eigenes Wiktextract auf dem fi-Dump (hoher Aufwand, Parser für fi.wiktionary
  existiert nicht) – verworfen. Kann später aktiviert werden, falls kaikki.org ihn anbietet.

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

## Offene Optionen (Nutzerentscheidung)
- LLM-Übersetzung der englischen Glossen ins Deutsche: nicht umgesetzt (CLAUDE.md: keine maschinellen
  Übersetzungen in die Daten). Nur auf ausdrücklichen Wunsch, dann gekennzeichnet und abschaltbar.
