# YarnCow – Wollspender „Hochlandrind“

Wollknäuel-Spender in Form eines Hochlandrinds, nachgebaut nach `docs/referenz/original.jpg`.
Fass aus fünf Holzringen, Deckbrett mit Köchern für Häkelnadeln und Schere, zotteliger Kopf aus
geschnitzt wirkenden Bandsträhnen mit dicken Hörnern, großen Ohren und hellem Maul, langer Haarschwanz.
Bildabgleich: `docs/vergleich/` (Gegenüberstellung und Checkliste).

![Ansicht](export/preview/yarncow_schraeg_vorne.png)

| Vorne | Seite | Hinten |
|---|---|---|
| ![](export/preview/yarncow_vorne.png) | ![](export/preview/yarncow_seite.png) | ![](export/preview/yarncow_hinten.png) |

## Eckdaten

- **Innenraum für die Wolle:** Ø 116–140 mm (Fassform) × 160 mm (Vorgabe Ø 110 × 160)
- **Gesamtmaß:** ca. 338 × 205 × 262 mm (L × B × H, mit Hörnern, Ohren und Schwanz)
- **Material:** PLA, Düse 0,4 mm, Schicht 0,2 mm
- **Alle Teile:** passen auf 300 × 300 mm und drucken **ohne Support**.
  Die 3MF-Dateien liegen bereits in Druckausrichtung.
- **Kopf = Deckel:** Der Kopf wird von oben auf vier konische Schwalbenschwanz-Schienen der Frontplatte
  geschoben und verkeilt sich in der Endlage. Zum Wolle-Wechseln zieht man ihn nach oben ab.
  Die Frontplatte hat eine Öffnung von Ø 112 mm.
- **Faden aus der Maulmitte:** Der Faden tritt durch ein Loch (Ø 2,6 mm) mitten im Lächeln aus.
  Dahinter liegt in der Maulrückwand eine Spirale (1¼ Windungen), die den Faden in der Mitte hält.
  Von außen ist nur das kleine Loch zu sehen. Zum Einfädeln muss der Faden nicht abgeschnitten werden
  (siehe Montage, Schritt 8).

## Dateien

| Pfad | Inhalt |
|---|---|
| `export/step/yarncow.step` | Gesamte Baugruppe mit Farben und Teilenamen (STEP AP242). Konstruktionsteile als exakte B-Rep; Kopf, Maul, Ohren und Schwanz als Dreiecksnetze (AP242-Tessellation). |
| `export/3mf/*.3mf` | Jedes Teil einzeln, in Druckausrichtung, mit Farbe |
| `export/pruefbericht.json` | Automatische Prüfung je Teil: Druckmaß, Überhang, Brücken, Volumen |
| `export/preview/` | Renderings |
| `docs/VORGABE.md` | Anforderungen, Merkmal-Checkliste, Pflicht-Ablauf |
| `docs/vergleich/` | Gegenüberstellung mit dem Referenzbild und Abgleich-Checkliste |
| `cad/` | CadQuery-Modell (Parameter in `cad/params.py`; Kopf: `head.py`, `headcore.py`, `fur.py`, `ribbon.py`) |
| `build.py` | Baut alle Teile, prüft sie und exportiert STEP, 3MF und Bilder |
| `tools/fit_check.py` | Kollisions- und Fügeweg-Prüfung aller Teile in Montagelage |
| `tools/compare.py` | Render aus der Blickrichtung des Referenzbilds und Gegenüberstellung |
| `tools/oh_report.py` | Listet Überhang- und Brückenstellen eines Teils |

## Teileliste und Farben

| Teil | Anz. | Farbe | Druckmaß (mm) | Druckhinweis |
|---|---|---|---|---|
| boden | 1 | Holzbraun | 176 × 68 × 12 | flach |
| frontplatte | 1 | Holzbraun | 148 × 136 × 13 | flach, Schienen nach oben |
| rueckplatte | 1 | Holzbraun | 148 × 135 × 8 | flach |
| deckbrett | 1 | Holzbraun | 186 × 64 × 24 | kopfüber (Sichtseite aufs Bett) |
| ring_1 … 5 | 5 | Holzbraun | bis 144 × 156 × 16 | flach, größere Seite aufs Bett |
| bein_1 … 4 | 4 | Holzbraun | 45 × 46 × 42 | Hüfte oben |
| huf_1 … 4 | 4 | Dunkelbraun | 45 × 47 × 26 | Sohle aufs Bett |
| kopf | 1 | Holzbraun | 78 × 145 × 202 | aufrecht. Empfehlung: 3 Wände, 10 % Gyroid, Naht „zufällig“ |
| ohr_links / ohr_rechts | 2 | Holzbraun | 94 × 78 × 9 | flach, Innenseite oben |
| schwanz | 1 | Holzbraun | 59 × 73 × 110 | aufrecht, Büschel unten |
| maul | 1 | Hellbeige | 58 × 77 × 45 | Rückseite aufs Bett |
| horn_links / horn_rechts | 2 | Hellbeige | 55 × 53 × 80 | stehend, Wurzel aufs Bett |
| auge_links / auge_rechts | 2 | Schwarz | 11 × 11 × 17 | Zapfen aufs Bett |

Allgemein reichen 3 Wände und 15 % Infill. Ringe und Platten profitieren von 4 Wänden.
Kopf, Ohren und Schwanz enthalten bereits angeformte 45°-Stützkeile unter den Strähnenspitzen
(Teil des Modells, kein Slicer-Support).

## Stückliste Verbindungselemente

| Teil | Anz. | Wo |
|---|---|---|
| Senkkopf M3 × 12 (ISO 10642) | 8 | Boden → Front-/Rückplatte (4×, von unten); Front-/Rückplatte → Deckbrett (2×); Rückplatte → Schwanz (2×, von innen) |
| Senkkopf M3 × 16 | 8 | Boden → Beine (2 je Bein, von innen aus der Wiege, versenkt) |
| Ruthex M3 kurz (M3 × 4) | 5 | Füße der Front- und Rückplatte (4×), Deckbrett vorne (1×) |
| Ruthex M3 normal (M3 × 5,7) | 11 | Beine (8×), Deckbrett hinten (1×), Schwanz (2×) |

Die Schrauben sitzen unter dem Boden, in der Wiege unter der Wolle, hinter dem Kopf und hinter dem
Schwanz. Sichtbar bleibt nur der versenkte Kopf der hinteren Deckbrett-Schraube oben an der Rückplatte.
Ohne Schrauben gesteckt: Hufe, Hörner, Augen, Maul, Ohren (Presspassung 0,15 mm pro Seite), Ringe in
Boden und Deckbrett, Kopf auf den Schienen.

## Montage

1. **Gewindeeinsätze** einschmelzen: Füße und Laschen von Front- und Rückplatte, Deckbrett (vorne kurz,
   hinten normal), Beine (oben), Schwanz (Anlagefläche).
2. **Hufe** auf die Beine pressen. Die Beine von innen durch die Wiege mit 2 × M3 × 16 je Bein an den
   Boden schrauben.
3. **Schwanz** von innen mit 2 × M3 × 12 an die Rückplatte schrauben, solange die Platte noch lose ist.
4. **Ringe** in die Nuten des Bodens stellen. **Front- und Rückplatte** in den Boden stecken und von unten
   mit 4 × M3 × 12 verschrauben.
5. **Deckbrett** auf Ringe und Platten setzen und durch Front- und Rückplatte mit 2 × M3 × 12 verschrauben.
6. **Kopf ausstatten:** Maul mit den Rautenzapfen in die Tasche schieben. Hörner auf die Zapfen pressen,
   Ohren von außen einstecken, Augen einpressen. Bei Bedarf einen Tropfen Kleber verwenden.
7. **Wolle einlegen:** Knäuel in das Fass legen und das Fadenende durch die Frontöffnung nach vorn führen.
8. **Faden einfädeln:** Bei abgenommenem Maul den Faden von unten durch den Schlitz in der Kopfunterseite in
   den Kanal des Kopfes legen (der Schlitz ist von vorn nicht sichtbar). Am Maul den Faden von unten in die Spirale der Rückwand einführen und mit
   1¼ Drehungen in die Mitte bringen. Dann von unten durch den feinen Schlitz unter dem Loch ins Lächeln drücken und das Maul
   einstecken. Den Kopf von oben auf die Schienen schieben, bis er fest sitzt.
9. Zum **Nachfüllen** den Kopf nach oben abziehen. Der Faden kann im Maul bleiben.

## Prüfungen (automatisch in `build.py` / `tools/fit_check.py`)

- Jedes Teil: gültiger, geschlossener Einzelkörper; Druckmaß ≤ 300 × 300 × 300 mm.
- Überhänge über 45° (Messgrenze 47,5° wegen Tessellierung): Konstruktionsteile 0 mm².
  Kopf, Ohren und Schwanz werden zusätzlich wie im Slicer Schicht für Schicht geprüft:
  Jede 0,2-mm-Schicht muss auf der Schicht darunter aufliegen. Ergebnis: keine freien Inseln,
  größte freie Stelle < 1 mm².
- Brücken nur an Sacklöchern der Gewindeeinsätze. Köcher, Hornbohrung, Rautenlöcher und Taschen
  enden spitz (45°).
- Keine Durchdringung zwischen Teilen in Montagelage. Kollisionsfreie Fügewege: der bestückte Kopf nach
  oben, Hörner, Maul, Augen, Ohren und Schwanz.
- Bildabgleich nach `docs/VORGABE.md`: `docs/vergleich/abgleich.md`.

## Neu bauen

```bash
pip install -r requirements.txt
(cd tools/render && npm install)    # nur für die Renderings
python3 build.py                    # alle Teile prüfen + exportieren
python3 tools/fit_check.py          # Passungen / Fügewege prüfen
```
