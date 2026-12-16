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
| Unter überhängenden Strähnen | Auf der Rückseite der Strähnen sind 45°-Stützkeile ergänzt (9,5 cm³). | Ohne Support druckbar. Die Keile zeigen zur Rückseite und sind von vorn nicht sichtbar. |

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

## Offen für Schritt 2 (erst nach Freigabe)

- Körper, Beine, Schwanz an diesen Kopf anpassen. Der alte Entwurf liegt noch in `cad/body.py` und
  `cad/tail.py` und ist derzeit nicht Teil der Baugruppe.
- Kopfbefestigung an der ebenen Rückseite.
- Fadenführung (Spirale) hinter dem Loch im Lächeln.
- Strähne hinter dem rechten Ohr (Schulterfell).
