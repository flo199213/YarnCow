# YarnCow – Wollspender „Hochlandrind“

Wollknäuel-Spender in Form eines Hochlandrinds.

**Stand: Schritt 2 – Körper.** Der Kopf aus Schritt 1 (Vorlage `cad/assets/kuh_vorlage.3mf`, 1:1) bleibt
unverändert. Neu dazugekommen sind:
- 5 Ringe;
- Deck- und Bodenplatte;
- das steckbare Hinterteil (Schwalbenschwanz);
- 4 zweiteilige Beine.

Details und Montageprüfung: `docs/vergleich/abgleich.md`.

![Foto gegen Modell](docs/vergleich/vergleich.png)

## Teile

| Teil | Farbe | Druckmaß (mm) | Drucklage | Verbindung |
|---|---|---|---|---|
| kopf | Holzbraun | 181 × 178 × 73 | ebene Rückseite aufs Bett, **Stützen an den Ohren** | 4 × Ruthex M3 normal in der Rückseite |
| maul | Hellbeige | 45 × 63 × 28 | Rückseite aufs Bett | 2 Rautenzapfen am Kopf |
| horn_links / horn_rechts | Hellbeige | 26 × 35 × 54 / 34 × 38 × 59 | Zapfenende aufs Bett, **Brim** | Rautenzapfen in den Kopf |
| auge_links / auge_rechts | Schwarz | Ø 8,6 × 5–6 | Flachseite aufs Bett | einpressen |
| ring_1 … ring_5 | Holzbraun | bis 131 × 146 × 18 | flach | je 4 × Ruthex M3 kurz, mit den Platten verschraubt |
| deckplatte | Holzbraun | 181 × 64 × 28 | Oberseite aufs Bett | 10 × M3 × 12 in die Ringe, 2 × M3 × 10 in den Kopf |
| bodenplatte | Holzbraun | 181 × 123 × 45 | Unterseite aufs Bett | 10 × M3 × 12 in die Ringe, 2 × M3 × 10 in den Kopf, 8 × M3 × 16 in die Beine |
| hinterteil | Holzbraun | 148 × 134 × 12 | Rückseite aufs Bett | Schwalbenschwanz, einschieben + absenken |
| bein_1 … bein_4 | Holzbraun | 37 × 38 × 30 | Oberseite aufs Bett | je 2 × Ruthex M3 normal, Zapfen zum Huf |
| huf_1 … huf_4 | Dunkelbraun | 38 × 39 × 12 | Oberseite aufs Bett | auf den Beinzapfen pressen (0,15 mm) |

### Stückliste Verbindungselemente

| Teil | Menge |
|---|---|
| M3 × 12 Senkkopf (ISO 10642) | 20 |
| M3 × 10 Senkkopf | 4 |
| M3 × 16 Senkkopf | 8 |
| Ruthex M3 kurz (× 4) | 20 (Ringe) |
| Ruthex M3 normal (× 5,7) | 12 (4 Kopf, 8 Beine) |

### Montage

1. Bodenplatte mit dem Flansch an den Kopf schrauben.
2. Ringe von oben einsetzen, von unten verschrauben.
3. Deckplatte auflegen, verschrauben, Flansch an den Kopf schrauben (langer Schraubendreher, von hinten).
4. Beine von innen anschrauben, Hufe aufpressen.
5. Knäuel einlegen. Hinterteil 9,5 mm höher ansetzen, nach vorn schieben, nach unten drücken.

- **Faden:** Loch Ø 3 mitten im Lächeln; die Fadenführung folgt später.
- **Kopf mit Stützen an den Ohren:** Hinter den Ohren gibt es keine angeformten Stützkeile mehr. Im Slicer
  Stützen nur an den Ohren setzen (Stützenblocker/-maler, Baumstützen). Der Rest druckt ohne Support.
- **Druckempfehlung:** Kopf mit 3 Wänden, 10 % Gyroid, Naht „zufällig“. Ringe, Platten und Beine mit
  4 Wänden, 20 % Füllung.

## Dateien

| Pfad | Inhalt |
|---|---|
| `cad/assets/kuh_vorlage.3mf` | Vorlage des Auftraggebers (ganze Kuh, farbig) |
| `cad/kopf_import.py` | Zerlegung der Vorlage in Kopf, Maul, Hörner, Augen |
| `cad/koerper.py` | Ringe, Platten, Hinterteil, Beine, Hufe (Schritt 2) |
| `export/3mf/*.3mf` | Jedes Teil einzeln in Druckausrichtung, mit Farbe, volle Auflösung |
| `export/step/yarncow.step` | Baugruppe mit Farben (Netze als AP242-Tessellation; Kopf auf 350 000 Dreiecke ausgedünnt wegen der GitHub-Dateigrenze) |
| `export/pruefbericht.json` | Automatische Prüfung je Teil |
| `docs/VORGABE.md` | Vorgabe des Auftraggebers, Ablauf |
| `docs/vergleich/abgleich.md` | Abgleich Vorlage gegen Teile, bewusste Abweichungen |
| `cad/body.py`, `cad/tail.py` | alter Entwurf, nicht Teil der Baugruppe |

## Prüfungen

- `build.py`: jedes Teil ist ein gültiger Einzelkörper und passt in 300 × 300 × 300 mm.
  - Kopf und Hörner: Schichtprüfung wie im Slicer (0,2 mm). Keine freien Inseln, größte freie
    Stelle ≤ 2,3 mm².
  - Maul und Augen: Überhang ≤ 0,3 mm².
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
