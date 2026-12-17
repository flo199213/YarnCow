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

## Schritt 2 – Körper (Vorgabe des Auftraggebers, 16.12.2026)

Schritt 1 (Kopf) ist freigegeben. **Der Kopf bleibt, wie er ist.** Ergänzt werden nur die
Befestigungspunkte an seiner ebenen Rückseite.

- **Fadenloch/Fadenführung:** vorerst nicht bearbeiten (kommt später).
- **Kopf fest montiert.** Die Wolle wird über das **steckbare Hinterteil** eingelegt.
  - Deck- und Bodenplatte enden hinten in einem **gefasten Schwalbenschwanz**.
  - Das Hinterteil wird von oben aufgesteckt.
  - Das Hinterteil hat eine **Aussparung**: Man setzt es etwas höher als die Endlage an, schiebt
    es waagrecht heran und drückt es dann nach unten.
  - Toleranzen und Fasen so wählen, dass der Mechanismus reibungslos läuft.
- **Körper** (blau markiert im Bild, `docs/referenz/schritt2_markiert.jpg`):
  - **fünf Ringe**, jeder am Stück gedruckt;
  - zur Mitte hin leicht größer im Durchmesser, nach hinten wieder kleiner;
  - Profil breiter als dick, flach liegend gedruckt;
  - oben und unten **breite Einkerbungen** für Deck- und Bodenplatte;
  - die Platten werden von oben bzw. von unten an die Ringe geschraubt.
- **Beine** (rot markiert):
  - zweiteilig (Bein + Huf), per **Pressfit** gesteckt;
  - laufen **leicht nach außen** und werden **nach unten leicht dicker**;
  - Rundung unten am Boden, kleine Rundung am Übergang der beiden Teile.
- **Montage der Beine:**
  - Die Bodenplatte wird flach liegend gedruckt.
  - Sie hat an den vier Ecken **dicke Erhöhungen** zwischen den Ringen, die deren Form folgen.
  - Dort werden die Beine angeschraubt, Schraube **von innen**.
- **Orange durchgestrichen** (Werkzeuge: Häkelnadeln, Schere, Köcher): **komplett ignorieren**.
- Alle Schraubverbindungen: **Ruthex M3 + M3 Senkkopf**.
- Abschließende **Montageprüfung**. Melden, wenn etwas den Vorgaben widerspricht, weil es so nicht
  montierbar wäre.

## Änderung 16.12.2026 – Ohren

- Die ergänzten Stützkeile hinter den Ohren entfallen, weil sie unschön aussehen. Die Ohren werden mit Stützen gedruckt
  (Ausnahme von „ohne Support“, nur für die Ohren am Kopf).

## Änderung 16.12.2026 – Kopf, Maul, Endringe (Bilder mit roten Markierungen)

- Rest des Rings am Kopf entfernen und durch Fell wie daneben ersetzen (notfalls von der anderen Seite
  spiegeln), Übergänge glatt; die Rückseite (Druckfläche) darf seitlich wachsen, aber nicht durchstoßen werden.
- Alle ergänzten Stützkeile entfernen – der Kopf wird mit Support gedruckt.
- Maul ohne Riefen, glatt wie in der Vorlage; nur im Kopf innen ein Steckteil am Maul, Ausschnitt im
  Kopf mit Toleranz zum Einpressen.
- Vorderster und hinterster Ring zweigeteilt drucken und schräg montieren (Draufsicht), Bodenplatte anpassen.
- Alle Ringe von unten an die Deckplatte schrauben (Schraubprinzip umdrehen).

## Änderung 17.12.2026 – Fellnaht, Maulkante, Mundöffnung

- Kein harter Schnitt mehr dort, wo das Fell der einen Kopfseite auf die andere übertragen wurde.
- Maul an der natürlichen (nicht geraden) Farbkante der Vorlage trennen, ohne mitgeschnittenes Fellstück.
- Die Fadenöffnung plastisch in die Mundmitte einmodellieren, nicht eckig ausgeschnitten oder aufgefüllt.

## Änderung 17.12.2026 – Hörner

- Beide Hörner unten sauber machen: Die Hornform läuft bis zum Anschlussstück sauber aus, die Struktur
  ist unten einheitlich.
- Die angepassten Hornkörper aus dem Kopf ausschneiden, sodass die Hörner sauber von der Seite gesteckt
  werden können (mit notwendiger Toleranz).

## Änderung 17.12.2026 – Rippen, Platten, Beine

- Die zweite und vierte Rippe ebenfalls zweigeteilt und etwas schräg, sodass sich von oben über alle
  5 Rippen eine schöne Rundung ergibt.
- Deck- und Bodenplatte jeweils halb in den Rippen versenkt: an den Kreuzungen halbe Plattenhöhe und
  halbe Rippenhöhe, mit Toleranzen zum Montieren.
- Beine höher und etwas weiter außen ansetzen und schräger nach außen stellen. Höher ansetzen heißt
  nicht, die Beine länger zu machen.
- Falls möglich: leichtes Fell auf der Außenseite der Rippen.

## Änderung 17.12.2026 – Rippen verschraubt, Hinterteil, Hörner, Kopf hinten

- Alle Rippen bleiben trotzdem mit M3-Senkkopfschrauben und M3-Heat-Inserts verschraubt.
- Die Platte des Hinterteils schlanker und eleganter: oben erst gerade nach unten, dann mit einer
  S-Kurve in die Rundung und unten wieder gerade auslaufen.
- Die Rippen 2, 3 und 4 enden oben an der Deckplatte und unten an der Bodenplatte bündig und stehen
  nicht über. Der Übergang wird schön ins Fell modelliert, nicht einfach gerade abgeschnitten.
- Die Hörner gerade abschneiden, bevor der Steckzapfen angesetzt wird, sodass keine kleinen
  dunkelbraunen Hornreste am Kopf bleiben. Die Hörner unten leicht flach anschneiden, damit sie
  auf dieser Ebene sitzend gedruckt werden können. Die Ebene liegt nicht so hoch, dass Hornreste am
  Kopf bleiben, sondern genau so, dass die Hörner in den Kopf geschoben werden können, ohne die
  Ohren zu schneiden.
- **Klarstellung (17.12.2026):** Nicht senkrecht einschneiden! Die Außenform von Horn und Kopf am
  Übergang bleibt unverändert. Der kleine braune Hornrest, der noch am Kopf ist, wird nur dem Horn
  zugeordnet. Der einzige Schnitt ist eine minimale waagrechte Abflachung an der Hornunterseite
  (Druckfläche). Der Zapfen liegt innen, gegenüber der ursprünglichen Außenform zurückgesetzt, und ist
  unten jeweils bündig mit dieser Abflachung. Vor der Umsetzung erst einen Vorschlag zeigen und auf
  Freigabe warten.
- Die Reste der Rippen hinten seitlich am Kopf durch schön modelliertes Fell ersetzen, ohne die
  rückseitige Fläche des Kopfes zu verkleinern.
- Die dünnen Stege an der Bodenplatte, die nicht drucken würden, entfernen.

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
