# Fortschritt

## Phase 0 – Einrichten & Lizenzen: abgeschlossen (2026-12-13)
- Projektstruktur, `pyproject.toml`, `config.yaml`, `.gitignore`, Git (`main`).
- Lizenzen verifiziert → `docs/LICENSES.md`; kein H1-Problem.
- Lizenzregeln + Namensnennungstexte in `config.yaml`; `src/sanasilta/licensing.py` + Tests (grün).
- `uv run sanasilta license-info [--exclude-source apertium]` → GPL-3.0 bzw. CC-BY-SA-4.0.

## Offen / wartet auf Nutzer
- **Kotus-Datei manuell herunterladen** (Browserprüfung):
  <https://kaino.kotus.fi/lataa/nykysuomensanalista2024.txt>
  → unverändert ablegen als `data/raw/kotus/nykysuomensanalista2024.txt`.
  Phase 1 läuft ohne sie weiter; `fetch` meldet sie als fehlend, bis sie da ist.

## Nächster Schritt
- Phase 1: `sanasilta fetch` (Downloads + MANIFEST mit SHA-256, fortsetzbar).
