# Bedienungsanleitung

## Seitenleiste

Schriftgröße: Klein (16), Normal (18), Groß (20), Sehr groß (23 px). Einzelne Streamlit-Tabellen können abweichen. Profil Datenanalyse schlägt den Erhalt numerischer Kennzahlen und Pseudonymisierung von IDs vor. KI-Datenschutz entfernt standardmäßig mehr Felder und blockiert bestimmte Transformationen. Projektdomäne trennt Pseudonyme nach Kontext; Mindestgruppengröße k legt den Prüfwert fest. Numerische Intervallbreite ist der Standard für neue Feldregeln. Sitzung leeren verwirft den Sitzungszustand, ist aber keine garantierte sichere Speicherlöschung.

## 1 · Dateneingang

Format wählen, Zeichensatz und CSV-Trennzeichen einstellen. TSV nutzt Tabulatoren automatisch. Excel-Blattindex 0 bezeichnet das erste Blatt. Datei auswählen oder fiktive Beispieldaten aktivieren (diese haben Vorrang vor dem Upload). Die Datensatzanzahl erscheint nach erfolgreichem Import.

## 2 · Spalten und Regeln

| Feld | Bedeutung |
|---|---|
| Ausgabe | Checkbox für die Übernahme |
| Quellfeld | Ursprünglicher Spaltenname |
| Klasse | Automatisch ermittelte Datenklasse |
| Treffer | Anzahl der Werte mit mindestens einem erkannten Muster |
| Maßnahme | Gewählte Transformation |
| Ausgabename | Neuer Spaltenname, eindeutig |
| Position | Reihenfolge im Export, kleinere Werte zuerst |
| Intervall | Breite numerischer Gruppen |
| Präfixlänge | Anzahl erhaltener Anfangszeichen (1–4) |

Klassen: Sensibel, Identifikator, indirekter Identifikator, numerisch und unbekannt. Die Zuordnung ist heuristisch, nicht abschließend.

Mehrere Felder auswählen, gemeinsame Maßnahme festlegen und anwenden. Alle auswählen übernimmt auch zuvor entfernte Felder mit Beibehalten; dies kann zu einer Exportsperre führen. Vorschläge zurücksetzen stellt die Ausgangsregeln wieder her. Reihenfolge wird numerisch gesetzt, nicht per Drag-and-drop.

### Transformationsmethoden

| Maßnahme | Beispiel / Wirkung |
|---|---|
| Entfernen | Spalte entfällt |
| Beibehalten | 120 bleibt 120 |
| Maskieren | Wert wird [MASKIERT] |
| Pseudonymisieren | ID wird HMAC-basierter DS_-Wert |
| Gruppieren | Alter 54 wird bei Breite 10 zu 50–59 |
| Generalisieren | 92318 wird bei Präfix 3 zu 923xx |
| Jahr extrahieren | 2026-12-15 wird 2026 |
| Ersetzen | Wert wird durch einen fiktiven deutschen Personennamen ersetzt, unabhängig vom ursprünglichen Datentyp |
| Bereinigen | Erkannte Textmuster werden maskiert; nicht erkannte Inhalte bleiben erhalten |

Pseudonymisieren ist keine Anonymisierung. Ersetzen ist keine allgemeine synthetische Datengenerierung.

Indirekte Identifikatoren für die Gruppenprüfung auswählen. Erkannte indirekte Identifikatoren in der Ausgabe müssen berücksichtigt werden, außer vollständig maskierte Felder. Die Prüfung betrachtet gemeinsame Wertekombinationen.

## 3 · Datenausgang

Ausgabeformat, Trennzeichen, Dateiname und Verwendungszweck festlegen. Transformationsvorlage speichern erzeugt JSON ohne Rohdaten, aber mit möglicherweise vertraulichen Spaltennamen. Version-2-Vorlagen laden die Feldregeln; übrige Projekt-/Exportoptionen müssen manuell eingestellt werden. Version-1-Vorlagen werden ebenfalls gelesen.

## 4 · Vorschau und Prüfung

Die ersten zehn Zeilen werden zunächst verdeckt angezeigt. Originalwerte bzw. transformierte Werte können separat bewusst eingeblendet werden. Rot markiert entfernte Spalten, Grün transformierte Spalten, neutral unveränderte Spalten. Die Farben zeigen keine Prüfung einzelner Zelländerungen. Vorschauwerte können vertraulich bleiben.

Der Prüfbereich zeigt Datensätze, Ausgabefelder, entfernte Felder und kleinste Gruppe. Fehler sperren den Export. Warnungen (z. B. keine mögliche Gruppenprüfung) erfordern besondere Aufmerksamkeit. Für beibehaltene numerisch interpretierbare Felder werden Summen und Fehlwerte verglichen.

## 5 · Exportfreigabe

Erst nach Prüfung von Zweck, Empfänger, Feldern und Restrisiken die Checkbox bestätigen. Ohne Zweck, Bestätigung oder bei technischen Sperrgründen ist kein Datenexport möglich. Der Prüfbericht kann auch bei gesperrtem Export heruntergeladen werden.

## Übung

Fiktive Beispieldaten aktivieren, Datenanalyse wählen, k=5 und Intervall 10 einstellen. Erwartet: 10 Zeilen, drei Ausgabefelder, zwei entfernte Felder, kleinste Gruppe 10, Umsatzsumme 1055. Mit k=20 muss der Export gesperrt werden. Nach jeder Konfigurationsänderung erneut prüfen.
