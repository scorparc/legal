# Rechtstexte: Quellen

Nur hier ändern. Die Dateien `impressum*` und `<name>/datenschutz*` werden erzeugt.

| Datei | Inhalt |
|---|---|
| `imprint.json` | **Ein** Impressum für alle Apps und Websites |
| `blocks.json` | Standardabschnitte der Datenschutzerklärungen (einmal pflegen, überall gleich) |
| `apps/<name>.json` | Je App oder Website: Stand, Version und eigene Abschnitte |
| `translation-notes.json` | Hinweis zur deutschen Masterfassung am Seitenende |

## Standardbausteine

| Baustein | Zweck |
|---|---|
| `controller` | Verantwortlicher (immer Abschnitt 1) |
| `photos`, `notifications` | Lokale Fotos / lokale Erinnerungen |
| `legal-sync`, `legal-sync-github` | App lädt Rechtstexte von GitHub |
| `rights`, `rights-short`, `rights-link-only` | Betroffenenrechte |
| `changes`, `changes-short` | Änderungen der Erklärung (letzter Abschnitt) |

Standard für neue Erklärungen: `controller`, eigene Abschnitte, `rights`, `changes`.
Die Varianten bestehen, weil ältere Texte unverändert übernommen wurden.

In `sections` steht entweder der Name eines Bausteins oder ein eigener Abschnitt
mit `heading` und `body` je Sprache.

## Neue App oder Website

1. `apps/_template.json` nach `apps/<name>.json` kopieren.
2. Eigene Abschnitte gegen den Code prüfen und ausfüllen.
3. Eintrag in `../manifest.json` ergänzen.

## Ändern und veröffentlichen

1. Quelle ändern, `version` und `stand` der betroffenen Dokumente hochsetzen.
   Ein geänderter Baustein betrifft jede App, die ihn nutzt.
2. `python tools/build_legal.py`
3. `python tools/build_legal.py --check`
4. App-Fallbacks: `python tools/build_legal.py --app <name> --assets-dir <app>/assets/legal`
5. Commit und Push nach `main` (veröffentlicht sofort).

Nicht aus dieser Struktur erzeugt: `kidcento/` (eigenes Layout; `--check` vergleicht
nur das Impressum).
