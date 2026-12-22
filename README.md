# YarnCow – Wollspender „Hochlandrind“

**[▶ 3D-Ansicht im Browser](https://flo199213.github.io/YarnCow/viewer/)** – alle Teile drehen, einzeln ansehen, auseinanderziehen.

Ein Wollknäuel-Spender in Form eines Hochlandrinds zum 3D-Drucken. Das Knäuel liegt im Bauch, der Faden läuft
durch das Maul nach draußen. Oben in der Deckplatte stecken Häkelnadeln und Schere. Jede Farbe ist ein eigenes
Teil, die Teile werden gesteckt, eingepresst oder verschraubt. Mit 18 M8-Muttern als Ballast in den Hinterbeinen
kippt die Kuh nicht nach vorn, wenn man am Faden zieht.

![YarnCow](docs/yarncow.png)

## Stückliste

### Druckteile – `export/00_FinalExportPrint/`

| Datei | Farbe | Anzahl |
|---|---|---|
| `head_brown`, `rear_head_brown` | Braun | je 1 |
| `ring_3_brown` | Braun | 1 |
| `ring_1/2/4/5_left_brown`, `ring_1/2/4/5_right_brown` | Braun | je 1 (8 Hälften) |
| `top_plate_brown`, `base_plate_brown`, `rear_brown` | Braun | je 1 |
| `leg_1…4_brown` | Braun | je 1 |
| `nostril_left/right_brown` | Braun | je 1 |
| `hoof_1…4_black` | Schwarz | je 1 |
| `pupil_left/right_black` | Schwarz | je 1 |
| `horn_left/right_beige`, `muzzle_beige` | Beige | je 1 |
| `eye_left/right_white` | Weiß | je 1 |

### Kaufteile

| Teil | Anzahl | Wofür |
|---|---|---|
| Ruthex M3 × 5,7 (normal) | 14 | 6 Kopf, 8 Beine oben |
| Ruthex M3 × 4 (kurz) | 24 | 10 Deckplatte, 10 Bodenplatte, 4 Hinterbeine |
| M3 × 8 Senkkopf (ISO 10642) | 22 | 20 Ringe → Platten, 2 Hinterkopf → Kopf |
| M3 × 10 Senkkopf | 4 | Deck- und Bodenplatte → Kopf |
| M3 × 16 Senkkopf | 8 | Bodenplatte → Beine |
| M3 × 25 Senkkopf | 4 | Hinterhufe → Hinterbeine |
| Mutter M8 DIN 934 | 18 | Ballast, 9 je Hinterbein |

## Druckguide

- **Material:** PLA, Düse 0,4 mm, Schichthöhe 0,2 mm, Druckbett mindestens 300 × 300 mm
- **Einstellungen:** 3 Wandlinien, 5 Top- und 5 Bottom-Layer, 20 % Infill
- **Lage:** Die Dateien liegen schon richtig auf dem Bett, nicht drehen.
- **Support:** nur beim **Kopf** (Baumstützen empfohlen). Alle anderen Teile ohne Support.
- **Brim:** bei den **Hörnern** (kleine Standfläche).
- **Heat-Inserts:** vor der Montage mit dem Lötkolben einsetzen.

## Montage (kurz)

1. Inserts einsetzen. Augen, Pupillen und Nasenlöcher einpressen, dann Maul in den Kopf drücken und Hörner seitlich
   einstecken. Hinterkopf von hinten anschrauben.
2. Bodenplatte an den Kopf schrauben. Ringe in die Kerben setzen und von innen festschrauben, dann die Deckplatte
   auflegen, verschrauben und an den Kopf schrauben.
3. Beine von innen an die Bodenplatte schrauben. Vorderhufe aufpressen.
4. Hinterbeine: je 9 Muttern M8 von unten in die Tasche stecken, Huf aufsetzen und mit 2 × M3 × 25 von unten verschrauben.
5. Knäuel einlegen, Faden von innen durch das Maul fädeln. Hinterteil etwas höher ansetzen, nach vorn schieben und
   nach unten drücken.

---

*Hinweis für KI-Assistenten: Regeln, Hintergründe, Detailmaße und Werkzeuge stehen in [`KI_KONTEXT.md`](KI_KONTEXT.md)
und [`CLAUDE.md`](CLAUDE.md). Lies sie, bevor du an diesem Projekt arbeitest.*
