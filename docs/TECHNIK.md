# Technik und Grenzen

Python 3.12, FastAPI, React, TypeScript, Tailwind CSS, Streamlit, pandas, pyarrow, openpyxl, Faker und pytest. Direkte Paketversionen stehen in requirements.txt; keine vollständige transitive Sperrdatei.

Datenfluss: Datei → Connector → Klassifizierung → Feldregeln → Transformation → Validierung → Export.

- datashield/connectors.py: Einlesen und Schreiben, Format- und Größenprüfungen, Schutz gegen bestimmte Tabellenformeln.
- datashield/engine.py: Muster, Klassifikation, Transformationen, Gruppenprüfung und Kennzahlen.
- datashield/layout.py: Feldwahl, Namen, Reihenfolge und Vorschau.
- datashield/api.py: lokale Schnittstelle, Sitzungen, Exportfreigabe ([API](API.md)).
- frontend/: Oberfläche 0.4; der Build liegt in datashield/web.
- app.py: Streamlit-Oberfläche 0.3 und deren Sitzungszustand.
- datashield/__main__.py: Kommandozeile.

## CLI

```bash
python -m datashield examples/kunden.csv
python -m datashield examples/kunden.csv --output export.csv --reviewed --purpose "Interner Test"
```

Optionen: --policy (Version-1-Regeln), --mode analytics oder ki, --domain, --k, --encoding, --delimiter. Vorhandene Ausgabedateien werden nicht überschrieben. Rückgabecodes: 0 Erfolg, 1 Verarbeitungsfehler, 2 Export gesperrt. CLI-Bericht und Regelkennungen sind technisch und teilweise englisch.

## Datenschutz

Verwendung ausdrücklich auf eigene Gefahr. Erkennung anhand von Spaltennamen und regulären Ausdrücken ist unvollständig. Gruppenprüfung ist keine Garantie für Anonymität. Keine externe KI-Anbindung. Anwendung lokal betreiben, nicht öffentlich bereitstellen. Keine Rohdaten, Vorlagen mit vertraulichen Namen oder Berichte in Git speichern.

DATASHIELD_KEY_HEX kann einen zufälligen Schlüssel mit mindestens 32 Byte als Hexadezimalwert bereitstellen. Ohne Schlüssel sind Pseudonyme auf Sitzung bzw. CLI-Lauf beschränkt. Schlüssel geheim halten; gleiche Domäne, Spalte, Werte und Schlüssel erzeugen gleiche Pseudonyme. Vorschau ist keine Sicherheitsgrenze.

## Grenzen

20 MiB Eingabe, 500.000 Zellen; nur flache Tabellen, ein Excel-Blatt, keine verschachtelten JSON-Werte. Keine vollständige Ressourcenisolation, kein NLP/Presidio, keine DB-Konnektoren, keine Gateway-API für fremde Systeme, keine Differential Privacy, keine allgemeine Synthese, keine Mandantenfähigkeit. Abnahme durch Menschen auf macOS und Windows sowie produktive Sicherheitsprüfung ausstehend. Die Bindung der Freigabe an den Stand gilt für die API; Streamlit 0.3 hat eine eigene, ältere Logik. Streamlit-eigene Texte können englisch bleiben.

## Perspektive

Erkennungsqualität und Tests ausbauen, sichere Ressourcenlimits und Bedrohungsmodell entwickeln, Freigabeprozess absichern, anschließend API und Datenbankadapter evaluieren.
