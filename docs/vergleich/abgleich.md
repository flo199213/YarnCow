# Bildabgleich – Stand 13.12.2026

Gegenüberstellung: `vergleich.png` (links Original, rechts Modell aus derselben Blickrichtung,
schräg von vorne links, leicht von oben). Zusatzansichten: `seite.png`, `hinten.png`.
Der graue Körper im Modell ist ein Platzhalter für das Wollknäuel (nur im Render).

## Gesamterscheinung
| Merkmal | Ergebnis |
|---|---|
| Großer Kopf, verdeckt den vorderen Ring | erfüllt: Kopf ≈ Fasshöhe, sitzt vor der Frontplatte und ist um 28° zur Betrachterseite gedreht wie im Bild |
| Holzoptik / Farben | erfüllt: Fell und Körper holzbraun; Maul und Hörner hellbeige; Hufe dunkelbraun; Augen schwarz (je Farbe ein Teil) |

## Kopf
| Merkmal | Ergebnis |
|---|---|
| Fell aus breiten, flachen, gewellten Strähnen mit Rillen | erfüllt: 82 Bandsträhnen mit Schnitzrillen, keine Röhren |
| Stirnschopf fällt vom Scheitel nach vorn/zur Seite, Spitzen bis an die Augen | erfüllt: dreilagiger Schopf plus kleine aufstehende Wirbel am Scheitel |
| Lange Wangensträhnen neben dem Maul | erfüllt |
| Bart unter dem Maul bis etwa Beinoberkante | erfüllt. Abweichung: Der Bart wirkt etwas geschlossener (schürzenartig) als im Bild. Das ist gewollt: Die Strähnen müssen ohne Support auf dem Kopf aufliegen. |
| Ohren groß, waagrecht seitlich unter den Hörnern, gefranst | erfüllt: separate Teile, die von außen eingesteckt werden, mit 8 Fransensträhnen |
| Augen: schwarze Perlen, weit auseinander, unter dem Schopfrand | erfüllt |
| Maul groß, hell, vorstehend, schräge Nasenlöcher, Lächeln mit Grübchen | erfüllt |
| Faden tritt mittig aus dem Lächeln | erfüllt: Loch Ø 2,6 in der Mitte des Lächelns, davor eine verdeckte Spirale (1¼ Windungen) in der Maulrückwand. Kanal im Kopf zur Frontöffnung; Einfädelschlitz von unten, verdeckt in der Bartlücke. Von außen ist nur das Loch im Lächeln sichtbar. |

## Hörner
| Merkmal | Ergebnis |
|---|---|
| Sehr dick an der Wurzel, glatt, hell | erfüllt: Wurzel Ø 39 mm |
| Oben seitlich, erst nach außen, dann nach oben, sichelförmig, stumpfe Spitze | erfüllt |

## Körper
| Merkmal | Ergebnis |
|---|---|
| Fassform: breite, flache Ringe, mittlere größer | erfüllt: 5 Ringe, außen Ø 147 vorne/hinten, Ø 156 in der Mitte |
| Deckbrett mit Löchern und Scherenschlitz, runde Enden | erfüllt |
| Bodenbrett | erfüllt |

## Beine
| Merkmal | Ergebnis |
|---|---|
| Vier kurze, dicke Beine, leicht nach außen gespreizt | erfüllt: 9° seitlich und 5° nach vorn/hinten gespreizt |
| Gerundeter Ansatz oben | erfüllt |
| Dunkle Hufe als Band (≈ ⅓) | erfüllt |

## Schwanz
| Merkmal | Ergebnis |
|---|---|
| Langer Haarschwanz aus breiten, welligen Strähnen, oben hinten, Bogen nach hinten/unten, Büschel in der unteren Körperhälfte, berührt den Boden nicht | erfüllt: 11 Bandsträhnen um einen Kern, unten aufgefächert. Endet bei z = 76 mm (Boden 0). |

## Technik
- `python3 build.py`: alle 26 Teile OK. Sie passen auf 300 × 300 mm und drucken ohne Support. Kopf, Ohren und Schwanz wurden zusätzlich schichtweise wie im Slicer geprüft: keine freien Inseln.
- `python3 tools/fit_check.py`: keine Durchdringung. Alle Fügewege sind frei: Kopf samt Anbauteilen nach oben, Hörner, Maul, Augen, Ohren und Schwanz.
