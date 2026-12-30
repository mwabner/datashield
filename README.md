# DataShield

**Lokaler Datenschutz-Arbeitsbereich für Datenanalyse und KI · Version 0.4**

DataShield hilft, tabellarische Daten vor einer Weitergabe zu prüfen, Felder auszuwählen und personenbezogene Merkmale zu reduzieren. Die Verarbeitung erfolgt lokal ohne externe KI-Aufrufe.

> **Verwendung ausdrücklich auf eigene Gefahr.** DataShield ist ein Entwicklungsprototyp und dient zur Veranschaulichung. Keine nachgewiesene Anonymität, keine DSGVO-Zertifizierung und keine produktive Freigabe.

## Schnellstart auf macOS

Voraussetzungen: Git, Python 3.12 und Internet für die Installation. Das Repository ist öffentlich.

```bash
git clone https://github.com/mwabner/datashield.git
cd datashield
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m datashield.api
```

Im Browser [DataShield öffnen](http://127.0.0.1:8000). Beenden mit Ctrl+C. Node.js wird nicht gebraucht, die gebaute Oberfläche liegt im Repository.

Die frühere Streamlit-Oberfläche (0.3) startet weiterhin mit `python -m streamlit run app.py` auf Port 8501.

### Bestehende Installation aktualisieren

Im vorhandenen DataShield-Projektordner ausführen (nicht im Home-Verzeichnis):

```bash
git pull --ff-only
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m datashield.api
```

Docker ist für diese Installation nicht erforderlich.

## Dokumentation

- [Installation, Aktualisierung und Fehlerbehebung](docs/INSTALLATION.md)
- [Bedienungsanleitung und Beschreibung der Oberfläche](docs/BEDIENUNG.md)
- [Architektur, Datenschutz und Grenzen](docs/TECHNIK.md)
- [API-Vertrag](docs/API.md)
- [Versionshistorie](CHANGELOG.md)
- [Roadmap – geplante Weiterentwicklung](ROADMAP.md)
- [Künstliche Beispieldaten](examples/kunden.csv)

## Erster Test

1. „Beispieldaten laden“; das Profil Datenanalyse ist voreingestellt.
2. Unter Feldregeln die Vorschläge prüfen: Name und E-Mail entfernen, Kunden-ID pseudonymisieren, Alter gruppieren, Umsatz beibehalten.
3. Ausgabeformat CSV, Trennzeichen Semikolon und Verwendungszweck „Interner Test“ wählen.
4. Vorschau bewusst einblenden und Prüfergebnis kontrollieren.
5. Manuelle Prüfung bestätigen und Datei herunterladen.

Mit den eingebauten Beispieldaten (10 Zeilen) und k=5 ist die Altersgruppe groß genug. Mit k=20 muss der Export blockiert werden.

## Funktionsumfang

CSV, TSV, XLSX (ein Blatt), JSON (flache Objektliste), JSONL und Parquet; Feldeditor, neun Transformationsmethoden, Vorlagen, Gruppenprüfung, Kennzahlenvergleich, Vorschau und manuelle Freigabe. Eingabegrenze 20 MiB und 500.000 Zellen.

## Entwicklung und Tests

```bash
python -m pytest -q
cd frontend && npm ci && npm run build   # nur nach Änderungen an der Oberfläche, Node 22
```

Der Build landet in `datashield/web` und wird mit eingecheckt.

[Automatisierte Tests und Docker-Build](https://github.com/mwabner/datashield/actions). Automatisierte Tests ersetzen keine Browser-Abnahme oder Datenschutzprüfung.

Keine Rohdaten, Schlüssel oder vertraulichen Berichte ins Repository aufnehmen. 
## Lizenz

[MIT-Lizenz](LICENSE) · Copyright (c) 2026 Michael Wabner. Drittanbieterbibliotheken unterliegen ihren jeweiligen Lizenzen. Die Lizenz ist keine Datenschutz- oder Sicherheitsfreigabe.
