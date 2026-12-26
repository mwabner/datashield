# DataShield – Roadmap

Stand: 15.12.2026. Geplante Meilensteine, keine verbindlichen Veröffentlichungstermine. MIT-Lizenz.

| Version | Schwerpunkt | Status |
|---|---|---|
| 0.3 | Streamlit-Alpha | Veröffentlicht laut Projektinhaber |
| 0.4 | Modernes Frontend und API | In Abnahme |
| 0.5 | Erweiterte Erkennung und Transformation | Geplant |
| 0.6 | Datenbankadapter | Geplant |
| 0.7 | KI-Integration und Automatisierung | Geplant |
| 0.8–0.9 | Sicherheit, Performance, Plattformtests | Geplant |
| 1.0 | Stabile Veröffentlichung nach Abnahme | Ziel |

## 0.4 – Modern UI

Die bestehende Python-Engine und CLI bleiben erhalten. Streamlit 0.3 bleibt als Referenz verfügbar. Entwicklung auf dem Branch `feature/modern-ui`, noch nicht nach `main` gemergt. Abgehakt ist, was automatisiert geprüft wurde.

- [x] Oberflächenkonzept: Dunkelblau, Türkis, Weiß, klare Navigation, großzügige Abstände, Light/Dark Mode; responsive Gestaltung.
- [x] FastAPI-Schnittstelle mit lokalem Betrieb, Eingabegrenzen, isoliertem Sitzungszustand und serverseitiger Exportfreigabe.
- [x] React, TypeScript und Tailwind CSS: Import, Analyse, Feldregeln, Vorschau, Prüfung, Export.
- [x] Feldeditor: Auswahl, Sammelaktionen, Drag-and-drop, individuelle Parameter, Suche und Filter.
- [x] Vorher-Nachher-Vergleich mit farblich markierten Wertänderungen; sensible Vorschauen standardmäßig verdeckt.
- [x] Grafische Prüfberichte, Vorlagen und kontrollierter Export.
- [ ] Native Installation auf macOS erhalten; Windows/Linux und Docker dokumentieren und testen.
- [ ] API-Vertrag, Regressionstests, Browser-Abnahme, Installations- und Bedienungsdokumentation vor Merge.

### Aufwandsschätzung

| Arbeitspaket | Stunden |
|---|---:|
| Design und Konzept | 1–2 |
| FastAPI | 2–3 |
| Frontend und Navigation | 2–3 |
| Feldeditor | 2–3 |
| Vergleich | 1–2 |
| Prüfberichte und Export | 1–2 |
| Tests und Dokumentation | 2–3 |
| Gesamt | 11–18 |

Erster visueller Prototyp: geschätzt 3–5 Stunden, innerhalb des Gesamtaufwands. Integration, Sicherheitsprüfung und Plattformabnahme können zusätzlichen Aufwand verursachen. Keine Lieferzusage.

## Weitere Meilensteine

- **0.5:** Erkennungsqualität, lokale NLP-Verfahren evaluieren, zusätzliche Transformationen und Tests.
- **0.6:** Datenbankadapter mit kontrolliertem Zugriff, zunächst lesend; keine Zugangsdaten im Repository.
- **0.7:** API-basierte Automatisierung und optionale KI-Anbindung; keine ungeprüfte Übertragung von Rohdaten an externe Dienste.
- **0.8–0.9:** Bedrohungsmodell, Abhängigkeitsprüfung, Ressourcenlimits, Datenschutztests, Performance, plattformübergreifende Abnahme.
- **1.0:** Freigabe erst nach dokumentierten Akzeptanzkriterien und belastbarer Sicherheitsprüfung.

## Entwicklungsgrundsätze

Bestehende Funktionen durch Regressionstests schützen. API und UI vor Implementierung planen. Kleine nachvollziehbare Commits, CI und Dokumentation je Meilenstein. Keine echten Kundendaten in Git oder Tests. Keine garantierte Anonymität oder DSGVO-Zertifizierung behaupten. Designentwürfe sind keine Screenshots der aktuellen Anwendung. Bis zur produktiven Freigabe ausschließlich künstliche Testdaten verwenden.
