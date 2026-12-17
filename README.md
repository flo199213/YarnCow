# YarnCow – Wollspender „Hochlandrind“

Wollknäuel-Spender in Form eines Hochlandrinds.

**Stand: Schritt 2 – Körper.** Der Kopf aus Schritt 1 (Vorlage `cad/assets/kuh_vorlage.3mf`, 1:1) bleibt
unverändert. Neu dazugekommen sind (Stand 16.12.2026, 3. Änderung: Endringe geteilt und schräg, Deckplatte von unten verschraubt):
- 5 Ringe;
- Deck- und Bodenplatte;
- das steckbare Hinterteil (Schwalbenschwanz);
- 4 zweiteilige Beine.

Details und Montageprüfung: `docs/vergleich/abgleich.md`.

![Foto gegen Modell](docs/vergleich/vergleich.png)

## Teile

| Teil | Farbe | Druckmaß (mm) | Drucklage | Verbindung |
|---|---|---|---|---|
| kopf | Holzbraun | 181 × 178 × 73 | ebene Rückseite aufs Bett, **mit Stützen** | 4 × Ruthex M3 normal in der Rückseite |
| maul | Hellbeige | 45 × 64 × 36 | Zapfenende aufs Bett, **Stützen nur an der verdeckten Rückseite** | an der Farbkante der Vorlage getrennt; Zapfen (8 mm) in die Kopftasche eingepresst (0,15 mm); Fadenöffnung Ø 3,2 in der Mundmitte |
| horn_links / horn_rechts | Hellbeige | 26 × 35 × 57 / 34 × 38 × 63 | Zapfenende aufs Bett, **Brim** | Zapfen = Hornquerschnitt (1,6 mm schlanker, 8 mm), seitlich in die Kopftasche gesteckt (0,2 mm Spiel) |
| auge_links / auge_rechts | Schwarz | Ø 8,6 × 5–6 | Flachseite aufs Bett | einpressen |
| ring_2 … ring_4 | Holzbraun | bis 131 × 146 × 18 | flach | unten 2 × Ruthex M3 kurz; oben 2 × Senkung für die Schraube in die Deckplatte |
| ring_1_links/rechts, ring_5_links/rechts | Holzbraun | 128 × 81 × 18 | flach | Endringe zweigeteilt, Hälften 15° schräg; je 1 × Ruthex kurz unten, 1 × Senkung oben |
| deckplatte | Holzbraun | 181 × 64 × 28 | Oberseite aufs Bett | 10 × Ruthex M3 kurz von unten (Schrauben von innen durch die Ringe, oben keine Köpfe), 2 × M3 × 10 in den Kopf |
| bodenplatte | Holzbraun | 181 × 123 × 45 | Unterseite aufs Bett | 10 × M3 × 12 in die Ringe, 2 × M3 × 10 in den Kopf, 8 × M3 × 16 in die Beine |
| hinterteil | Holzbraun | 148 × 134 × 12 | Rückseite aufs Bett | Schwalbenschwanz, einschieben + absenken |
| bein_1 … bein_4 | Holzbraun | 37 × 38 × 30 | Oberseite aufs Bett | je 2 × Ruthex M3 normal, Zapfen zum Huf |
| huf_1 … huf_4 | Dunkelbraun | 38 × 39 × 12 | Oberseite aufs Bett | auf den Beinzapfen pressen (0,15 mm) |

### Stückliste Verbindungselemente

| Teil | Menge | Wo |
|---|---|---|
| M3 × 10 Senkkopf (ISO 10642) | 14 | 10 × Ring → Deckplatte (von innen), 4 × Laschen → Kopf |
| M3 × 12 Senkkopf | 10 | Bodenplatte → Ringe (von unten) |
| M3 × 16 Senkkopf | 8 | Bodenplatte → Beine (von innen) |
| Ruthex M3 kurz (× 4) | 20 | 10 Ringe unten, 10 Deckplatte |
| Ruthex M3 normal (× 5,7) | 12 | 4 Kopf, 8 Beine |

### Montage

1. Bodenplatte mit der Lasche an den Kopf schrauben.
2. Deckplatte umgedreht hinlegen, Ringe 2–4 und die vier Endring-Hälften einsetzen und von innen
   (durch den offenen Ring) in die Deckplatte schrauben.
3. Diese Einheit von oben auf die Bodenplatte setzen, von unten verschrauben, Lasche der Deckplatte an den
   Kopf schrauben (langer Schraubendreher, von hinten durch das Fass).
4. Beine von innen anschrauben, Hufe aufpressen. Maul in die Kopftasche drücken.
5. Knäuel einlegen. Hinterteil 9,5 mm höher ansetzen, nach vorn schieben, nach unten drücken.

- **Faden:** Loch Ø 3 mitten im Lächeln; die Fadenführung folgt später.
- **Kopf mit Stützen:** Der Kopf hat keine angeformten Stützkeile mehr und wird mit Slicer-Stützen gedruckt
  (Baumstützen empfohlen). Alle anderen Teile drucken ohne Support.
- **Druckempfehlung:** Kopf mit 3 Wänden, 10 % Gyroid, Naht „zufällig“. Ringe, Platten und Beine mit
  4 Wänden, 20 % Füllung.

## 3D-Ansicht im Browser (`viewer/`)

`viewer/index.html` zeigt die ganze Baugruppe oder einzelne Teile:
- Teileliste mit Farbe; Klick wählt ein Teil (Infos, 3MF-Download), Doppelklick zeigt nur dieses Teil;
- Augensymbol blendet ein/aus, „nur diese“ zeigt eine Gruppe (Kopf, Körper, Beine);
- Explosionsansicht (Schieberegler oder Knopf „Auseinander“, Taste E), Teile schweben leicht;
- Ansichten Schräg/Vorne/Seite/Hinten/Oben/Unten, automatisches Drehen.

Öffnen (Browser laden keine Dateien über `file://`):

```bash
python3 -m http.server          # im Repo-Ordner
# dann http://localhost:8000/viewer/ aufrufen
```

Die Modelle (`viewer/modelle/*.glb`, Montagelage, Kopf auf 300 000 Dreiecke ausgedünnt) und
`viewer/teile.json` erzeugt `build.py` bei jedem Lauf neu. three.js liegt unter `viewer/lib/` (MIT-Lizenz),
die Seite funktioniert also auch ohne Internet.

## Dateien

| Pfad | Inhalt |
|---|---|
| `cad/assets/kuh_vorlage.3mf` | Vorlage des Auftraggebers (ganze Kuh, farbig) |
| `cad/kopf_import.py` | Zerlegung der Vorlage in Kopf, Maul, Hörner, Augen |
| `cad/koerper.py` | Ringe, Platten, Hinterteil, Beine, Hufe (Schritt 2) |
| `export/3mf/*.3mf` | Jedes Teil einzeln in Druckausrichtung, mit Farbe, volle Auflösung |
| `export/step/yarncow.step` | Baugruppe mit Farben (Netze als AP242-Tessellation; Kopf auf 350 000 Dreiecke ausgedünnt wegen der GitHub-Dateigrenze) |
| `export/pruefbericht.json` | Automatische Prüfung je Teil |
| `viewer/` | 3D-Ansicht im Browser mit Explosionsmodus |
| `docs/VORGABE.md` | Vorgabe des Auftraggebers, Ablauf |
| `docs/vergleich/abgleich.md` | Abgleich Vorlage gegen Teile, bewusste Abweichungen |
| `cad/body.py`, `cad/tail.py` | alter Entwurf, nicht Teil der Baugruppe |

## Prüfungen

- `build.py`: jedes Teil ist ein gültiger Einzelkörper und passt in 300 × 300 × 300 mm.
  - Kopf und Hörner: Schichtprüfung wie im Slicer (0,2 mm). Keine freien Inseln, größte freie
    Stelle ≤ 2,3 mm².
  - Augen: Überhang ≤ 0,3 mm². Maul: Sichtseite überhangfrei; die verdeckte Rückseite
    (steckt in der Kopftasche) braucht Stützen vom Druckbett (≈ 260 mm²).
- `tools/fit_check.py`: keine Durchdringung in Montagelage. Freie Fügewege für:
  - die Hörner seitlich;
  - das Maul nach vorn;
  - die Augen entlang ihrer Achse;
  - Ringe, Deckplatte, Beine, Hufe;
  - das Hinterteil (anheben, dann nach hinten).

## Neu bauen

```bash
pip install -r requirements.txt
(cd tools/render && npm install)    # nur für die Renderings
python3 build.py                    # Teile prüfen + exportieren (ca. 2–3 min)
python3 tools/fit_check.py          # Passungen / Fügewege prüfen
```
