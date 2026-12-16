# YarnCow – Wollspender „Hochlandrind“

Wollknäuel-Spender in Form eines Hochlandrinds.

**Stand: Schritt 1 – Kopf.** Grundlage ist die Vorlage `cad/assets/kuh_vorlage.3mf` des Auftraggebers.
Kopf, Fell, Ohren, Schnauze und Hörner werden **1:1 aus dieser Vorlage** übernommen. Sie werden nur in
druckbare Einzelteile getrennt:
- Kopf mit Ohren und Fell, hinten eben abgeschlossen;
- Maul;
- zwei Hörner;
- zwei Augenknöpfe.

Der Körper folgt in Schritt 2, nach Freigabe durch den Auftraggeber (siehe `docs/VORGABE.md`).

![Vorlage gegen Teile](docs/vergleich/kopf_vorlage_vs_teile.png)

![Explosionsdarstellung](docs/vergleich/kopf_teile_explosion.png)

## Teile (Schritt 1)

| Teil | Farbe | Druckmaß (mm) | Drucklage | Verbindung |
|---|---|---|---|---|
| kopf | Holzbraun | 181 × 178 × 73 | ebene Rückseite aufs Bett | – |
| maul | Hellbeige | 45 × 63 × 28 | Rückseite aufs Bett | 2 Rautenzapfen am Kopf (Spiel 0,2 mm) |
| horn_links | Hellbeige | 26 × 35 × 54 | schräg, Zapfenende aufs Bett, **Brim** | Rautenzapfen in den Kopf (Spiel 0,2 mm) |
| horn_rechts | Hellbeige | 34 × 38 × 59 | wie links, **Brim** | wie links |
| auge_links / auge_rechts | Schwarz | Ø 8,6 × 5–6 | Flachseite aufs Bett | einpressen (0,15 mm) |

- **Maßstab:** Vorlage × 2,2. So passt im späteren Körper ein Knäuel Ø 110 × 160.
- **Faden:** Der Wollfaden aus der Vorlage ist entfernt. An seiner Stelle sitzt mitten im Lächeln ein
  Loch Ø 3. Die Fadenführung dahinter folgt in Schritt 2.
- **Stützkeile:** Unter überhängenden Strähnen sind auf der Rückseite 45°-Stützkeile angeformt
  (9,5 cm³, von vorn nicht sichtbar). Alle Teile drucken ohne Support.
- **Druckempfehlung Kopf:** 3 Wände, 10 % Gyroid, Naht „zufällig“.

## Dateien

| Pfad | Inhalt |
|---|---|
| `cad/assets/kuh_vorlage.3mf` | Vorlage des Auftraggebers (ganze Kuh, farbig) |
| `cad/kopf_import.py` | Zerlegung der Vorlage in Kopf, Maul, Hörner, Augen |
| `export/3mf/*.3mf` | Jedes Teil einzeln in Druckausrichtung, mit Farbe, volle Auflösung |
| `export/step/yarncow.step` | Baugruppe mit Farben (Netze als AP242-Tessellation; Kopf auf 350 000 Dreiecke ausgedünnt wegen der GitHub-Dateigrenze) |
| `export/pruefbericht.json` | Automatische Prüfung je Teil |
| `docs/VORGABE.md` | Vorgabe des Auftraggebers, Ablauf |
| `docs/vergleich/abgleich.md` | Abgleich Vorlage gegen Teile, bewusste Abweichungen |
| `cad/body.py`, `cad/tail.py` | Körper/Schwanz des alten Entwurfs, werden in Schritt 2 überarbeitet (derzeit nicht in der Baugruppe) |

## Prüfungen

- `build.py`: jedes Teil ist ein gültiger Einzelkörper und passt in 300 × 300 × 300 mm.
  - Kopf und Hörner: Schichtprüfung wie im Slicer (0,2 mm). Keine freien Inseln, größte freie
    Stelle ≤ 2,3 mm².
  - Maul und Augen: Überhang ≤ 0,3 mm².
- `tools/fit_check.py`: keine Durchdringung in Montagelage. Freie Fügewege für:
  - die Hörner seitlich;
  - das Maul nach vorn;
  - die Augen entlang ihrer Achse.

## Neu bauen

```bash
pip install -r requirements.txt
(cd tools/render && npm install)    # nur für die Renderings
python3 build.py                    # Teile prüfen + exportieren (ca. 2–3 min)
python3 tools/fit_check.py          # Passungen / Fügewege prüfen
```
