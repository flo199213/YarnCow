# YarnCow – Wollspender „Hochlandrind“

Wollknäuel-Spender in Form eines Hochlandrinds: Holzoptik-Käfig aus Rippen, Deckbrett mit Köchern für
Häkelnadeln und Schere, zotteliger Kopf mit Hörnern und Maul, Schwanz mit Haarbüschel.

![Ansicht](export/preview/yarncow_schraeg_vorne.png)

| Vorne | Seite | Hinten |
|---|---|---|
| ![](export/preview/yarncow_vorne.png) | ![](export/preview/yarncow_seite.png) | ![](export/preview/yarncow_hinten.png) |

## Eckdaten

- **Innenraum für die Wolle:** Ø 113 mm × 160 mm (Vorgabe Ø 110 × 160)
- **Gesamtmaß:** ca. 340 × 230 × 247 mm (L × B × H, mit Hörnern und Schwanz)
- **Material:** PLA, Düse 0,4 mm, Schicht 0,2 mm
- **Alle Teile:** passen auf 300 × 300 mm und drucken **ohne Support**.
  Die 3MF-Dateien liegen bereits in Druckausrichtung.
- **Kopf = Deckel:** Der Kopf wird von oben auf eine konische Schwalbenschwanzführung der Frontplatte
  geschoben und verkeilt sich selbst. Zum Wolle-Wechseln zieht man ihn nach oben ab; die Frontplatte hat
  eine Öffnung von Ø 114 mm.
- **Faden durchs Maul:** Ein 2,2 mm schmaler, senkrechter Schlitz im Kopf liegt verdeckt in einer Lücke
  des Bartfells. Er läuft von der Kopfunterseite bis zum rechten Maulwinkel, und die Kerbe im Maul setzt
  ihn fort. Der Faden muss nicht abgeschnitten werden (siehe Montage, Schritt 7).

## Dateien

| Pfad | Inhalt |
|---|---|
| `export/step/yarncow.step` | Gesamte Baugruppe mit Farben und Teilenamen (STEP AP242). Konstruktionsteile als exakte B-Rep. Kopf und Schwanz als volle Dreiecksnetze (AP242-Tessellation). |
| `export/3mf/*.3mf` | Jedes Teil einzeln, in Druckausrichtung, mit Farbe |
| `export/pruefbericht.json` | Automatische Prüfung je Teil: Druckmaß, Überhang, Brücken, Volumen |
| `export/preview/` | Renderings |
| `cad/` | CadQuery-Modell (Parameter in `cad/params.py`) |
| `build.py` | Baut alle Teile, prüft sie und exportiert STEP, 3MF und Bilder |
| `tools/fit_check.py` | Kollisions- und Fügeweg-Prüfung aller Teile in Montagelage |
| `tools/oh_report.py` | Listet Überhang- und Brückenstellen eines Teils |

## Teileliste und Farben

| Teil | Anz. | Farbe | Druckmaß (mm) | Druckhinweis |
|---|---|---|---|---|
| boden | 1 | Holzbraun | 176 × 90 × 23 | flach |
| frontplatte | 1 | Holzbraun | 134 × 148 × 13 | flach, Führung nach oben |
| rueckplatte | 1 | Holzbraun | 126 × 130 × 8 | flach |
| deckbrett | 1 | Holzbraun | 176 × 56 × 22 | kopfüber (Sichtseite aufs Bett) |
| rippe_1 … 4 | 4 | Holzbraun | 129 × 124 × 16 | flach |
| bein_1 … 4 | 4 | Holzbraun | 36 × 36 × 40 | kopfüber |
| huf_1 … 4 | 4 | Dunkelbraun | 33 × 33 × 12 | Sohle aufs Bett |
| kopf | 1 | Holzbraun | 83 × 198 × 154 | aufrecht. Empfehlung: 3 Wände, 10 % Gyroid, Naht „zufällig“ |
| schwanz | 1 | Holzbraun | 54 × 70 × 134 | aufrecht, Büschel unten |
| maul | 1 | Hellbeige | 47 × 83 × 43 | Rückseite aufs Bett |
| horn_links / horn_rechts | 2 | Hellbeige | 26 × 46 × 79 | stehend, Wurzel aufs Bett |
| auge_links / auge_rechts | 2 | Schwarz | 12 × 12 × 11 | Zapfen aufs Bett |

Allgemein reichen 3 Wände und 15 % Infill. Die Rippen und Platten profitieren von 4 Wänden.

## Stückliste Verbindungselemente

| Teil | Anz. | Wo |
|---|---|---|
| Senkkopf M3 × 10 (ISO 10642) | 4 | Boden → Front-/Rückplatte (von unten) |
| Senkkopf M3 × 16 | 4 | Boden → Beine (von innen aus der Wiege, versenkt) |
| Senkkopf M3 × 12 | 4 | Front-/Rückplatte → Deckbrett (2×); Rückplatte → Schwanz (2×, von innen) |
| Ruthex M3 kurz (M3 × 4) | 5 | Laschen der Front- und Rückplatte (4×), Deckbrett vorne (1×) |
| Ruthex M3 normal (M3 × 5,7) | 7 | Beine (4×), Deckbrett hinten (1×), Schwanz (2×) |

Alle Schrauben sitzen unsichtbar: unter dem Boden, in der Wiege unter der Wolle, hinter dem Kopf oder
hinter dem Schwanz. Steckverbindungen ohne Schrauben: Hufe, Hörner, Augen und Maul (Presspassung
0,15 mm pro Seite) sowie Rippen in Boden und Deckbrett.

## Montage

1. **Gewindeeinsätze** einschmelzen: Laschen der Front- und Rückplatte, Deckbrett (vorne kurz, hinten
   normal), Beine (oben), Schwanz (Anlagefläche).
2. **Hufe** auf die Beine pressen. Die Beine von innen durch die Wiege mit M3 × 16 an den Boden schrauben.
3. **Schwanz** von innen mit 2 × M3 × 12 an die Rückplatte schrauben. Das ist einfacher, solange die
   Platte noch lose ist.
4. **Rippen** in die Nuten des Bodens stellen. **Front- und Rückplatte** mit den Laschen in den Boden
   stecken und von unten mit 4 × M3 × 10 verschrauben.
5. **Deckbrett** auf Rippen und Platten setzen und durch die Front- und Rückplatte mit 2 × M3 × 12
   verschrauben. Die hintere Schraube verdeckt der Schwanz, die vordere der Kopf.
6. **Kopf ausstatten:** Maul mit seinen Rautenzapfen einpressen, Hörner auf die Ø 10-Zapfen pressen,
   Augen einpressen. Bei Bedarf einen Tropfen Kleber verwenden.
7. **Wolle einlegen und Faden einfädeln:** Knäuel in den Käfig legen und das Fadenende durch die
   Frontöffnung nach vorne führen. Den Kopf über der Führung ansetzen und den Faden senkrecht unter den
   rechten Maulwinkel (von vorn gesehen links) halten. Dann den Kopf nach unten schieben: Der Faden gleitet
   im Schlitz nach oben und tritt am Maulwinkel aus.
8. Zum **Nachfüllen** den Kopf nach oben abziehen. Der Faden löst sich dabei von selbst aus dem Schlitz.

## Prüfungen (automatisch in `build.py` / `tools/fit_check.py`)

- Jedes Teil: gültiger, geschlossener Einzelkörper; Druckmaß ≤ 300 × 300 × 300 mm.
- Überhänge über 45° (Messgrenze 47,5° wegen Tessellierung): Konstruktionsteile 0 mm².
  Bei Kopf und Schwanz bleiben nur verstreute Rundungen von Strähnenspitzen, je Stelle ≤ 3,5 mm²;
  das ist ohne Support druckbar.
- Brücken nur an Sacklöchern der Gewindeeinsätze (Ø 4 mm). Werkzeugköcher, Hornbohrung, Rautenlöcher
  im Maul und der Fadenschlitz enden spitz (45°).
- Bohrungen quer zur Druckrichtung als Tropfenform.
- Keine Durchdringung zwischen Teilen in Montagelage. Kopf (nach oben), Hörner, Maul und Augen lassen
  sich kollisionsfrei auf ihrem Fügeweg abziehen.

## Neu bauen

```bash
pip install -r requirements.txt
(cd tools/render && npm install)    # nur für die Renderings
python3 build.py                    # alle Teile prüfen + exportieren
python3 tools/fit_check.py          # Passungen / Fügewege prüfen
```
