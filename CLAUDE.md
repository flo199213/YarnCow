# YarnCow – 3D-Druck-Projekt

Das Repo enthält eine Baugruppe aus mehreren Teilen für den 3D-Druck:
- eine **STEP-Datei** der gesamten Baugruppe
- nach **jeder Änderung** einen **3MF-Export jedes einzelnen Teils**

## Aktuelles Projekt: Wollspender „Hochlandrind“

**Zuerst lesen:** `KI_KONTEXT.md` (Vereinbarungen, Detailstand, Werkzeuge), `docs/VORGABE.md` (Anforderungen des Auftraggebers, Merkmal-Checkliste, Pflicht-Ablauf)
und das Referenzbild `docs/referenz/original.jpg` (maßgeblich ist nur die große Kuh in der Bildmitte).
Optische Übereinstimmung mit dem Bild ist gleichrangig mit Druckbarkeit und Montierbarkeit.
Vor jeder Rückmeldung an den Auftraggeber: Bildabgleich nach `docs/VORGABE.md` durchführen und dokumentieren.

## Grundregeln (verbindlich)

1. **Druckbett:** Jedes Teil muss auf ein 300 × 300 mm großes Druckbett passen.
2. **Ohne Support:** Alle Teile sind für den 3D-Druck optimiert und lassen sich ohne Support drucken
   (Überhänge ≤ 45°, Fasen statt Überhang-Rundungen auf der Druckbettseite, Brücken kurz halten,
   Bohrungen quer zur Druckrichtung als Tropfen- oder Rautenform).
3. **Eine Farbe = ein Teil:** Jede Farbe wird als eigenes Teil gedruckt. Die Teile werden danach
   passgenau eingepresst (mit Toleranz) oder verschraubt.
4. **Gewindeeinsätze:** Ruthex-Heat-Inserts M3 sind erlaubt, wo sie nötig sind.
5. **Schrauben:** M3 mit Senk- oder Linsenkopf sind erlaubt, wo sie nötig sind, aber so verbaut, dass man sie möglichst nicht sieht.
6. **Funktion & Optik:** Die Teile sollen funktionieren und auch gut aussehen.

## Rahmenbedingungen

- **Material:** PLA · **Düse:** 0,4 mm · **Schichthöhe:** 0,2 mm (Annahme)
- **Bauraum je Teil:** 300 × 300 mm Grundfläche; Höhe ebenfalls ≤ 300 mm (Annahme)
- **Wandstärken:** Vielfache der Linienbreite (0,45 mm), mindestens 1,2 mm, tragend ≥ 2,0 mm
- **Toleranzen (pro Seite):** Presspassung 0,15 mm · Schiebe-/Steckpassung 0,25 mm · lose Passung 0,3 mm
- **Farben (YarnCow, überall verbindlich):** Hufe schwarz, Hörner und Maul beige, Augen weiß, Pupillen schwarz, alles andere braun (`cad/params.py` COLORS); jede Farbe ist ein eigenes Teil

## Verbindungselemente

- **Ruthex M3 Heat Inserts:** normale (M3 × 5,7) und kurze (M3 × 4) Variante sind vorhanden.
  Bohrung Ø 4,0 mm, Tiefe = Insert-Länge + 1 mm, Wand um den Insert ≥ 1,6 mm.
  Werte bei Bedarf mit einem Testkörper prüfen.
- **Schrauben:** **Senkkopf bevorzugt** (ISO 10642, 90°, Kopf Ø 6,0 mm), fast alle Längen vorhanden.
  Linsenkopf (ISO 7380, Kopf Ø 5,7 × 1,65 mm) nur in 8 mm und 12 mm.
  Durchgangsbohrung Ø 3,4 mm. Schrauben möglichst unsichtbar setzen (Unterseite, Rückseite, verdeckt).

## Werkzeug & Ablauf

- **CAD:** CadQuery (Python), das Modell ist Code.
- **Ausgabe nach jeder Änderung:**
  - `export/step/` – Baugruppe als STEP (mit Farben)
  - `export/3mf/` – jedes Teil als eigene 3MF, **bereits in Druckausrichtung**
    (flach auf der Druckfläche, z = 0, ohne Support druckbar)
- **Prüfen vor jedem Commit:** Abmessungen jedes Teils gegen den Bauraum, Überhänge, Passungen.
- **Git:** direkt auf `main` committen und pushen.
