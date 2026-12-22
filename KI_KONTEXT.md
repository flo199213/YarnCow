# KI-Kontext – YarnCow

Diese Datei ist für KI-Assistenten (und Entwickler) gedacht. Die `README.md` ist bewusst kurz und nur für Anwender,
die nachdrucken wollen. Alles Weitere steht hier bzw. in den verlinkten Dateien.

## Zuerst lesen

1. `CLAUDE.md`: verbindliche Regeln (Bett 300 × 300, ohne Support, eine Farbe = ein Teil, Toleranzen, Ruthex, Schrauben).
2. `docs/VORGABE.md`: Anforderungen des Auftraggebers, Merkmal-Checkliste, Pflicht-Ablauf.
3. `docs/vergleich/abgleich.md`: Entwicklungsverlauf, Bildabgleich, bewusste Abweichungen, Kipp- und Montageprüfungen.

## Wichtige Vereinbarungen

- **Finale Druckdaten:** `export/00_FinalExportPrint/` (englische Dateinamen `<teil>_<farbe>.3mf`). Teile davon sind
  Exporte des Auftraggebers (u. a. Kopf, Hinterkopf, Bodenplatte, Hinterteil, Ringe): **nie überschreiben**.
  Eigene Varianten mit Suffix `_alternative` ablegen, bis der Auftraggeber sie als final übernimmt.
- **Beine/Hufe:** final seit 22.12.2026 (vorher „Alternative“). Erzeugt mit `tools/beine_final.py`; Oberseite und Gravur der
  Hinterbeine stammen aus den ursprünglich gedruckten Beinen im Git-Stand `ea4cfcd`. STEP: `export/step/beine_hufe/`.
- **Farben (überall verbindlich):** Hufe schwarz, Hörner und Maul beige, Augen weiß, Pupillen schwarz, alles andere braun.
- **Nicht automatisch verwenden:** `docs/Anpassungen.pptx`, Gemini-Bilder, `Vorlage_*`, `export/Eigener_Export/`, außer auf Anweisung.
- **Nach jeder Änderung:** Commit, 3MF-Export, STEP (`python3 tools/step_export.py`), Viewer (`docs/viewer/teile.json`,
  `docs/viewer/modelle/*.glb`) und – falls vorhanden – das private Artefakt der 3D-Ansicht anpassen.
- **GitHub Pages:** Quelle „Deploy from a branch“, `main`, Ordner `/docs`. `docs/index.html` leitet auf `docs/viewer/` weiter
  (`https://flo199213.github.io/YarnCow/viewer/`, Link in der README). `docs/.nojekyll` ist gesetzt. 3MF-Downloads liegen
  außerhalb von `docs/`; der Viewer lädt sie auf github.io direkt aus dem Repo (`dateiLink()` in `docs/viewer/index.html`).
- **README:** nur Anwender-Inhalt (Überschrift, Erklärung, Bild, Stückliste, Druckguide, Kurzanleitung). Details hierher.

## Koordinaten (Montagelage)

x nach vorn, y nach links, z nach oben. Boden z = −10, Fuge Bein/Huf z = 0, Beinoberseite z = 19.
Hinterbeine bei x = −144,32, y = ±52; Beinachse 12° nach außen und 3° nach hinten geneigt.

## Ballast Hinterbeine (Kurzfassung)

Je Hinterbein Wabentasche für 9 Muttern M8 DIN 934 (3 Stapel × 3 Lagen, folgt der Beinachse; Schlüsselweite 13 + 2 × 0,25).
Huf mit 2 × M3 × 25 Senkkopf von unten durch zwei Stapel in Ruthex M3 × 4 (Taschendecke); dritter Stapel mit Stift Ø 4,6
(Bein) bzw. Stützsäule (Huf). Kippwinkel nach vorn mit Ballast 34,2° (ohne 22,9°), Fadenzug bis zum Kippen ≈ 5,7 N.
Details und Prüfungen: `docs/vergleich/abgleich.md`, Abschnitt „Hinterbeine mit Ballast“; Montageweg: `tools/montage_muttern.py`.

## Teile (Detailstand)

| Teil | Farbe | Druckmaß (mm) | Drucklage | Verbindung |
|---|---|---|---|---|
| kopf | Braun | 181 × 178 × 73 | ebene Rückseite aufs Bett, **mit Stützen** | 4 × Ruthex M3 normal in der Rückseite; Fadenkanal Ø 8 mm von der Maultasche bis durch die Rückseite (Fase 1 mm) |
| hinterkopf | Braun | 67 × 87 × 24 | Ebene x = 0 aufs Bett, ohne Stützen | Vorlage des Auftraggebers; 2 × M3 von hinten (Senkung) in die Kopfrückseite; ankommende Fellform in Blender weich über die geraden Extrusionen nach unten auslaufen lassen, Extrusions-Riefen ausgeglättet, Überhang rechts ausgeglättet, linker Auslauf mit breiten weichen Strähnen, Unterkante weich bündig an den Rand der Kopf-Rückfläche angepasst (`tools/blender/hinterkopf_fell.py`) |
| maul | Beige | 46 × 64 × 38 | Zapfenende aufs Bett, ohne Stützen | an der Farbkante der Vorlage getrennt; Zapfen (8 mm) in die Kopftasche eingepresst (0,15 mm); Fadenöffnung Ø 8 mm in der Mundmitte mit gerundetem Rand; Grübchen an beiden Mundwinkeln; Nasenlöcher von hinten durchgebohrt |
| nasenloch_links / nasenloch_rechts | Braun | 11 × 6 × 10 | Rückseite aufs Bett (stehend) | Vorderseite = Original-Nasenloch; von hinten ins Maul einpressen (0,15 mm) und mit dem Schraubendreher bündig nach vorn drücken, dann Maul in den Kopf |
| horn_links / horn_rechts | Beige | 26 × 35 × 57 / 34 × 38 × 63 | Zapfenende aufs Bett, **Brim** | Zapfen = Hornquerschnitt (1,6 mm schlanker, 8 mm), seitlich in die Kopftasche gesteckt (0,2 mm Spiel) |
| auge_links / auge_rechts | Weiß | 11,2 × 14,4 × 5,1 | Rückseite aufs Bett | weißes ovales Auge (nach Foto), in die Kopftasche gepresst (0,15 mm); vorn Mulde für die Pupille und Zapfen = Glanzpunkt |
| pupille_links / pupille_rechts | Schwarz | 8,0 × 12,4 × 2,8 | Rückseite aufs Bett | ovale Pupille, zur Nase versetzt, in die Mulde des weißen Auges gepresst (0,15 mm); Zapfen kommt bündig durch |
| ring_3 | Braun | 124 × 146 × 19 | Vorderseite aufs Bett (Laschen oben) | außen leichtes Fell, oben/unten bündig mit den Platten; Überblattung mit den Platten; 4 Laschen innen, je M3 × 8 Senkkopf in die Platte |
| ring_1/2/4/5_links/rechts | Braun | 121 × 79 × 19 / 123 × 76 × 19 | Vorderseite aufs Bett (Laschen oben) | Ringhälften, 15° bzw. 7,5° schräg; außen Fell, bündig mit den Platten; je 2 Laschen innen (oben/unten), M3 × 8 Senkkopf in die Platte |
| deckplatte | Braun | 181 × 64 × 28 | Oberseite aufs Bett | von unten gekerbt, halb über die Ringe gesetzt (0,3 mm Spiel); 10 × Ruthex M3 kurz für die Ringlaschen; 2 × M3 × 10 in den Kopf |
| bodenplatte | Braun | 181 × 138 × 51 | Unterseite aufs Bett | von oben gekerbt (Ringe liegen halb versenkt), 4 Hüften ohne dünne Stege; 10 × Ruthex M3 kurz für die Ringlaschen; 2 × M3 × 10 in den Kopf, 8 × M3 × 16 in die Beine |
| hinterteil | Braun | 130 × 116 × 10 | Rückseite aufs Bett | schlanke Kontur (gerade – S-Kurve – Rundung – S-Kurve – gerade); Schwalbenschwanz, einschieben + absenken |
| bein_1, bein_2 (vorn) | Braun | 43 × 39 × 25 | Oberseite aufs Bett | Schnittstelle zur Bodenplatte und Gravur VL/VR unverändert; nach unten weich nach vorn gezogen (Kippsicherheit); je 2 × Ruthex M3 normal, Zapfen zum Huf; `00_FinalExportPrint/leg_1/2_brown.3mf`, STEP in `export/step/beine_hufe/` |
| huf_1, huf_2 (vorn) | Schwarz | 41 × 39 × 10 | Oberseite aufs Bett | Hufspitze 9 mm nach vorn, angedeutete Klaue vorn (Spalt von der Sohle breit bis zur Fuge schmal auslaufend, Kanten R 0,6); Sohlenrundung R 4, Rundung R 0,5 oben, Fase 0,5 am Steckloch wie hinten; auf den Beinzapfen pressen (0,15 mm); `00_FinalExportPrint/hoof_1/2_black.3mf`, STEP in `export/step/beine_hufe/` |
| bein_3, bein_4 (hinten) | Braun | 37 × 39 × 19 | Oberseite aufs Bett | Oberseite, Kanten, Gravur HL/HR und Ruthex-Bohrungen 1:1 vom ursprünglich gedruckten Bein; von unten Wabentasche für **9 Muttern M8 DIN 934** (SW 13 × 6,5; 3 Stapel × 3 Lagen, folgt der Beinachse), Huf mit **2 × M3 × 25 Senkkopf** von unten durch zwei Mutternstapel verschraubt (verdrehsicher), dafür 2 × Ruthex M3 kurz in der Taschendecke; Stift Ø 4,6 im dritten Stapel als Montagehilfe; `00_FinalExportPrint/leg_3/4_brown.3mf` |
| huf_3, huf_4 (hinten) | Schwarz | 38 × 39 × 10 | Oberseite aufs Bett | Ballasttasche für die unterste Mutternlage (+ 2 mm der zweiten), Stützstift Ø 4,6 (im Druck Säule bis zur Decke), 2 Senkungen für M3 × 25 von unten; Klaue vorn (etwas schwächer, Kanten R 0,6); `00_FinalExportPrint/hoof_3/4_black.3mf`, STEP in `export/step/beine_hufe/` |

### Stückliste Verbindungselemente (alter Stand, aktuelle Liste in der README)

| Teil | Menge | Wo |
|---|---|---|
| M3 × 10 Senkkopf (ISO 10642) | 4 | Laschen von Deck- und Bodenplatte → Kopf |
| M3 × 16 Senkkopf | 8 | Bodenplatte → Beine (von innen aus dem Wollraum) |
| M3 × 8 Senkkopf | 20 | Ringlaschen → Boden- und Deckplatte (von innen aus dem Wollraum) |
| Ruthex M3 normal (× 5,7) | 12 | 4 Kopf, 8 Beine |
| Ruthex M3 kurz (× 4) | 20 | 10 Bodenplatte, 10 Deckplatte (Ringlaschen) |

### Montage (ausführlich)

1. Bodenplatte mit der Lasche an den Kopf schrauben.
2. Ring 3 und die acht Ringhälften von oben in die Kerben der Bodenplatte setzen und unten innen durch
   die Laschen in die Bodenplatte schrauben (10 × M3 × 8).
3. Deckplatte von oben auf die Ringe setzen, von innen durch die oberen Laschen nach oben schrauben
   (10 × M3 × 8) und mit der Lasche an den Kopf schrauben (langer Schraubendreher, von hinten durch das Fass).
4. Beine von innen anschrauben, Hufe aufpressen. Maul in die Kopftasche drücken, Hörner seitlich
   in ihre Taschen stecken.
5. Knäuel einlegen. Hinterteil 9,5 mm höher ansetzen, nach vorn schieben, nach unten drücken.

- **Faden:** Loch Ø 3 mitten im Lächeln; die Fadenführung folgt später.
- **Kopf mit Stützen:** Der Kopf hat keine angeformten Stützkeile mehr und wird mit Slicer-Stützen gedruckt
  (Baumstützen empfohlen). Alle anderen Teile drucken ohne Support.
- **Druckempfehlung:** Kopf mit 3 Wänden, 10 % Gyroid, Naht „zufällig“. Ringe, Platten und Beine mit
  4 Wänden, 20 % Füllung.

## 3D-Ansicht im Browser (`docs/viewer/`)

`docs/viewer/index.html` zeigt die ganze Baugruppe oder einzelne Teile:
- Teileliste mit Farbe; Klick wählt ein Teil (Infos, 3MF-Download), Doppelklick zeigt nur dieses Teil;
- Augensymbol blendet ein/aus, „nur diese“ zeigt eine Gruppe (Kopf, Körper, Beine);
- Explosionsansicht (Schieberegler oder Knopf „Auseinander“, Taste E): Hörner, Augen, Maul, Beine und Hufe fahren entlang ihrer Montagerichtung heraus; Menü über den Menüknopf (☰) rechts in der Kopfzeile oder Taste M zu einer einzeiligen Leiste einklappbar;
- Ansichten Schräg/Vorne/Seite/Hinten/Oben/Unten, automatisches Drehen.

Öffnen (Browser laden keine Dateien über `file://`):

```bash
python3 -m http.server          # im Repo-Ordner
# dann http://localhost:8000/docs/viewer/ aufrufen
```

Die Modelle (`docs/viewer/modelle/*.glb`, Montagelage, Kopf auf 300 000 Dreiecke ausgedünnt) und
`docs/viewer/teile.json` erzeugt `build.py` bei jedem Lauf neu. three.js liegt unter `docs/viewer/lib/` (MIT-Lizenz),
die Seite funktioniert also auch ohne Internet.

## Dateien

| Pfad | Inhalt |
|---|---|
| `cad/assets/kuh_vorlage.3mf` | Vorlage des Auftraggebers (ganze Kuh, farbig) |
| `cad/kopf_import.py` | Zerlegung der Vorlage in Kopf, Maul, Hörner, Augen |
| `cad/koerper.py` | Ringe, Platten, Hinterteil, Beine, Hufe (Schritt 2) |
| `export/3mf/*.3mf` | Jedes Teil einzeln in Druckausrichtung, mit Farbe, volle Auflösung |
| `export/step/yarncow.step` | Baugruppe mit Farben (Netze als AP242-Tessellation; Kopf auf 350 000 Dreiecke ausgedünnt wegen der GitHub-Dateigrenze) |
| `export/step/yarncow_kopf.step` | Teilbaugruppe Kopf mit Farben in Montagelage: kopf, hinterkopf, maul, horn_links/rechts, auge_links/rechts, pupille_links/rechts, nasenloch_links/rechts |
| `export/step/teile/<teil>.step` | jedes Teil einzeln in Druckausrichtung wie die 3MF (Platten, Beine, Hufe, Hinterteil exakt; Netzteile als Tessellation, Kopf auf 600 000 Dreiecke ausgedünnt) — erzeugt mit `python3 tools/step_export.py` (Kopf, Maul, Hörner aus der Blender-Bearbeitung) |
| `export/pruefbericht.json` | Automatische Prüfung je Teil |
| `docs/viewer/` | 3D-Ansicht im Browser mit Explosionsmodus |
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
