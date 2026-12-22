# Änderung (18.12.2026) – Horn rechts: Keil oben hinten an der Wurzel gehört zum Horn

![Keil am Horn](horn_rechts_keil.png)

Vorgabe: Die glatte Fläche oben hinten an der Wurzel von Horn rechts (zwischen Zackennaht, Unterkante des Fellwulstes
und Falte, Skizze des Auftraggebers) gehört zum Horn. Trennfläche, Zapfen und Tasche um den nötigen Betrag nach innen. Rand sauber entlang der klaren Kanten.

Umsetzung in Blender (überarbeitet: Kante sauber an Falte und Wulst statt an der Zackennaht):
- `tools/blender/horn_keil.py`: Hornfläche wächst über die Zacken der alten Naht hinweg (Kanten ≤ 20°) bis zu den klaren
  Kanten: Unterkante des Fellwulstes und Faltenlinie (Ebene aus der Skizze, Streifen 1,5 mm davor / 1 mm dahinter bis zur
  Faltenkante, Knick ≤ 45°); eingeschlossene Kopfinseln gehören zum Horn. 68 mm² neu am Horn.
  Wände und ebene Kappe in gleicher Richtung n um **5,6 mm** nach innen (die saubere Kante reicht in der Spitze unter
  dem Wulst 5,55 mm über die alte Trennfläche). Parameter: `cad/assets/blender/horn_rechts_keil.json`.
- Anschnitt unten: unveränderte Ebene. Zapfen SW 16, 15 mm, gleiche Form und gleiche Seitenlage (`ZAPFEN_UC`), um 5,6 mm
  entlang n versetzt (passt mit 1,6 mm Randabstand).
- Kopf: `kopf_horn_tauschen.py`, `kopf_ohr_ergaenzen.py` (für Horn rechts nur Band 3 mm um die neuen Flächen,
  `ZONE_BAND_FUER=hornT`), `kopf_taschen.py` (Tasche 16,44 mm tief, Restwand ≥ 2,25 mm).
- Prüfung: Kopf Rand 1 / nicht mannigfaltig 4 wie vorher; Horn rechts geschlossen. Kopfseite Horn links unverändert
  (0 abweichende Dreiecke). Keine neuen Überschneidungen Horn/Kopf. Horn links nicht geändert.

# Änderung 8 (17.12.2026) – Horn links (von vorne) entlang der Übergangskante getrennt – Zwischenstand

![Trennung](horn_trennung_links_vorne.png)

Vorgabe: Schnitte auf der Außenhülle folgen ausschließlich den Kurven des Modells (keine Schnittebene),
innen möglichst eine Ebene; Kopfarbeiten mit einem Modellierwerkzeug. Erst das linke Horn (von vorne gesehen,
im Modell `horn_rechts`), noch ohne Zapfen und ohne Druckabflachung.

Umsetzung mit Blender (`tools/blender/horn_trennen.py`):
- Die Hornfläche der Vorlage wird ab einem Punkt auf dem Horn gesammelt, ohne über Kanten mit mehr als 15° Knick
  zu gehen. Sie endet damit genau an der Kehle zum Fell bzw. Ohr (Ergebnis bei 12° und 18° identisch).
- Innen: Ausgleichsebene durch die Wurzelkante, kurze Wände (bis ±4 mm) bis zu einer ebenen Kappe.
  Der Ohransatz unter dem Horn ist mit einer Dreiecksfläche geschlossen.
- Das Horn ist damit die Hornoberfläche der Vorlage von der Kante bis zur Spitze, ohne Naht. Der bisher am Kopf
  verbliebene braune Hornrest gehört jetzt zum Horn.
- Noch nicht in `build.py` übernommen: Zapfen, Druckfläche und Einbau folgen nach Freigabe.
  Zwischenstand: `cad/assets/blender/horn_rechts_getrennt.stl`.

---

# Änderung 7 (17.12.2026) – Rippen verschraubt, bündig im Fell, Hinterteil, Kopf hinten

![vorher / nachher](aenderung_7.png)

| Vorgabe | Umsetzung |
|---|---|
| Alle Rippen bleiben mit M3-Senkkopf und Heat-Inserts verschraubt | Jede Ring(hälfte) hat innen auf der Rückseite oben und unten eine Lasche (4 mm stark, bei \|y\| = 25). Dort sitzt je eine M3 × 8 Senkkopf von innen aus dem Wollraum, in Ruthex M3 kurz in der Boden- bzw. Deckplatte. Insgesamt sind es 20 Schrauben und 20 Einsätze. Von außen ist keine Schraube zu sehen. Die Steckzapfen aus Änderung 6 entfallen. |
| Hinterteil schlanker: gerade – S-Kurve – Rundung – gerade | Neue Kontur: oben und unten gerade in Plattenbreite, dann mit weicher S-Kurve in eine Ellipse (58 × 50). Statt 134 mm ist das Hinterteil jetzt 116 mm breit und statt 12 nur 10 mm stark. |
| Rippen 2, 3, 4 oben/unten bündig mit den Platten, schön ins Fell modelliert | Der Ringradius wird zu den Platten hin mit einem weichen Minimum (8 mm Übergang) begrenzt. Die Rippe endet so genau an der Plattenober- bzw. -unterkante, und die Fellrillen laufen über die Rundung weiter, ohne geraden Schnitt. |
| Hörner gerade abschneiden, unten leicht flach, keine Hornreste am Kopf | Erster Versuch (senkrechte Trennebene am Fellende, Kragen um den Hornansatz) hat die Außenform am Übergang verändert und wurde **zurückgenommen**. Die Hörner sind wieder auf dem Stand von Änderung 5/6. Neuer Vorschlag folgt nach Freigabe. |
| Ringreste seitlich hinten am Kopf durch Fell ersetzen, Rückfläche nicht verkleinern | Die dünnen Klingen neben der Rückfläche (\|y\| 33–39) sind mit einem Abstandsfeld geschlossen (Radius 5,5 mm) und weich in die Umgebung überblendet. Darauf liegen senkrechte Strähnenrillen. Die ebene Rückfläche bei x = 0 bleibt unverändert. |
| Dünne Stege an der Bodenplatte entfernen | Die Hüftbögen sind jetzt an den schrägen Ringflanken (0,3 mm Spiel) begrenzt statt an festen x-Grenzen. So bleiben keine 1–1,5 mm dünnen Stege mehr zwischen den Ringkerben. |

**Druck:** Ringe, Platten, Hinterteil, Beine und Hufe sind überhangfrei. Die Ringe liegen mit der Vorderseite auf dem Bett,
die Laschen zeigen nach oben.

**Prüfung:** `build.py` ALLE OK, STEP 86 MB. `tools/fit_check.py` ALLE PASSUNGEN OK: keine Durchdringung, Hörner
wie bisher, Deckplatte und jeder Ring einzeln frei nach oben, Hinterteil, Maul, Augen,
Beine und Hufe wie bisher.

---

# Änderung 6 (17.12.2026) – Rippen gerundet, Platten versenkt, Beine höher, Fell auf den Rippen

![Referenz / vorher / nachher](aenderung_6.png)

| Vorgabe | Umsetzung |
|---|---|
| Rippe 2 und 4 auch zweigeteilt und schräg, von oben eine schöne Rundung über alle 5 Rippen | Ringe 1, 2, 4 und 5 sind jetzt zweigeteilt. Die Hälften stehen 15° / 7,5° / 0° / −7,5° / −15° schräg (senkrechte Drehachse bei \|y\| = 20), die Außenseiten weichen also nach vorn bzw. hinten aus. Von oben ergibt sich ein gleichmäßiger Fächer. |
| Deck- und Bodenplatte halb in den Rippen versenkt, mit Toleranz | Überblattung: An jeder Kreuzung bleiben 4 mm Platte und 4 mm Ring (je halbe Stärke). Deckplatte z 137–145, Bodenplatte z 19–27; innen bündig mit der Ringabflachung, der Wollraum bleibt Ø 110. Die Kerben in den Platten folgen den schrägen Hälften. Spiel: 0,3 mm in der Breite, 0,25 mm an der Plattenkante, 0,1 mm in der Höhe. Die Ringe brauchen keine Schrauben mehr: Sie liegen in den Kerben der Bodenplatte und werden von der Deckplatte gehalten. Die Ringhälften haben oben und unten je einen Zapfen (15 × 6 × 2,6 mm) in einer Tasche der Platte (0,25 mm Spiel), damit sie nicht seitlich herausrutschen. |
| Beine höher und weiter außen ansetzen, schräger nach außen; nicht länger | Beinachse bei \|y\| = 52 statt 40, Spreizung 12° statt 6°. Der Hüftsockel der Bodenplatte setzt das Bein entlang der gespreizten Achse bis z ≈ 52 fort, mit runder Kuppe vor den Rippen (wie im Foto); an der Trennfuge gibt es keinen Knick. Das Beinteil (Bein + Huf) ist mit 29 mm kürzer als vorher (36 mm). Der Körper sitzt dafür 16 mm tiefer, das sichtbare Bein ist also etwa so lang wie bisher. Die Beinschrauben sitzen weiter innen und werden aus dem Wollraum gesetzt: kein Loch auf der Kuppe. |
| Leichtes Fell auf der Außenseite der Rippen | Flache Strähnenrillen am Umfang entlang: Strähnen 4,6 mm breit, bis 0,6 mm tief, leicht gewellt, dazu feine Haarlinien. Die Rillen werden entlang des Umfangs tiefer und flacher, sodass sich Strähnen scheinbar teilen und zusammenlaufen. An den Fasen laufen sie aus. Im Druck liegen sie an der senkrechten Wand, Flankenneigung höchstens 37°: stützfrei. |

Außerdem: Die Unterseite des Hinterteils ist jetzt bündig mit der Bodenplatte. Sonst würde es beim
Abziehen an der höher liegenden Bodenzunge hängen bleiben.

**Prüfung:** `build.py` ALLE OK. Alle Ringhälften, Platten, Beine und Hufe sind ohne Überhang.
`tools/fit_check.py` ALLE PASSUNGEN OK: keine Durchdringung. Montage: Bodenplatte an den Kopf, Ringe von oben
in die Kerben, Deckplatte von oben. Rückwärts sind Deckplatte und jeder Ring einzeln frei nach oben,
Hinterteil, Beine und Hufe wie bisher.

---

# Änderung 5 (17.12.2026) – Hörner unten sauber, seitlich gesteckt

![vorher / nachher](aenderung_5.png)

| Vorgabe | Umsetzung |
|---|---|
| Hörner unten sauber, Form läuft bis zum Anschlussstück aus, Struktur unten einheitlich | **Ursache:** Die Hornwurzel war aus y-Schnitten zusammengesetzt, unten an der engsten Stelle zum Ohr flach abgeschnitten, an der Wurzel als Kreis. Daher kamen die Facetten, Lappen und die glatte Unterseite. **Jetzt:** Querschnitte senkrecht zur Hornmittellinie, alle 0,5 mm. Übernommen wird die Hornoberfläche der Vorlage, wo sie Hornform hat (hornfarben oder höchstens 0,8 mm vom Hornprofil entfernt). Wo Ohr oder Fell ansetzen, wird ergänzt: das Profil des ersten rundum sauberen Schnitts mit seinen Rillen, glatt an Lage und Größe angepasst. Daraus entsteht ein Loft, der kurz vor der Biegung unter die Vorlage taucht (keine Kante). Die Unterseite trägt dieselben Längsrillen wie oben. |
| Angepasste Hornkörper aus dem Kopf schneiden, seitlich steckbar mit Toleranz | Der Zapfen ist der Hornquerschnitt an der Trennebene, 1,6 mm schlanker und 8 mm lang, gerade in Steckrichtung (mittlere Hornachse der ersten 8 mm, nahezu seitlich). Die Hornwurzel liegt mit einer Schulter am Kopf an. Aus dem Kopf entfernt: das Horn mit 0,2 mm Spiel, die Zapfentasche mit 0,2 mm Spiel und der Fügeweg über 9 mm. Der alte Rautenzapfen entfällt. |

**Prüfung:** `build.py` ALLE OK. Schichtprüfung der Hörner: keine freien Inseln, größte freie Stelle 0,6 mm².
Standfläche je Horn etwa 100 mm², mit Brim drucken. `tools/fit_check.py`: keine Durchdringung, beide Hörner frei
entgegen der Steckrichtung (Zapfenlänge + 1 mm).

**Grenzen:**
- Die Fellsträhnen der Vorlage, die über der Hornwurzel liegen, bleiben am Kopf. Ihre Kanten sind dünn (unter 1 mm), wie in der Vorlage.
- Rechts sieht man an der Unterseite nahe der Wurzel einen weichen Übergang zwischen übernommener und ergänzter Fläche.

---

# Änderung 4 (17.12.2026) – Fellnaht, Maulkante, Mundöffnung

![vorher / nachher](aenderung_4.png)

| Kritik | Ursache | Umsetzung |
|---|---|---|
| Harter Schnitt im gespiegelten Fell | Der Ersatzbereich umfasste alle Links/Rechts-Unterschiede (72 cm³) und war an einer Boxfläche (x = 30) abgeschnitten. | Ersatz nur im Band des Ringrests (x ≤ 18, z 18–122). Nahe der Oberfläche werden exakte Abstandsfelder (libigl) beider Seiten über 6 mm weich überblendet, im Übergang zusätzlich lokal geglättet. Keine Kante mehr sichtbar. |
| Maul mit einem Stück Fell ausgeschnitten | Trennung als geglättetes Prisma statt entlang der bemalten Kante | Getrennt wird jetzt Spalte für Spalte in Steckrichtung n, an der Farbkante der Vorlage (Farbe der nächstgelegenen Oberfläche). Die glatte, teils braun bemalte Kugelunterseite über dem Luftspalt gehört zum Maul. Fellsträhnen, die über den Maulrand fallen, bleiben am Kopf. |
| Fadenloch eckig ausgeschnitten/aufgefüllt | Der Fadenansatz der Vorlage war abgeschnitten, das Loch quer hineingebohrt. | Die Mundfurche ist zwischen u = −12 und u = +3,5 aus zwei sauberen Querschnitten neu geformt (Loft, weich ausgeblendet). In der Mundmitte sitzt eine runde Öffnung (Ø 3,2) mit 1 mm gerundetem Rand, dahinter der Fadenkanal durch Maul und Zapfen. |

**Druck:** Die Sichtseite des Mauls ist überhangfrei. Die Rückwand steigt ab dem Zapfenrand mit 40° an.
Übrig bleiben rund 260 mm² Überhang auf der verdeckten Rückseite, die in der Kopftasche steckt; dort
braucht der Slicer Stützen vom Druckbett. Der Kopf wird wie bisher mit Stützen gedruckt.

**Montageprüfung:** Das Maul lässt sich 30 mm entlang n frei einschieben. Alle Passungen OK, keine Durchdringung.

**Grenzen:**
- Unten in der Kehlfalte (nur von unten sichtbar) liegen einige kleine braune Flecken der Vorlagenbemalung auf dem Maul.
- In der Mundfurche bleiben neben der Öffnung kleine Wülste.
- Ein Versuch, die Nähte mit Blender (Glätten mit Vertexgruppe) zu bereinigen, erzeugte Spitzen an den
  Booleschen Kanten. Verwendet werden deshalb die Abstandsfeld-Verfahren.

---

# Änderung 3 (16.12.2026) – Kopf-Rückseite, Maul, Endringe

![Änderungen](aenderung_3.png)

| Vorgabe | Umsetzung |
|---|---|
| Ringrest am Kopf entfernen, durch Fell wie daneben ersetzen, Übergänge glatt, Rückseite nicht durchstoßen | Der Ringrest der Vorlage liegt auf der linken Kopfseite (+y, x 0–16, z 22–120). Er ist durch das gespiegelte Fell der rechten Seite ersetzt. Abstandsfelder beider Seiten sind über 4 mm weich überblendet. Die Rückseite x = 0 bleibt eben; die Druckfläche wird dabei nur seitlich größer. |
| Ergänzten Support entfernen | Alle angeformten Stützkeile sind entfernt. Der Kopf wird mit Slicer-Stützen gedruckt. |
| Maul ohne Riefen, glatt wie die Vorlage; Steckteil nur innen; Tasche im Kopf mit Presspassung | Die Riefen kamen von der gezackten Farbgrenze, die als gerades Prisma geschnitten wurde, und von 0,2 mm Spiel außen. Jetzt gilt: Die Trennwand liegt 0,5 mm außerhalb der beigen Silhouette, ist geglättet und hat 2° Konus. Kopf und Maul stoßen an der Oberfläche spaltlos aneinander, sichtbar ist nur die Vorlagenoberfläche. Hinten hat das Maul einen 8 mm langen Zapfen. Die Kopftasche hat dafür 0,15 mm Spiel pro Seite (Presspassung). Die alten Rautenzapfen am Kopf entfallen. |
| Vorderster und hinterster Ring zweigeteilt und schräg montiert, Bodenplatte anpassen | Ring 1 und 5 bestehen aus je zwei Hälften. Jede Hälfte ist flach gedruckt und um 15° um eine senkrechte Achse bei \|y\| = 20 gedreht. Vorn weichen die Außenseiten nach vorn zum Kopf aus, hinten nach hinten (Draufsicht wie die Skizze). Die Ringe 2–4 rücken dafür etwas zusammen (−54,5 / −89,5 / −124,5). Hüftbögen und Beine sitzen in der neuen, keilförmigen Lücke; die Bögen folgen der schrägen Ringfläche. |
| Ringe von unten an die Deckplatte schrauben | Die Ruthex-Einsätze (kurz) sitzen jetzt in der Deckplatte. Die Schraube kommt von innen durch den Ring (Senkung an der Ring-Innenseite). Oben auf der Deckplatte sind keine Schraubenköpfe mehr. Die Bodenplatte bleibt von unten verschraubt. |

**Montageprüfung:** keine Durchdringung. Freie Wege:
- Deckplatte samt Ringen gemeinsam nach oben aus der Bodenplatte;
- jeder Ring nach unten von der Deckplatte;
- Beine, Hufe, Hinterteil, Maul, Hörner, Augen.

Montagereihenfolge siehe README.

---

# Abgleich Schritt 2 – Körper, Platten, Hinterteil, Beine (Stand 16.12.2026)

Grundlage: Vorgabe des Auftraggebers für Schritt 2 (`docs/VORGABE.md`, markiertes Bild
`docs/referenz/schritt2_markiert.jpg`). Der Kopf aus Schritt 1 bleibt unverändert. Einzige Ergänzung am Kopf:
4 Bohrungen für Ruthex M3 in der ebenen Rückseite, an denen die Platten angeschraubt werden.
Vom Körper der Vorlage-3MF wird nichts übernommen.

![Foto gegen Modell](vergleich.png)


## Maul neu getrennt (exakter Schnitt an der Farbgrenze), Maul-Körper und Kopftasche

- Naht: geglättete Farbgrenze der Original-3MF, Dreiecke exakt entlang der Linie geteilt (`tools/blender/maul_naht.py`);
  Unterseite in die Kante zum Fell gelegt, Ausfransungen der Bemalung geschlossen, beige bemalte Bartsträhnen entfernt.
  Ansichten: `maul_naht/`.
- Körper (`tools/blender/maul_koerper.py`): Wand hinter der Naht konisch 45° nach innen (liegt im Material, entformbar),
  Maul ab 1,6 mm hinter der Naht 0,25 mm zurückgesetzt, Zapfen 8–12,7 mm (Umriss 4 mm innen), Tasche im Kopf
  +0,15 mm (Presspassung), 0,5 mm tiefer. Mundfurche und Fadenkanal Ø3,2 unverändert aus dem bisherigen Maul übernommen.
- Kopf: nur bis 35 mm um die Nahtmitte ausgetauscht (dort dreieckgleich mit der Vorlage); Hörner/Ohren/Augen unverändert.
- Prüfung: Maul geschlossen/mannigfaltig, 64,6 cm³; keine Überschneidung Maul/Kopf; Steckweg frei;
  Kopfwand um die Tasche ≥ 2,02 mm; Überhänge Maul 2031 mm² (wie bisher 2014 mm², Mundschlitz/Nüstern der Vorlage),
  Rückseite ohne Stützen. Ansichten/Schnitte: `maul_koerper/`.

## Umsetzung der Vorgabe

| Vorgabe | Umsetzung |
|---|---|
| 5 Ringe, je ein Teil, Mitte etwas größer, hinten kleiner | Außenradien 67 / 71 / 73 / 71 / 67 mm, Profil 18 breit × 8 dick, flach liegend gedruckt |
| breite Aussparungen oben/unten für Deck- und Bodenplatte | Nut 64,5 mm breit (Platte 64 + 2 × 0,25), oben z ≥ 146, unten z ≤ 18 |
| Platten von oben bzw. unten mit den Ringen verschraubt | je Ring 2 × M3-Senkkopf pro Platte, Ruthex kurz im Ring |
| Hinterteil steckbar, Schwalbenschwanz gefast, Aussparung | Deck- und Bodenplatte enden hinten in einem Schwalbenschwanz (Hals 9, Kopf 13, Länge 7, Fase 1). Das Hinterteil hat passende Nuten mit 0,25 mm Spiel, Einlauffasen und eine Tasche unter der oberen Nut |
| Hinterteil höher ansetzen, waagrecht einschieben, nach unten drücken | 9,5 mm höher ansetzen, nach vorn schieben, absenken. Danach ist das Teil formschlüssig verriegelt (Prüfung: 3 mm nach hinten ohne Anheben → 113 mm³ Überdeckung) |
| Beine zweiteilig, gepresst, nach außen gespreizt, unten dicker | Bein + Huf (schwarz), Pressfitzapfen Ø 12 (0,15 mm). Spreizung 6° seitlich / 3° längs, r 17 → 18,6 → 19,6 |
| Rundung unten, kleine Rundung an der Teilung | Sohle R 4, Kante am Bein unten R 2 |
| Bodenplatte flach gedruckt, dicke Erhebungen in den Ecken zwischen den Ringen, ihrer Form folgend | 4 Hüftsockel (runder Beinansatz mit Kuppel plus Steg in der Lücke zwischen Ring 1/2 bzw. 4/5, der Ringkrümmung folgend, 45°-Fase zur Platte) |
| Beine von innen angeschraubt | je Bein 2 × M3-Senkkopf von innen durch den Sockel (Auflage z = 22), Ruthex normal im Bein |
| Faden-Loch | bleibt wie in Schritt 1 (Ø 3 im Maul), Fadenführung folgt später |
| Werkzeug (Nadeln, Schere) | entfällt laut Vorgabe |

## Montageprüfung (`tools/fit_check.py`)

Keine Durchdringung in Montagelage. Alle Fügewege sind frei:
- Ringe von oben auf die Bodenplatte (180 mm);
- Deckplatte von oben (40 mm);
- Beine und Hufe von unten (20 / 12 mm);
- Hinterteil: 1) 9,5 mm anheben, 2) 20 mm nach hinten abziehen;
- Kopfteile wie in Schritt 1.

Montagereihenfolge:
1. Bodenplatte mit dem Flansch an den Kopf schrauben (2 × M3 × 10, Ruthex im Kopf).
2. Ringe 1–5 von oben in die Bodenplatte setzen, von unten verschrauben.
3. Deckplatte von oben in die Ringnuten legen, verschrauben, Flansch an den Kopf schrauben.
4. Beine von innen an die Hüftsockel schrauben, Hufe aufpressen.
5. Knäuel einlegen, Hinterteil erhöht ansetzen, nach vorn schieben, nach unten drücken.

## Hinweise / Grenzen

- **Sichtbare Schrauben:** Die Deckplatte wird laut Vorgabe von oben verschraubt. Dadurch sind 10 Senkköpfe
  oben bündig sichtbar. Unsichtbar ginge es nur mit Schrauben von innen aus den Ringen, das widerspricht
  aber „von oben“.
- **Flanschschrauben zum Kopf:** Sie werden von innen durch den Fassraum gesetzt. Die obere ist nur bei
  abgenommenem Hinterteil und ohne Knäuel mit einem langen Schraubendreher (Klinge ≥ 180 mm) gerade von hinten erreichbar.
  Deshalb Schritt 3 vor dem Einlegen der Wolle ausführen.
- **Schwanz:** in Schritt 2 nicht vorgegeben, daher noch nicht modelliert.
- **Ohren mit Stützen (Vorgabe 16.12.2026):** Die Stützkeile hinter den Ohren (7,5 cm³) sind entfernt, damit
  die Ohren auch von hinten ihr Fell zeigen. Der Kopf wird an den Ohren mit Slicer-Stützen gedruckt
  (freie Fläche dort ca. 1 550 mm²). Außerhalb der Ohren bleibt er stützenfrei (Schichtprüfung: größte freie Stelle 0,9 mm²).
  ![Ohren ohne Stützkeile](ohren_ohne_stuetzkeile.png)
- **Hufaufnahme:** ebener Grund Ø 12,3 als kurze Brücke (119 mm²), druckt ohne Support.

---

# Abgleich Schritt 1 – Kopf aus der Vorlage zerlegt (Stand 16.12.2026)

Grundlage ist die vom Auftraggeber gelieferte Vorlage `cad/assets/kuh_vorlage.3mf`
(siehe `docs/VORGABE.md`, Abschnitt „Neue Grundlage“). Die Kopfform wird **nicht nachmodelliert**,
sondern 1:1 aus dem Netz der Vorlage übernommen und nur in druckbare Einzelteile getrennt.

![Vorlage (oben) gegen Einzelteile (unten)](kopf_vorlage_vs_teile.png)

Oben: Vorlage in ihren Originalfarben, an der Kopf-Rückseite abgeschnitten.
Unten: die sechs Einzelteile in Montagelage. Von links: vorne, schräg, Seite, von unten,
linkes Horn nah, rechtes Horn nah.

![Explosionsdarstellung](kopf_teile_explosion.png)

## Teile

| Teil | Farbe | Herkunft | Verbindung |
|---|---|---|---|
| kopf | Holzbraun | Vorlage ab der Ebene hinter Ohren und Hörnern (Rückseite eben, x = 0) | Basis |
| maul | Hellbeige | entlang der gemalten Farbgrenze der Schnauze, nach hinten als Prisma | 2 Rautenzapfen am Kopf, Spiel 0,2 mm |
| horn_links / horn_rechts | Hellbeige | Hornquerschnitte aus der Vorlage (siehe unten) | Rautenzapfen am Horn (Ø 11, 11 tief), Spiel 0,2 mm |
| auge_links / auge_rechts | Schwarz | runde Knöpfe Ø 8,6 aus den Augen der Vorlage, Kuppe unverändert | Presspassung 0,15 mm |

## Was gleich bleibt (1:1)

- Fell, Schopf, Bart, Ohren, Hörner, Schnauze mit Nasenlöchern und Lächeln: Oberfläche unverändert
  aus der Vorlage, nur einheitlich skaliert (Faktor 2,2, so passt später ein Ø-110-Knäuel in den Körper).
- Augenkuppen: unverändert, nur rund ausgeschnitten.

## Abweichungen von der Vorlage (bewusst)

| Stelle | Änderung | Grund |
|---|---|---|
| Wollfaden im Maul | Der modellierte Faden aus der Vorlage ist entfernt. Die Stelle im Lächeln ist glatt verschlossen; dort sitzt ein Loch Ø 3 für den echten Faden. | Der Faden ist kein Bauteil, der echte Faden kommt dort heraus (Fadenführung folgt in Schritt 2). |
| Strähne hinter dem rechten Ohr | Nicht im Kopf. In der Vorlage ist sie ein eigener Netzteil, der hinter der Schnittebene am Körper hängt. | Gehört zum Schulterfell und kommt in Schritt 2 mit dem Körper. |
| Rest des Vorderbeins unten | Ein 3 mm dünner Span vor der Schnittebene ist entfernt. | Gehört zum Bein. |
| Linke Hornwurzel | Die ersten 9 mm (y 47–56) bleiben am Kopf (Holzbraun). | Dort liegt vorne eine Stirnsträhne auf dem Horn. In der Vorlage ist diese Stelle ohnehin fellfarbig bemalt. |
| Unter beiden Hornwurzeln | Der Ohr-/Fellansatz direkt unter der Hornwurzel ist entlang des Fügewegs freigeräumt (links 0,2 cm³, rechts 1,1 cm³). | Sonst ließe sich das Horn nicht seitlich einschieben. Die Stelle liegt unter dem Horn und ist von vorn nicht zu sehen. |
| Unter überhängenden Strähnen | Auf der Rückseite der Strähnen sind 45°-Stützkeile ergänzt (2,1 cm³). **Hinter den Ohren keine Keile mehr** (Vorgabe 16.12.2026). | Ohne Support druckbar, **außer an den Ohren**: dort Slicer-Stützen. Die Keile zeigen zur Rückseite und sind von vorn nicht sichtbar. |

## Trennung der Hörner

Die Hörner sind in der Vorlage nicht durchgehend hornfarbig bemalt. Deshalb wurden sie über die
**Geometrie** getrennt, nicht über die Farbe:

- Querschnitt für Querschnitt (1 mm Abstand entlang der Hornachse) wird das Hornprofil aus der
  Vorlage geschnitten.
- Nahe der Wurzel liegen oben Fellsträhnen auf und unten hängt der Ohransatz. Dort wird das Profil
  auf den gefitteten Hornkreis begrenzt.
- In der Biegung wird an der engsten Stelle zum Ohrhals getrennt.

## Druckbarkeit und Montage (Prüfung `build.py`, `tools/fit_check.py`)

| Teil | Druckmaß (mm) | Lage | Prüfung |
|---|---|---|---|
| kopf | 181 × 178 × 73 | Rückseite aufs Bett | Schichtprüfung: keine freien Inseln, größte freie Stelle 0,9 mm² |
| maul | 45 × 63 × 28 | Rückseite aufs Bett | Überhang 0,3 mm² |
| horn_links | 26 × 35 × 54 | schräg (≈ 45°), abgeflachtes Zapfenende aufs Bett | Schichtprüfung: keine Inseln, größte freie Stelle 1,0 mm². **Brim empfohlen** |
| horn_rechts | 34 × 38 × 59 | wie links | größte freie Stelle 2,3 mm². **Brim empfohlen** |
| auge_* | 8,6 × 8,6 × 5–6 | Flachseite aufs Bett | 0 mm² |

- Keine Durchdringung der Teile in Montagelage.
- Fügewege frei:
  - Hörner seitlich (13 mm);
  - Maul nach vorn (30 mm);
  - Augen entlang ihrer Achse (15 mm).
- Wegen der Dateigröße auf GitHub ist das Kopfnetz im STEP auf 350 000 Dreiecke ausgedünnt.
  Die 3MF-Dateien haben die volle Auflösung (Kopf 1,6 Mio. Dreiecke).

## Maul-Details (19.12.2026)

Bilder: `docs/vergleich/maul_details/` (Front, beide Mundwinkel, Fadenöffnung, schräg, Rückseite).

- **Grübchen:** Das vorhandene Grübchen am Mundwinkel (Kuh-links) wird als Höhenfeld abgenommen. Am anderen
  Mundwinkel sitzt es in Verlängerung der Mundfurche, in gespiegelter Lage und mit gleicher Form.
- **Fadenöffnung Ø 8 mm (Korrektur):**
  - Sitzt wieder mittig im Mund an der alten Stelle.
  - Der alte Mund (geloftete Furche mit gerundeter Ø 3,2-Öffnung) ist wieder übernommen. Die Zacken am Rand
    des alten Mundbereichs sind geglättet.
  - Die Öffnung wurde in Blender radial auf Ø 8 mm aufgeweitet (proportional, weich auslaufend bis 8,4 mm).
    Dadurch behalten Ober- und Unterlippe ihre Rundung. Dahinter läuft der Zylinder Ø 8 mm durch das Maul.
- **Fadenkanal im Kopf:**
  - Ø 8 mm auf derselben Achse, von der Maultasche bis durch die Rückseite (Austritt x = 0, y 0,9, z 98,2).
  - Dort 1 mm Fase, weil die Rückseite die Druckbettseite ist.
  - Beim Druck steht der Kanal fast senkrecht. Dahinter liegt der offene Innenraum des Körpers.
  - Durchblick entlang der Achse ist frei (`maul_5_durchblick_kanal.png`).
- **Nasenlöcher:** Der Rand liegt auf der Linie 0,3 mm unter der geglätteten Haut. Er wird geglättet und als
  Prisma durchs ganze Maul gebohrt (Achse 20° bzw. 28° zur Steckrichtung, das Nasenloch ist zu 100 % bzw.
  99,7 % sichtbar). Die Einsätze sind innen braun wie auf dem Bild, ihre Vorderseite ist die Original-Grube.
  Umriss 0,15 mm kleiner, Länge 10,7 bzw. 11,3 mm.
- **Prüfung:**
  - Maul: 0 nicht-mannigfaltige Kanten, 60,3 cm³, Überhang über 45° nur noch 127 mm² (die Nasenlöcher waren
    vorher Überhang).
  - Einsätze: geschlossen, ohne Überhang.
  - Bohrungen stehen in Druckrichtung höchstens 28° schräg und laufen hinten in der Kopftasche aus
    (verdeckt).
- **Kopf:** 2,0 cm³ für den Kanal entfernt. Randkanten und nicht-mannigfaltige Kanten wie vorher (1 bzw. 4).

## Augen zweiteilig, oval nach Foto (19.12.2026)

Bilder: `docs/vergleich/augen/` (`augen_oval_vs_foto.png`: oben Foto, unten je Auge entlang seiner Achse;
`augen_oval_front.png`). Vorbild: Nahfoto des gedruckten Originals. Die Verhältnisse stammen aus dem Foto, die
Größe aus den Augenstellen der Vorlage. Die Foto-Größe (17–19 × 22 mm) war laut Auftraggeber zu groß.

| Maß (aus dem Foto, je Auge segmentiert) | Foto | Modell |
|---|---|---|
| Weiß, Breite : Höhe | 0,78 | 11,2 × 14,4 mm (0,78) |
| Pupille / Weiß (Breite, Höhe) | 0,79 / 0,95 | 8,3 × 12,7 mm (0,74 / 0,88) |
| Pupille versetzt | zur Nase, leicht nach unten | 0,65 mm zur Nase, 0,05 mm nach unten |
| Glanzpunkt / Pupille | 0,31 | 2,6 × 3,9 mm |
| Glanzpunkt-Lage | 0,22 Pupillenhöhe über der Mitte, im Bild rechts | gleich |

Wegen der Druckbarkeit bleibt der weiße Rand mindestens 0,8 mm (zwei Linien) breit. Die Pupille ist deshalb
etwas kleiner als im Foto.

- **Weißes Auge** (`auge_*`):
  - Ovale Wölbung (1,6 mm hoch) mit flacher Rückseite, steckt mit Presspassung in der ovalen Kopftasche.
  - Vorn eine ovale Mulde (0,7 mm unter dem Augenrand) für die Pupille.
  - Darin ein Zapfen (0,15 mm kleiner als das Loch), dessen Oberseite bündig mit der Pupille abschließt.
- **Schwarze Pupille** (`pupille_*`): flache Rückseite, Umriss 0,15 mm kleiner als die Mulde. Sie folgt vorn
  der Augenwölbung und steht 0,5 mm vor. Das Loch für den Glanzpunkt sitzt oben.
- Alle vier Teile liegen flach auf ihrer Rückseite: Überhang 0 mm².
- **Kopf:**
  - Alte Augen komplett weg: ovale Tasche (Weiß + 0,15 mm) und Lidmulde als ovaler Kegel. Der Rand der Lidmulde
    ist weich geglättet.
  - Randkanten und nicht-mannigfaltige Kanten wie vorher (1 bzw. 4).
  - Volumen −1,58 cm³.

## Augen symmetrisch (19.12.2026)

Bild: `docs/vergleich/augen/augen_symmetrisch.png`. Der Auftraggeber sah ein Schielen. Ursache waren die
asymmetrischen Augenstellen der Vorlage.

| | Auge rechts | Auge links |
|---|---|---|
| vorher: Abstand zur Mitte | 25,7 mm | 35,0 mm |
| vorher: Höhe | 124,3 mm | 118,0 mm |
| vorher: Blickwinkel zur Seite | 31° | 45° |
| jetzt | ±30,35 mm, z 121,13 mm, 38,1° | gespiegelt gleich |

Die neue Lage ist das Mittel aus jedem Auge und dem gespiegelten Gegenauge. Auch die Tiefe ist für beide Augen
gleich (Mittel des 25-%-Werts der Kopffläche entlang des Umrisses).

**Alte Augenstellen:**
- Ringnut und Kugel der Vorlage sind in Blender geschlossen.
- Füllkörper und Abtrag (r 7 mm) folgen einer harmonisch interpolierten Fläche aus der Umgebung
  (Fourier-Fortsetzung des Randverlaufs).
- Die Naht ist weich geglättet.
- Danach entstehen in einem Schritt die neuen Taschen und Lidmulden.
- Entartete Splitter aus Boolean und Glätten wurden entfernt.

**Prüfung:**
- Kopf: Rand- und Mehrfachkanten wie im Ausgangsnetz.
- Augenteile: Überhang 0 mm².
- In der Frontansicht schauen beide Pupillen gleich nach vorn.

## Augenlage nach Vorgabe (19.12.2026)

Bild: `docs/vergleich/augen/augen_lage_final.png`. Vorgabe des Auftraggebers (markiertes Bild): Das linke Auge
(Sicht der Kuh) bleibt, wo es ist; nur der Hinterschnitt in der Strähne darüber kommt weg. Das rechte Auge
rückt zur Mitte.

- **Linkes Auge:** unverändert (y +30,35, z 121,13, 38°, Rand t −0,09).
- **Rechtes Auge:** 9 mm zur Mitte (y −21,35, z 121,13), gleicher Blickwinkel. Die Tiefe richtet sich nach der
  Kopffläche an der neuen Stelle.
- **Hinterschnitt:** Die Lidmulde lief als Kegel 10 mm nach vorn und schnitt dabei überhängende Strähnen von
  unten an. Sie ist jetzt auf 3 mm begrenzt, die Strähnen bleiben vollständig.
- **Kopf:** Rand- und Mehrfachkanten wie im Ausgangsnetz (1 bzw. 4).
- **Augenteile:** unverändert (Überhang 0 mm²).

## Rechtes Auge höher und zur Mitte (19.12.2026)

Vorgabe aus dem markierten Bild: Das rechte Auge saß zu tief unter der Strähne und war so nicht montierbar.

- Das Auge sitzt jetzt bei y −14,85 / z 124,03 (vorher −21,35 / 121,13), mit gleichem Blickwinkel wie das linke.
- Die Tiefe entspricht dem 30-%-Wert der Kopffläche am Umriss.
- **Strähne darüber:** Sie ist entlang der Augenachse 1,5 mm um das Weiß zurückgenommen (freier Einsetzweg).
  Die Schnittkante ist weich verrundet (12 Glättschritte).
- **Montageprüfung:** 216 Strahlen aus der Tasche entlang der Achse, blockiert 0 (links und rechts).
- In der linken Tasche lagen keine Reste der alten Auffüllung (Prüfung: Taschenboden bei t −3,39).
- Das linke Auge ist unverändert.
- **Kopf:** Rand- und Mehrfachkanten wie im Ausgangsnetz (1 bzw. 4).

## Feinschliff Augen (19.12.2026)

- **Sternstruktur neben dem rechten Auge entfernt:** Die alten Augenstellen sind nicht mehr per Boolean gefüllt.
  - Der Netzbereich von Ringnut und Kugel (r < 7 mm) ist gelöscht.
  - Das Loch ist mit konzentrischen Ringen geschlossen, biharmonisch geglättet (Rand und 2 Ringe fest) und
    in der Mitte nachgeglättet.
  - Ergebnis: keine Fächerkanten, keine Dellen.
- **Rechtes Auge:** je 1 mm höher und zur Mitte (y −13,85, z 125,03).
- **Linkes Auge:** Lage unverändert. Der Glanzpunkt sitzt jetzt wie beim rechten Auge (0,63 mm im Bild rechts,
  2,8 mm über der Pupillenmitte), damit der Steg zum Pupillenrand druckbar bleibt.
- **Prüfung:**
  - Einsetzweg beider Augen frei (0/216 Strahlen blockiert).
  - Kopf: Rand- und Mehrfachkanten wie im Ausgangsnetz.
  - Augenteile: Überhang 0 mm².

## Rechtes Auge tiefer (19.12.2026)

- Das rechte Auge ist nur entlang seiner Achse (senkrecht zur flachen Rückseite) 1,0 mm tiefer gesetzt
  (Augenrand t 7,45 statt 8,45; erst 0,6 mm, dann weitere 0,4 mm nach Vorgabe).
- Lage im Gesicht und Drehung sind unverändert. Tasche, Lidmulde und Einsetzweg im Kopf sind mitgeführt.
- **Prüfung:**
  - Einsetzweg frei (0/216).
  - Kopf: Rand- und Mehrfachkanten wie im Ausgangsnetz.

## Hinterkopf: ankommende Fellform weich nach unten auslaufen lassen (19.12.2026)

Vorlage: `cad/assets/hinterkopf_vorlage.step` (Auftraggeber). Die Fellform kommt von oben an und war bis z = 147,5
gerade nach unten extrudiert. Vorgabe: diese ankommende Form weich nach unten ausbessern, ohne die Kanten zu zerstören,
keine Rillen, nichts nach innen einfallen lassen; rechts (von hinten gesehen, −y) den Überhang ausglätten, links (+y,
langer Auslauf) die kleinen flachen Ebenen in grobe, weich auslaufende Strähnen verwandeln.
(Zwei frühere Versuche – Strähnenspitzen/Einrollen, danach flache Rillen – wurden vom Auftraggeber verworfen.)

Umsetzung in Blender (`tools/blender/hinterkopf_fell.py`), mit Blender-Modifiern auf Gewichtsgruppen:
Netz im Arbeitsbereich und in der Decke verfeinert; Smooth-Modifier auf der Knickzone z = 147,5 ± 3 mm; Smooth-Modifier
**nur waagrecht (z aus)** über das Band → senkrechte Extrusions-Riefen weg, Höhe bleibt; die Unterkante des Bandes wird
nur entlang ihres eigenen Verlaufs geglättet (Taubin, schrumpft nicht) und gleitet dabei in der Deckenebene z = 142;
kräftiger Smooth am rechten Absatz; linker Auslauf erst gründlich geglättet (Smooth 400×), dann Displace mit breiter
senkrechter Marmor-Textur (≈ 7 mm, nur außen, max. 0,7 mm) und Laplacian Smooth → breite, weich auslaufende Strähnen.

Rückmeldung 2 (Screenshots): Riefen im Band noch sichtbar, linker Auslauf unsauber geglättet → wie oben überarbeitet.

Rückmeldung 3/4 (Screenshots mit Kopf): Im Zusammenbau lag am langen Auslauf zuerst ein Teil der Hinterkopf-Ebene
x = 0 frei (92 mm²; der Auslauf reichte unter die Unterkante der Kopf-Rückfläche bei z ≈ 128,4), nach dem ersten
Anheben dann ein Streifen der Kopf-Rückfläche (41 mm²). Lösung: der Auslauf wird je Spalte y weich gestaucht bzw.
gestreckt, sodass die Unterkante seiner Ebene genau auf der (über ±1,5 mm gemittelten) Unterkante der Kopf-Rückfläche
endet: Δz = (z_Kopf(y) − z_unten(y)) · (1 − smoothstep(z_unten, 146, z)), gleiche Verschiebung für alle x (Ebene bleibt
flach auf dem Bett), danach Smooth-Modifier (Ebene x = 0 mit Gewicht 0). Bündiger Übergang Kopf → Hinterkopf;
Reststreifen ≤ 1 mm Breite an der Stufe im Kopfrand (y ≈ 37,5). Umriss der Kopf-Rückfläche:
`cad/assets/blender/kopf_rueckflaeche.json`. (Verworfen: Wegbiegen nach hinten – Klotz; Stauchen zum nächsten Randpunkt –
zerknittert.)

Prüfung (Flächenabstand zur Vorlage):

| Merkmal | Ergebnis |
|---|---|
| Ebene x = 0 (Fläche / Umriss) | 3102,29 → 3013,6 mm²; Umriss außerhalb des langen Auslaufs 0,000 mm, am Auslauf bewusst dem Kopfrand angepasst |
| Wände y = ±32,3 | 261,02 / 91,72 mm², Punkte 0,000 mm Abweichung |
| Decke z = 142 (innen) | bleibt exakt eben (0,00002 mm), Fläche 1149,56 → 1150,24 mm² (nur Hinterkante geglättet) |
| Bohrungen (r < 4,5 mm um die Achsen) | 0,000 mm Abweichung |
| Absatz rechts (Unterseite außerhalb des Ausschnitts) | ausgeglättet |
| Überhang > 45° (Druck auf x = 0, ohne 1. Schicht) | 0,59 → 0,60 mm² |
| Im Zusammenbau frei am Auslauf | Hinterkopf-Ebene 92 → 8 mm², Kopf-Rückfläche 41 → 9 mm² (nur schmale Streifen ≤ 1 mm) |
| Netz | geschlossen, 1 Teil, 34,9 cm³, Druckmaß 66,9 × 87,2 × 23,9 mm |

Bilder: `hinterkopf/vorher_nachher.png` (oben Vorlage, unten neu; von hinten-unten | linker Auslauf),
`hinterkopf/nah.png` (Bandmitte | rechter Auslauf | linker Auslauf, oben Vorlage, unten neu),
`hinterkopf/mit_kopf.png` (Zusammenbau mit Kopf, oben vorher, unten neu).

## Offen für Schritt 2 (erst nach Freigabe)

- Körper, Beine, Schwanz an diesen Kopf anpassen. Der alte Entwurf liegt noch in `cad/body.py` und
  `cad/tail.py` und ist derzeit nicht Teil der Baugruppe.
- Kopfbefestigung an der ebenen Rückseite.
- Strähne hinter dem rechten Ohr (Schulterfell).

## Übernahme als final (22.12.2026)

Die bisherigen „Alternativen“ der Beine und Hufe sind jetzt final: In `export/00_FinalExportPrint` heißen sie
`leg_1..4_brown.3mf` und `hoof_1..4_black.3mf` (die vorherigen Dateien gleichen Namens und alle `*_alternative.3mf` sind entfernt,
im Git-Verlauf bis Commit `ea4cfcd` noch vorhanden). STEP: `export/step/beine_hufe/` (Einzelteile + `beine_hufe.step` mit Muttern).
Skript: `tools/beine_final.py` (liest Oberseite/Gravur der ursprünglich gedruckten Beine aus Commit `ea4cfcd`).
Die folgenden Abschnitte beschreiben die Entwicklung und nennen noch die alten Dateinamen.

## Kippsicherheit nach vorn – Vorderbeine (21.12.2026, Alternative)

Schwerpunkt der finalen Baugruppe (`export/00_FinalExportPrint`, Annahme 1 mm Wand, 15 % Füllung, PLA): Masse ≈ 680 g,
Schwerpunkt x −57,5 mm, 96,7 mm über dem Boden. Kippkante = Vorderkante der flachen Hufauflage (konservativ).

Alternative nur für `bein_1/2` und `huf_1/2` (`00_FinalExportPrint/*_alternative.3mf`, Skript `tools/beine_alternativ.py`, heute `tools/beine_final.py`):
Oberseite des Beins (Schnittstelle zur Bodenplatte: Fläche 882,788 mm², Lage, Einsatzlöcher) identisch, Gravur VL/VR 1:1
aus den finalen Beinen übernommen (0,40 mm tief). Beinachse oben unverändert, nach unten weich nach vorn gekrümmt
(dx = 16 mm · t^1,6); Huf mit Hufspitze 9 mm nach vorn (Front ≤ 45°), angedeutete Klaue vorn (Spalt an der Sohle 6,2 mm breit und 2,8 mm tief, bis zur Fuge auf 1,5 mm / 0,8 mm auslaufend, Spaltkanten R 0,6; in `cad/koerper.py`),
Sohlenrundung R 4, Rundung R 0,5 oben außen und Fase 0,5 am Steckloch wie an den finalen Hinterhufen, Druck wie bisher
Oberseite aufs Bett. Hinterhufe (`hoof_3/4_black_alternative.3mf`) ebenfalls mit Klaue, etwas schwächer (Sohle 4,5 mm breit /
1,8 mm tief, Fuge 1,0 / 0,5 mm, Kanten R 0,6), sonst identisch mit den finalen Hinterhufen. STEP separat in
`export/step/alternative/` (Einzelteile + Baugruppe `beine_hufe_alternative.step`). Keine Kollision; stützfrei (Überhang 0 mm²).

| | Kippkante x | Abstand SP–Kante | Kippwinkel vorn | Fadenzug bis Kippen (Maul, waagrecht) |
|---|---|---|---|---|
| bisher | −15,2 mm | 42,3 mm | 23,7° | 2,8 N |
| Alternative Vorderbeine | −3,8 mm | 53,4 mm | 29,0° | 3,5 N |
| Alternative + 100 g Wolle im Bauch | −3,8 mm | 57,6 mm | 31,1° | 4,3 N |

### Kipppunkt mit Druckeinstellungen (PLA, 20 % Füllung, 3 Wandlinien à 0,45 mm, 5 Boden-/5 Decklagen à 0,2 mm)

Schalendicke je Fläche nach Druckausrichtung (seitlich 1,35 mm, oben/unten 1,0 mm), Rest 20 % Füllung, PLA 1,24 g/cm³.
Masse ≈ 885 g (Kopf 247 g, Bodenplatte 106 g, Hinterteil 104 g, Deckplatte 71 g); Schwerpunkt x −56,4, y +0,7, 97,5 mm über dem Boden.

| | Kippkante x | Kippwinkel vorn | Kippwinkel hinten | Fadenzug bis Kippen (Maul, waagrecht) |
|---|---|---|---|---|
| Final (Original-Beine/-Hufe) | −15,2 mm | 22,9° | 47,1° | 3,5 N (≈ 360 g) |
| Final + 100 g Wolle | −15,2 mm | 24,8° | – | 4,2 N (≈ 430 g) |
| mit Alternativ-Beinen/-Hufen | −4,1 mm | 28,1° | 47,1° | 4,4 N (≈ 450 g) |
| mit Alternativen + 100 g Wolle | −4,1 mm | 29,8° | – | 5,3 N (≈ 540 g) |

## Hinterbeine mit Ballast – 9 Muttern M8 je Bein (21.12.2026, Alternative)

Ziel: Schwerpunkt nach hinten und nach unten, ohne die Schnittstelle zur Bodenplatte zu ändern.
`leg_3/4_brown_alternative.3mf` entsteht aus dem gedruckten Bein (`leg_3/4_brown.3mf`): Oberseite, Kanten, Gravur HL/HR und
Ruthex-Bohrungen bleiben 1:1 (oberhalb z 12,3 nur die neue Bohrung für den Ruthex der Hufschraube, von unten, 2,7 mm unter der Oberseite);
die Spitzen der Ruthex-Bohrungen sind auf ebenen Grund 1 mm über der Taschendecke gefüllt.

- **Tasche:** drei Sechsecke (Wabe, SW 13,5 = 13 + 2 × 0,25) in drei Lagen, waagrechte Schnitte gleich, Mittelpunkt folgt der
  schrägen Beinachse (Muttern liegen flach und rutschen schräg hinein). Lage 1 im Huf, Lage 2 über der Fuge (halb in Huf und Bein:
  verhindert Verdrehen), Lage 3 im Bein. Taschenboden 1,5 mm über der Sohle, Decke bei z 11,3 (Taschenhöhe 3 × 6,5 + 0,3).
  Muttern **DIN 934** (6,5 mm hoch); ISO 4032 (6,8 mm) passen nur in 2 Lagen.
- **Verdrehsicherung / Befestigung:** zwei der drei Stapel (außen vorn und hinten) ohne Stift: je eine M3 × 25 Senkkopf von unten
  durch die Sohle und alle drei Muttern in einen Ruthex M3 × 4 in der Taschendecke (vor dem Einlegen der Muttern von unten
  einschmelzen); zwei Schrauben halten den Huf gegen Verdrehen (die Stifte allein wirken nicht durchgehend). Abstand zu den Ruthex
  der Bodenplatte ≥ 10,6 mm. Im dritten Stapel ein Stift Ø 4,6 (Bein) bzw. eine Stützsäule (Huf) als Montagehilfe / Brückenstütze.
  Kerndurchmesser M8 = 6,65 mm; Schraube Ø 3 senkrecht, Mutterlöcher je Lage 1,4 mm versetzt -> ≥ 0,4 mm Luft.
- **Montage:** Ruthex einschmelzen, Bein kopfüber, 9 Muttern auf die Stifte/in die Wabe stapeln (ragen 8 mm über die Fuge), Huf
  aufsetzen, verschrauben, dann wie bisher von innen an die Bodenplatte.
- **Fasen / Ecken** (wie an den gedruckten Teilen gemessen: Ruthex-Bohrungen oben 0,2 × 45°, Steckloch im Huf 0,5):
  neue Ruthex-Bohrungen in der Taschendecke 0,2 × 45° (Ø 4,36 an der Kante, wie oben); Taschenöffnung im Huf (im Druck auf dem
  Bett) 0,5 tief, 0,3 breit (nirgends flacher als 45° trotz 12° schräger Taschenwand). Taschenöffnung im Bein ohne Fase: liegt
  im Druck oben, und die Wand läuft dort in der Rundung R 2 an der Fuge aus (eine 0,5er Fase würde durchbrechen).
  Ecken der Wabe: Tasche SW 13,5 / Eckmaß 15,6 mm, Mutter DIN 934 SW 13 / Eckmaß min. 14,38 mm (Ecken gefast) -> 0,25 mm Luft an
  den Flächen und 0,6 mm in den Ecken; eine Eckverrundung durch langsameres Fahren (r ≈ 0,4–0,5 mm) füllt eine 120°-Innenecke nur
  um ≈ 0,1 mm auf.
- **Montageprüfung** (`tools/montage_muttern.py`, Weg in 0,25-mm-Schritten): Muttern entlang der Beinachse (12° schräg) ins Bein
  und Huf entlang der Achse aufsetzen: Überschneidung 0 mm³. Streng senkrecht eingeschoben klemmt die oberste Mutter am Stift
  (16 mm³) – die Taschenwände sind 12° schräg, die Muttern rutschen beim Einwerfen an der Wand entlang in die Endlage; Bein dazu
  kopfüber mit der Oberseite flach auf den Tisch legen (Achse dann 12° schräg wie die Tasche).
- **Prüfung:** Muttern ∩ Bein/Huf = 0, Bein ∩ Huf = 0; Wand ≥ 1,26 mm (nur an der Rundung R 2 unten an der Fuge auf 0,3 mm auslaufend),
  Huf ≥ 1,77 mm; stützfrei (Überhang 0 mm²), Brücken im Huf 483 mm² (Taschendecke zwischen den Säulen, längste Spannweite ≈ 13 mm).

| (PLA 20 %, 3 Wände, 5/5 Lagen; Muttern 5,2 g) | Masse | SP über Boden | Kippwinkel vorn | Kippwinkel hinten | Fadenzug bis Kippen |
|---|---|---|---|---|---|
| Original-Vorderbeine, ohne Ballast | 885 g | 97,5 mm | 22,9° | 47,1° | 3,5 N |
| Original-Vorderbeine + 18 Muttern | 979 g | 89,2 mm | 29,2° | 47,1° | 4,7 N |
| … + 100 g Wolle | 1079 g | 89,3 mm | 30,3° | 46,3° | 5,4 N |
| Alternativ-Vorderbeine + 18 Muttern | 980 g | 89,1 mm | 34,2° | 47,2° | 5,7 N |
| … + 100 g Wolle | 1080 g | 89,2 mm | 35,2° | 46,4° | 6,5 N |
