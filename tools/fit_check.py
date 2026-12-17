"""Kollisions- und Fügeweg-Prüfung in Montagelage.
Aufruf: python3 tools/fit_check.py [--fast]
- paarweise Durchdringung aller Teile (sollte ~0 sein; Passungen haben Spiel)
- Fügewege: Hörner seitlich (Steckrichtung), Maul nach vorn, Augen nach außen"""
import sys, os, itertools
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import manifold3d as m3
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


def sweep(name, direction, dist, others, step=2.0, start=(0, 0, 0), label="", group=None):
    """name bewegt sich (mit group: alle Teile der Gruppe gemeinsam, als ein Körper)."""
    global bad
    d = np.array(direction, float); d /= np.linalg.norm(d)
    worst = (0.0, None, 0.0)
    mv = man[name] if group is None else m3.Manifold.batch_boolean([man[g] for g in group], m3.OpType.Add)
    for s in np.arange(step, dist + 1e-6, step):
        mm = moved(mv, d * s + np.asarray(start, float))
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
from cad import kopf_import as KI
# Kopfteile
for n in ("horn_links", "horn_rechts"):          # entgegen der Steckrichtung seitlich heraus
    sweep(n, -np.asarray(parts[n]["ins"]), KI.HORN_PLUG_L + 1.0, ["kopf"], step=0.5)
sweep("maul", parts["maul"]["up"], 30, ["kopf"])
for n in ("auge_links", "auge_rechts"):
    sweep(n, parts[n]["up"], 15, ["kopf"], step=1.0)
# Hinterteil: anheben (Schlitze frei), dann waagrecht nach hinten abziehen
body = [n for n in man if n.startswith(("ring_", "deckplatte", "bodenplatte", "bein_", "huf_", "kopf"))]
sweep("hinterteil", (0, 0, 1), KO.LIFT, body, step=0.5, label="1) ")
sweep("hinterteil", (-1, 0, 0), 20, body, step=1.0, start=(0, 0, KO.LIFT), label="2) ")
RINGS = sorted(n for n in man if n.startswith("ring_"))
# Hufe nach unten vom Zapfen, Beine nach unten von der Hüfte (Schrauben gelöst)
for k in range(1, 5):
    sweep(f"huf_{k}", (0, 0, -1), 12, [f"bein_{k}", "bodenplatte"], step=1.0)
    sweep(f"bein_{k}", (0, 0, -1), 20, ["bodenplatte"] + RINGS, step=1.0)
# Deckplatte und Ringe sind vorab verschraubt (Schrauben von innen) und gehen gemeinsam nach oben
# aus der Bodenplatte (Schrauben unten gelöst, Hinterteil ab)
sweep("deckplatte", (0, 0, 1), 180, ["kopf", "bodenplatte", "horn_links", "horn_rechts"],
      step=4.0, group=["deckplatte"] + RINGS, label="+ Ringe ")
# einzeln: Ring von der Deckplatte nach unten lösen (Bodenplatte noch nicht montiert)
for r in RINGS:
    sweep(r, (0, 0, -1), 12, ["deckplatte"] + [o for o in RINGS if o != r], step=1.0)
print("FEHLER" if bad else "ALLE PASSUNGEN OK")
