# Vorgabe Wollspender „Hochlandrind“ (verbindlich)

> Diese Datei ist die **Vorgabe des Auftraggebers**. Sie hat Vorrang vor eigenen Vereinfachungen.
> Jede Arbeitssitzung beginnt damit, diese Datei und das Referenzbild zu lesen.

## Referenzbild

- `docs/referenz/original.jpg` – Originalscreenshot (Amazon-Produktbild)
- `docs/referenz/original_ausschnitt.jpg` – Ausschnitt des Produkts

**Maßgeblich ist ausschließlich die große Kuh in der Bildmitte.** Die kleinen Vorschaubilder unten
im Screenshot (Farbvarianten, andere Tiere) sind **keine** Vorlage.

## Anforderungen des Auftraggebers (wörtlich bzw. sinngemäß vollständig)

1. „Baue mir diesen Wollspender. Ohne die Nadeln und die Schere, und ohne die Wolle.“
2. Innenvolumen für die Wolle: **Durchmesser ca. 11 cm, Länge 16 cm**.
3. Gut kaschierte Möglichkeit, den Faden **ohne Abschneiden** vorne ins Maul einzufädeln, ohne das
   Design zu sehr zu verändern.
4. **Der Faden kommt aus der Mitte des Mauls** (wie im Bild). Dort sitzt ein **kleines Loch mit einer
   vorgeschalteten Spirale** (Fadenführung), damit der Faden an dieser Position bleibt. Das darf in der
   Optik der Kuh **nicht auffallen oder stören**.
5. Die **Vorderseite ist nur gesteckt**, damit man die Wolle entnehmen kann – sie muss aber **gut
   stecken** und darf nicht einfach abfallen.
6. **So nah wie möglich am Original**, unter Beachtung der technischen Ergänzungen.
7. **Kopf vorne und Schwanz hinten genauso detailreich wie im Bild.** Körper und Beine dürfen
   technischer/stilisierter sein – **aber Form und Proportionen wie im Bild** (siehe unten).
8. „Melde dich erst, wenn das Ergebnis wirklich sehr gut passt.“ → Rückmeldung **erst**, wenn der
   Bildabgleich (unten) bestanden ist **und** Druckbarkeit und Montierbarkeit nachgewiesen sind.
9. Allgemeine Druckregeln: siehe `CLAUDE.md` (Bett 300 × 300, ohne Support, eine Farbe = ein Teil,
   Ruthex M3, M3-Senkkopf bevorzugt und unsichtbar, funktional und schön).

### Ausdrückliche Beanstandungen am ersten Entwurf (dürfen nicht wieder auftreten)

- Der **Kopf sah gänzlich anders aus** als im Bild.
- Die **Hörner sind im Original viel dicker**.
- Die **Beine gehen im Original leicht nach außen auseinander** (gespreizt).
- Die **Ringe haben in der Mitte einen größeren Durchmesser als vorne und hinten** (Fassform).
- Der Faden kam seitlich am Maulwinkel heraus statt aus der **Mitte des Mauls**.

## Neue Grundlage (Vorgabe des Auftraggebers, 16.12.2026) – hat Vorrang

> „Das was du vorne beim Kopf machst ist alles richtig Mist. Wir nehmen jetzt dieses 3MF und behalten
> die Kopfform inklusive des Fells, der Schnauze und der Hörner exakt 1:1 identisch so bei. Wir
> designen nur noch ergänzend den Körper und teilen die Elemente nochmal so auf, dass sie einzeln
> druckbar sind.“

- Vorlage: `cad/assets/kuh_vorlage.3mf` (ganze Kuh, farbig bemalt). **Kopf, Fell, Schnauze und Hörner
  werden 1:1 aus diesem Netz übernommen**, nicht nachmodelliert (nur einheitlich skaliert).
- **Schritt 1:** Aus der Vorlage trennen:
  - die Hörner, jedes einzeln;
  - die Schnauze;
  - die Augen als kleine runde Knöpfe zum Einpressen.
  Übrig bleibt der Kopf mit Ohren und Fell. Er bekommt **hinten einen glatten Abschluss**.
- **Schritt 2 (Körper) beginnt erst nach Freigabe von Schritt 1 durch den Auftraggeber.**
- Code: `cad/kopf_import.py`. Abgleich Schritt 1: `docs/vergleich/abgleich.md`.

## Merkmale des Originals (Checkliste für den Bildabgleich)

Proportionen beziehen sich auf die Ansicht im Bild (schräg von vorne links, leicht von oben).

### Gesamterscheinung
- [ ] Großer Kopf: Kopfbreite (ohne Ohren/Hörner) ≈ Körperhöhe (Fass); Kopf sitzt vorne und verdeckt
      den vorderen Ring zu großen Teilen.
- [ ] Holzoptik: Fell/Körper honigfarbenes Holz, Maul und Hörner helleres Holz, Hufe dunkelbraun,
      Augen schwarz.

### Kopf
- [ ] **Fell aus breiten, flachen, gewellten Strähnen** (Bandform, „geschnitztes Holz“ mit Rillen),
      keine dünnen Röhren/Würste.
- [ ] **Stirnschopf** fällt vom Scheitel nach vorne und zur Seite, wirr gelegt, einzelne Strähnen
      überlappen; die unteren Spitzen reichen bis an die Augen.
- [ ] Seiten/Wangen: lange Strähnen fallen senkrecht neben dem Maul herab.
- [ ] **Bart** unter dem Maul: lange, wellige Strähnen bis etwa auf Höhe der Beinoberkante.
- [ ] **Ohren groß**, stehen **waagrecht seitlich** unter den Hörnern ab, hängen leicht; Rand und
      Außenseite mit **gefransten Haarspitzen**.
- [ ] **Augen**: kleine glänzende schwarze Perlen, weit auseinander, direkt unter dem Schopfrand.
- [ ] **Maul**: groß und hell, breites abgerundetes Rechteck (≈ 45–50 % der Kopfbreite), deutlich
      vorstehend, zwei schräg-ovale Nasenlöcher, **Lächeln** als Linie mit Grübchen an den Enden.
- [ ] **Faden** tritt **mittig aus dem Lächeln** aus.

### Hörner
- [ ] **Sehr dick** an der Wurzel (Wurzeldurchmesser ≈ Ohrhöhe), glatt, hell.
- [ ] Wachsen oben seitlich aus dem Kopf (über den Ohren), gehen **erst nach außen, dann nach oben**,
      sichelförmig, stumpf-runde Spitze; Länge ≈ halbe Kopfbreite.

### Körper
- [ ] **Fassform**: mehrere senkrechte, breite, flache Ringe/Bänder; **mittlere Ringe größer** als die
      vorderen und hinteren.
- [ ] Deckbrett oben auf den Ringen mit runden Löchern (Werkzeuge) und Schlitz (Schere),
      abgerundete Enden.
- [ ] Bodenbrett unten.

### Beine
- [ ] Vier kurze, dicke, runde Beine, **leicht nach außen gespreizt**.
- [ ] Oben gerundeter Ansatz („Schulter/Hüfte“), der in die Körperseite übergeht.
- [ ] **Dunkle Hufe** als Band unten (≈ ⅓ der Beinhöhe).

### Schwanz
- [ ] Langer **Haarschwanz** aus breiten welligen Strähnen, setzt **oben hinten** (am Deckbrett)
      an, fließt **nach hinten und unten** in einem Bogen, endet als Büschel etwa auf Höhe der
      unteren Körperhälfte – berührt den Boden nicht.

## Pflicht-Ablauf vor jeder Rückmeldung

1. Modell rendern **aus derselben Blickrichtung wie das Referenzbild** und als
   Gegenüberstellung speichern: `docs/vergleich/vergleich.png` (links Original, rechts Modell).
2. Checkliste oben **Punkt für Punkt** gegen die Gegenüberstellung prüfen und das Ergebnis in
   `docs/vergleich/abgleich.md` festhalten (erfüllt / Abweichung + Begründung).
3. Technische Prüfungen: `python3 build.py` (Bauraum, Überhang, Brücken) und
   `python3 tools/fit_check.py` (Kollisionen, Fügewege) – alles OK.
4. Erst dann committen, pushen und dem Auftraggeber berichten. Technisch „grün“ allein ist
   **kein** Kriterium für „passt“.
