# Rechtstexte: Quellen

Nur hier ändern. Die Dateien `impressum*`, `<name>/datenschutz*` und `kidcento/**` werden erzeugt.

| Datei | Inhalt |
|---|---|
| `imprint.json` | **Ein** Impressum für alle Apps und Websites |
| `blocks.json` | Standardabschnitte der Datenschutzerklärungen (einmal pflegen, überall gleich) |
| `apps/<name>.json` | Je App oder Website: Stand, Version und eigene Abschnitte |
| `kidcento.json` | KidCento-Datenschutz (nur DE/EN, eigenes Format und Layout; Impressum kommt aus `imprint.json`) |
| `translation-notes.json` | Hinweis zur deutschen Masterfassung am Seitenende |

## Standardbausteine

| Baustein | Zweck |
|---|---|
| `controller` | Verantwortlicher (immer Abschnitt 1) |
| `photos`, `notifications` | Lokale Fotos / lokale Erinnerungen |
| `legal-sync` | App lädt Rechtstexte von GitHub |
| `rights`, `rights-short`, `rights-link-only` | Betroffenenrechte |
| `changes` | Änderungen der Erklärung (letzter Abschnitt) |

Standard für neue Erklärungen: `controller`, eigene Abschnitte, `rights`, `changes`.
Die `rights`-Varianten unterscheiden sich inhaltlich (wer Ansprechpartner für
Drittanbieter ist: Google-Konto, Google-Werbung/Sicherung, externe Links).

In `sections` steht entweder der Name eines Bausteins oder ein eigener Abschnitt
mit `heading` und `body` je Sprache.

## Neue App oder Website

1. `apps/_template.json` nach `apps/<name>.json` kopieren.
2. Eigene Abschnitte gegen den Code prüfen und ausfüllen.
3. Eintrag in `../manifest.json` (`apps`, `appVersions`) und Link in `../index.html` ergänzen.
   Ohne Manifest-Eintrag wird nichts erzeugt.

## Ändern und veröffentlichen

1. Quelle ändern, `version` und `stand` der betroffenen Dokumente hochsetzen.
   Ein geänderter Baustein betrifft jede App, die ihn nutzt.
2. `python tools/build_legal.py`
3. `python tools/build_legal.py --check`
4. App-Fallbacks: `python tools/build_legal.py --app <name> --assets-dir <app>/assets/legal`
5. Commit und Push nach `main` (veröffentlicht sofort).

KidCento: nach Änderungen `updated` in `kidcento.json` setzen. Die App-Fallbacks
(`PocketMoney/app/src/main/assets/legal`) werden von Hand kopiert.
