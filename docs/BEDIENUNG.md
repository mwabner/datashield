# Bedienungsanleitung (Version 0.4)

## Aufbau

Links stehen die sechs Schritte, unten die helle oder dunkle Darstellung und „Sitzung leeren“. Auf schmalen Bildschirmen wird daraus eine Leiste oben. Unter der Überschrift zeigt das Feldband je Feld: entfällt (schraffiert), wird verändert (türkis) oder bleibt (grau). Neuladen der Seite verwirft die Daten.

## 1 · Import

Datei wählen oder hineinziehen (bis 20 MiB, 500.000 Zellen). Format nach Dateiendung oder von Hand, dazu Zeichensatz, CSV-Trennzeichen und Excel-Blatt (0 = erstes). Alternativ „Beispieldaten laden“.

## 2 · Analyse

Felder nach Klasse mit vorgeschlagener Maßnahme. Profil Datenanalyse erhält Kennzahlen und pseudonymisiert IDs; KI-Datenschutz entfernt mehr und sperrt Pseudonymisieren, Ersetzen und Bereinigen. Ein Profilwechsel setzt die Feldregeln neu. Hier stehen auch Mindestgruppengröße k, Projektdomäne, Intervallbreite für alle Felder und „Vorlage laden“. Die Erkennung ist unvollständig.

## 3 · Feldregeln

Suche und Filter nach Klasse und Maßnahme. Mehrere Felder ankreuzen und gemeinsam ändern. Reihenfolge: am Griff ziehen oder Griff anwählen und Alt + Pfeiltaste. Rechts je Feld Ausgabename, Intervallbreite oder Präfixlänge und „In Gruppenprüfung einbeziehen“. „Vorschläge zurücksetzen“ stellt die Ausgangsregeln wieder her.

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

## 4 · Vorschau

Die ersten zehn Zeilen, zunächst verdeckt. Nach „Werte bewusst einblenden“: alter Wert grau, neuer Wert türkis, entfernte Werte rot durchgestrichen. Pseudonyme sind gekürzt; der volle Wert erscheint beim Darüberfahren. Vorschauwerte können vertraulich sein.

## 5 · Prüfung

Sperrgründe mit Sprung zum betroffenen Feld, kleinste Gruppe gegen k, Summen und Fehlwerte vorher und nachher. Der Prüfbericht lässt sich auch bei gesperrtem Export herunterladen.

## 6 · Export

Dateiname, Format, Verwendungszweck festlegen, dann bestätigen und herunterladen. Jede Änderung an Daten, Regeln, Ausgabe oder Zweck hebt die Bestätigung auf; Schritt 5 und 6 zeigen dann „veraltet, neu prüfen“. „Vorlage speichern“ sichert Regeln, Profil, Domäne, k, Gruppenfelder und Ausgabe ohne Werte, aber mit Spaltennamen. Vorlagen der Version 1 werden gelesen.

## Übung

Beispieldaten laden, k=5. Erwartet: 10 Zeilen, drei Ausgabefelder, zwei entfernte Felder, kleinste Gruppe 10, Umsatzsumme 1055. Mit k=20 ist der Export gesperrt.
