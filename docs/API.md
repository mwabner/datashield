# API (Version 0.4)

Start: `python -m datashield.api`, Adresse http://127.0.0.1:8000. Nur für den lokalen Betrieb gedacht.

## Schutz

- Nur die Hostnamen `127.0.0.1` und `localhost`; ein `Origin`-Header muss dazu passen. Kein CORS.
- Jede Anfrage außer `POST /api/session` braucht den Header `X-DataShield-Session`.
- Höchstens 4 Sitzungen; die am längsten unbenutzte wird verworfen. Daten liegen nur im Arbeitsspeicher.
- Höchstens 20 MiB je Upload und 500.000 Zellen.
- Fehlermeldungen enthalten keine Werte aus den Daten.
- Kein Login: Wer auf diesem Rechner Zugriff auf den Port hat, kann die Oberfläche benutzen.

## Ablauf

| Methode und Pfad | Eingabe | Antwort |
|---|---|---|
| POST /api/session | – | `session` |
| DELETE /api/session | – | Sitzung verworfen |
| POST /api/data | Formular: `file`, `format`, `encoding`, `delimiter`, `sheet`, `mode`, `demo` | `rows`, `fields`, `info`, `qi` |
| POST /api/profile | `mode` (analytics, ki) | wie /api/data, Regeln neu vorgeschlagen |
| PUT /api/config | `fields`, `mode`, `domain`, `k`, `qi`, `output`, `delimiter`, `filename` | `revision`, `blocks`, `field_blocks`, `warnings`, `min_group`, `utility` |
| POST /api/preview | `reveal` | erste 10 Zeilen, ohne `reveal` verdeckt |
| POST /api/approve | `revision`, `purpose`, `confirmed` | Freigabe für genau diesen Stand |
| DELETE /api/approve | – | Freigabe widerrufen |
| POST /api/export | `revision`, `purpose` | Datei |
| GET /api/report | – | Prüfbericht (JSON, deutsch) |

## Exportfreigabe

Die Freigabe ist an Daten, Feldregeln, Ausgabeeinstellungen, Schlüssel und Verwendungszweck gebunden. Jede Änderung macht Prüfung und Freigabe ungültig, auch eine abgelehnte Konfiguration. Der Server prüft das selbst; die Oberfläche ist keine Sicherheitsgrenze.

## Statuscodes

401 Sitzung unbekannt · 403 fremder Host oder Origin · 409 Stand veraltet, nicht freigegeben oder gesperrt · 411/413 Upload ohne Längenangabe oder zu groß · 422 ungültige Eingabe · 400 Import fehlgeschlagen.
