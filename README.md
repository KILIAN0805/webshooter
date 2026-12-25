# Webshooter – 3D-Ansicht

Live: https://kilian0805.github.io/webshooter/

## MK4 (Stand 25.12.2026, abends)
- Unten: Messing-Gewindeeinsatz M3x5,7 in der Halterung (Loch 4,0 mm), Schraube M3x10 läuft frei durch den Abzug, mit Schraubensicherung leicht lose gesichert
- Oben: Schraube M3x14 von außen durch Wange und Langloch, Stoppmutter innen am Schieberarm (nicht festziehen)
- Schieber: Druckscheibe 9 mm, hinten greifen die Bettwände weit drüber; bei vollem Hub stecken noch 4,4 mm darunter. Rückwand 2,5 mm, Halterung insgesamt 1 mm länger als am Mittag
- Kopf vorne neu: ein Block, weich aus dem Flaschenbett herausgeformt, keine Keile, Stufen und Kanalreste mehr; Bettkante läuft bei x = -40 schräg aus statt mit Sprung
- Rückseite der Halterung plan
- Varianten (Umschalter): Armschale oder Gummiband (Stoffgummi 30 mm, 1 oder 2 geschlossene Tunnel, Band durchfädeln und zum Ring nähen), Haube mit oder ohne
- Quellcode: `quellcode/webshooter_mk4.py`, Export `quellcode/make_mk4.py` (`WS_CLOSURE=rast|gummi`, `WS_BAENDER=1|2`, `WS_HAUBE=0|1`)

## Neues Modell hinzufügen
1. Datei in den Ordner `modelle` hochladen (auf github.com: Ordner öffnen → „Add file“ → „Upload files“).
2. Fertig. Nach ca. 1 Minute steht sie auf der Seite oben in der Auswahl.

Erlaubt: Webshooter-Pakete von Claude (`.json`, alle Funktionen), eigene Teile als `.stl`, `.obj`, `.glb`.
Der Dateiname wird zum Namen in der Auswahl (`webshooter-mk2.json` → „Webshooter MK2“).
Das Modell mit dem höchsten Namen (z. B. MK2 vor MK1) wird beim Öffnen zuerst angezeigt.
Direkt-Link zu einem Modell: `…/webshooter/#webshooter-mk1-ohne-schrauben`

`modelle/liste.json` ist nur eine Reserve, falls GitHub die Ordnerliste mal nicht liefert.

## MK1: zwei Varianten
- **mit Schrauben:** 4× M3×8 und 2× M3×5, Linsenkopf (ISO 7380)
- **ohne Schrauben:** gedruckte Steckstifte (4× 8 mm, 2× 5 mm, Schaft 3,0 mm), von der Haube gegen Herausrutschen gesichert
- beide: Scharnierstift der Unterschale = 1,75-mm-Filament, ca. 11 cm lang, Enden leicht platt drücken
- Düse gemessen: Umfang 2,5 cm → 8 mm Durchmesser

## Downloads
Unter der Teileliste auf der Seite (Download-Symbol → Dateiformat wählen) und in der Detailansicht über „Herunterladen“: alle Druckteile der gewählten Version als STL, 3MF, STEP oder OBJ, der Zusammenbau als STEP und alles zusammen als ZIP.
Dateien liegen in `downloads/<modellname>/` (gemeinsame MK1-Druckteile in `downloads/mk1-druckteile/`), beschrieben in `dateien.json`.

## Quellcode
`quellcode/` enthält die CadQuery-Skripte: `webshooter_mk1.py` (Modell, alle Maße oben als Parameter),
`export_mk1.py` (Pakete für die 3D-Ansicht), `make_downloads.py` (Download-Dateien).

## MK2
Wie MK1, aber: längere, einteilige Zunge (Druckpunkt 70 statt 55 mm vor dem Handgelenk, Fingerweg ca. 19 mm, weniger Kraft nötig)
und eine Düsenblende vorne an der Haube. Wieder mit und ohne Schrauben.

## Website-Funktionen
- Reiter **Ansehen**: Ansicht, Explosion, Abzug, Farben (jedes Teil einfärben, nur eine Farbe zeigen), Werkzeuge (Schnitt, Messen, Arm und Hand, Versionen vergleichen), Teile, gemeinsame Notizen
- Reiter **Drucken**: Druckrechner (Teile auswählen, Gewicht, Zeit und Kosten werden addiert; abhaken, was gedruckt ist; Auswahl nach Filamentfarbe), Einstellungen, Downloads
- Reiter **Aufbau**: Montageanleitung Schritt für Schritt
- Teil antippen: Karte oben mit allen Infos und Optionen
- Notizen liegen in Firebase (eigenes Projekt webshooter-sync (Realtime Database, europe-west1), Pfad `webshooter/notizen`), alle sehen alle Notizen mit Autor
- Fotos an Notizen und Tests (werden verkleinert und in `webshooter/bilder` gespeichert)
- Testprotokoll pro Version (`webshooter/tests`), Übersicht über alle Versionen
- Abhaken im Druckrechner für alle gleich (`webshooter/gedruckt`)
- Druckreihenfolge: erst die Teile für den Funktionstest, nach Filamentfarbe sortiert
- Teilen-Knopf unten rechts im Bild: Link mit genau dieser Ansicht

## MK3 (7.12.2026)
- Echte Flaschenmaße (10-ml-Glasflasche): Glas Ø 25,5 × 46, Deckel Ø 23,6 × 21, Ring Ø 18,1 × 14, Hub 4 mm (Ø 15), Platte oval 30 × 15 × 2, Düse 23 mm
- 4 mm Hub statt 7, Schieber und Laschen ein Teil, Drehpunkt dicker, Zunge 5 mm weiter vom Arm, Unterschale kürzer und dünner
- Stiftlöcher: 3,25 mm (fest) und 3,5 mm (drehend), Plattenschlitz 2,4 mm, alles ohne Support druckbar
- Toleranz-Testteil zuerst drucken
- Haube optional, die Flasche rastet im Bett ein

## Neu auf der Website (9.12.2026)
- AR (Apple Quick Look): Webshooter in Originalgröße auf dem Tisch, mit Abdrück-Animation (Dateien in `ar/`, erzeugt mit `quellcode/make_ar.py`)
- Kraft-Rechner: Pumpenkraft von der Küchenwaage -> Kraft am Finger und Fingerweg
- Messen: Abstand oder Winkel (3 Punkte)
- Foto vom echten Druck halb durchsichtig über das Modell legen
- Offline nutzbar (Service Worker), lässt sich als App auf den Home-Bildschirm legen

## Ideen für später (noch nicht eingebaut)
Kommen erst nach dem MK3-Test rein, Kilian sagt Bescheid.
- Sicherung gegen versehentliches Auslösen (Schieber blockiert die Zunge)
- Schlitze für ein Klettband (gegen Wackeln, passt für verschiedene Arme)
- Sichtfenster für den Füllstand der Flasche
- Clip für eine Ersatzflasche
- Visier oder Halterung für einen Laserpointer
- Sound und Licht beim Schießen (Schalter unter der Zunge + Mikrocontroller)
- Ausklappbare Zunge (seitlich schwenkend, Scharnier vor den Rippen) – irgendwann viel später
