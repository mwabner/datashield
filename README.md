# DataShield 0.3 – lokaler Testprototyp

**Nur künstliche Testdaten.** Keine nachgewiesene Anonymität, keine produktive Freigabe. Mustererkennung kann Daten übersehen. Pseudonyme bleiben möglicherweise personenbezogen.

## Start auf Mac / Linux
```sh
git clone https://github.com/mwabner/datashield.git
cd datashield
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
streamlit run app.py
```
Browser: http://127.0.0.1:8501. Alternativ Docker: `docker compose up --build`. Für Windows venv-Aktivierung über .venv/Scripts/activate. Installation benötigt Internet, Verarbeitung verwendet keine externen KI-Aufrufe.

## Erster Test
Beispieldaten aktivieren, Analytics wählen, Regeln prüfen, Ausgabeformat auswählen, Zweck angeben und manuelle Prüfung bestätigen. Bericht ansehen und Datei herunterladen. Mit k=20 muss der Export blockieren. KI-Profil entfernt standardmäßig mehr Spalten; mindestens eine geeignete Ausgabespalte muss bewusst ausgewählt werden.

## CLI
```sh
python -m datashield input.csv
python -m datashield input.csv --output export.csv --reviewed --purpose "Interner Test"
```
Optional --policy policy.json, --mode ki, --domain, --k, --encoding, --delimiter. Keine bestehenden Dateien überschreiben. DATASHIELD_KEY_HEX kann einen zufälligen mindestens 32 Byte langen Schlüssel bereitstellen (nicht in Git speichern). Ohne Schlüssel sind Tokens pro Sitzung bzw. CLI-Lauf neu.

## Umfang und Grenzen
CSV/TSV, flaches JSON/JSONL, einzelnes XLSX-Blatt, Parquet; 20 MiB Eingabe und 500.000 Zellen. Regelbasierte Erkennung deutscher/englischer Spaltennamen und Muster, Drop/Mask/Token/Bucket/Prefix/Year/Replace/Redact/Keep, QI-Gruppenprüfung, Summenvergleich, manuelle Freigabe, JSON-Regelprofil. Streamlit statt React/FastAPI für den ersten Test; pandas statt Polars. Kein NLP/Presidio, keine vollständige Excel-Arbeitsmappenverarbeitung, keine verschachtelten JSON-Daten, keine DB-Konnektoren, keine Gateway-Integration, keine Aggregation/DP/Synthese, keine Mandantenfähigkeit. Keine echte Netzwerkisolation durch Compose; nur Loopback-Port, nicht öffentlich bereitstellen. Berichte enthalten Spaltennamen und aggregierte Kennzahlen, die selbst vertraulich sein können. Keine Rohdaten in Git. Tests und Docker-Build in CI vorgesehen; erst nach erfolgreicher Ausführung als geprüft betrachten.

Architektur: Connector → Profiling → Regeln → Transformation → Validierung → Export. Die ausführliche Projektakte liegt in der Knowledge Base. Nächste Schritte: lokale NLP-Modelle, bessere Erkennung/Tests, sichere Ressourcenlimits, belastbare Freigabe- und Bedrohungsmodelle, FastAPI und DB-Adapter.

## Feldeditor 0.2
Checkboxen, Sammelaktionen, Ausgabenamen, numerische Positionen (statt Drag-and-drop), individuelle Intervall- und Präfixparameter, geschützte Vorschau und JSON-Vorlagen. Vorlagen enthalten auch Projekt-/Exportoptionen als Metadaten; die Oberfläche lädt aktuell die Feldregeln, die übrigen Optionen sind manuell zu setzen. CLI unterstützt weiterhin Version-1-Regeln. Keine Freigabe ohne erneute Bestätigung nach Änderung der Konfiguration.

## Oberfläche 0.3
Deutsche Maßnahmen, Klassifikationen und Prüfbericht; Schriftgrößenwahl, reduzierte Streamlit-Werkzeugleiste, getrennte Vorschau und Freigabe. Original- und Ergebniswerte sind standardmäßig verdeckt und können bewusst angezeigt werden. Rot kennzeichnet entfernte Spalten, Grün transformierte Spalten (nicht einzelne Wertänderungen). Vorschau ist keine Sicherheitsgrenze. Streamlit-eigene Komponenten können weiterhin englische Texte zeigen. Interne Regelkennungen bleiben kompatibel. Browser-Abnahme ausstehend.
