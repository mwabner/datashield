# Installation und Betrieb

## macOS (empfohlen)

Git und Python 3.12 prüfen: `git --version` und `python3.12 --version`. Falls Python fehlt, von python.org installieren oder bei vorhandenem Homebrew `brew install python@3.12` verwenden. Bei fehlendem Git kann `xcode-select --install` helfen.

Repository einmalig klonen (GitHub-Zugriff erforderlich):

```bash
git clone https://github.com/mwabner/datashield.git
cd datashield
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m datashield.api
```

Adresse: http://127.0.0.1:8000. Terminal offen lassen. Ctrl+C beendet die Anwendung. Node.js ist nicht nötig.

Streamlit 0.3 bleibt verfügbar: `python -m streamlit run app.py`, Adresse http://127.0.0.1:8501.

## Linux

Dieselben Befehle wie unter macOS. Git, Python 3.12 und das passende venv-Paket müssen über die Distribution oder eine geeignete Python-Installation verfügbar sein.

## Windows (PowerShell)

Git und Python 3.12 installieren, dann:

```powershell
git clone https://github.com/mwabner/datashield.git
cd datashield
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m datashield.api
```

Eine Aktivierung der virtuellen Umgebung ist bei direktem Aufruf nicht notwendig.

## Docker (optional)

Docker Engine/Desktop mit Compose v2 starten. Im geklonten Projektordner:

```bash
docker compose up --build -d
docker compose logs -f
```

Oberfläche 0.4: http://127.0.0.1:8000, Streamlit 0.3: http://127.0.0.1:8501. Nur eine davon: `docker compose up --build -d web`. Beenden mit `docker compose down`. Der Port ist nur an Loopback gebunden; dies ist keine vollständige Netzwerkisolation.

## Aktualisieren (native Installation)

Anwendung mit Ctrl+C beenden, in den bestehenden Projektordner wechseln und:

```bash
git pull --ff-only
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m datashield.api
```

Windows: statt source die direkten Python-Aufrufe aus dem Windows-Abschnitt verwenden. Docker: git pull --ff-only, dann docker compose up --build -d.

## Fehlerbehebung

| Meldung | Maßnahme |
|---|---|
| Kein Git-Repository | Mit pwd und git status prüfen, in den Projektordner wechseln. |
| Projektordner unbekannt | Auf Mac/Linux: find ~ -type d -iname datashield 2>/dev/null |
| .venv fehlt | Virtuelle Umgebung mit Python 3.12 anlegen und Abhängigkeiten installieren. |
| streamlit nicht gefunden | Python der virtuellen Umgebung verwenden und requirements.txt installieren. |
| Port 8000 belegt | Alte Instanz beenden oder `DATASHIELD_PORT=8001` setzen. |
| Port 8501 belegt | Streamlit mit --server.port=8502 starten. |
| Sitzung abgelaufen | Seite neu laden und Datei erneut importieren. Neuladen verwirft die Daten absichtlich. |
| Docker daemon nicht erreichbar | Nur bei Docker-Betrieb: Docker starten. Native Installation benötigt Docker nicht. |
| no configuration file provided | Docker wurde außerhalb des Projektordners aufgerufen. |
| GitHub 404 / Zugriff verweigert | Berechtigung und GitHub-Anmeldung prüfen. |
| Import fehlgeschlagen | Format, Zeichensatz, Trennzeichen, Blattindex und Größenlimit prüfen. |
| Export gesperrt | Prüfergebnis, Gruppenprüfung, Zweck und manuelle Freigabe kontrollieren. |

Terminal-Prompt und Fehlermeldungen nicht als Befehle kopieren. Keine vertraulichen Daten zur Fehlerdiagnose veröffentlichen.

## Tests

`python -m pytest -q` im Projektordner. macOS, Linux und Windows sind dokumentierte Installationswege, nicht jeweils separat bestätigte Plattformabnahmen.
