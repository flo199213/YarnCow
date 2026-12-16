"""Kollisions- und Fügeweg-Prüfung in Montagelage.
Aufruf: python3 tools/fit_check.py [--fast]
- paarweise Durchdringung aller Teile (sollte ~0 sein; Passungen haben Spiel)
- Fügewege: Hörner seitlich (Zapfenrichtung), Maul nach vorn, Augen nach außen"""
import sys, os, itertools
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import build
from cad.mesh import transform

LIM = 2.0   # mm³, darunter = Rundungs-/Tessellierungsrauschen

fast = "--fast" in sys.argv
parts = build.collect([])
man = {n: build.part_manifold(p, fast) for n, p in parts.items()}
bb = {n: np.array(m.bounding_box()).reshape(2, 3) for n, m in man.items()}


def inter(a, b):
    return (a ^ b).volume()


def overlap(n1, n2, pad=0.5):
    a, b = bb[n1], bb[n2]
    return np.all(a[0] - pad <= b[1]) and np.all(b[0] - pad <= a[1])


def moved(m, d):
    return transform(m, t=np.array(d, float))


bad = 0
print("== Durchdringung in Montagelage")
for n1, n2 in itertools.combinations(man, 2):
    if not overlap(n1, n2):
        continue
    v = inter(man[n1], man[n2])
    if v > 0.01:
        flag = "!!" if v > LIM else "  "
        bad += v > LIM
        print(f" {flag} {n1:12s} ∩ {n2:12s} {v:8.2f} mm³")


def sweep(name, direction, dist, others, step=2.0, start=(0, 0, 0), label=""):
    global bad
    d = np.array(direction, float); d /= np.linalg.norm(d)
    worst = (0.0, None, 0.0)
    for s in np.arange(step, dist + 1e-6, step):
        mm = moved(man[name], d * s + np.asarray(start, float))
        for o in others:
            v = inter(mm, man[o])
            if v > worst[0]:
                worst = (v, o, s)
    flag = "!!" if worst[0] > LIM else "OK"
    bad += worst[0] > LIM
    print(f" {flag} {name:12s} {label}Weg {np.round(d,2)} × {dist} mm: max {worst[0]:.2f} mm³"
          + (f" mit {worst[1]} bei {worst[2]:.0f} mm" if worst[1] else ""))


print("== Fügewege (Demontage = Montage rückwärts)")
from cad import koerper as KO
# Kopfteile
sweep("horn_links", (0, 1, 0), 13, ["kopf"], step=1.0)
sweep("horn_rechts", (0, -1, 0), 13, ["kopf"], step=1.0)
sweep("maul", parts["maul"]["up"], 30, ["kopf"])
for n in ("auge_links", "auge_rechts"):
    sweep(n, parts[n]["up"], 15, ["kopf"], step=1.0)
# Hinterteil: anheben (Schlitze frei), dann waagrecht nach hinten abziehen
body = [n for n in man if n.startswith(("ring_", "deckplatte", "bodenplatte", "bein_", "huf_", "kopf"))]
sweep("hinterteil", (0, 0, 1), KO.LIFT, body, step=0.5, label="1) ")
sweep("hinterteil", (-1, 0, 0), 20, body, step=1.0, start=(0, 0, KO.LIFT), label="2) ")
# Hufe nach unten vom Zapfen, Beine nach unten von der Hüfte (Schrauben gelöst)
for k in range(1, 5):
    sweep(f"huf_{k}", (0, 0, -1), 12, [f"bein_{k}", "bodenplatte"], step=1.0)
    sweep(f"bein_{k}", (0, 0, -1), 20, ["bodenplatte"] + [f"ring_{i}" for i in range(1, 6)], step=1.0)
# Deckplatte nach oben (Hinterteil ab), dann die Ringe nach oben aus der Bodenplatte
sweep("deckplatte", (0, 0, 1), 40, [f"ring_{i}" for i in range(1, 6)] + ["kopf", "bodenplatte", "horn_links", "horn_rechts"])
for i in range(1, 6):
    sweep(f"ring_{i}", (0, 0, 1), 180, ["bodenplatte", "kopf", "horn_links", "horn_rechts"] + [f"ring_{j}" for j in range(1, 6) if j != i], step=4.0)
print("FEHLER" if bad else "ALLE PASSUNGEN OK")
