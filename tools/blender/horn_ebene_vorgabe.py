"""Anschnittebene aus Maßen einer Vorgabeskizze bestimmen (Blender).
Familie: g = Drehung(r um n) · Drehung(b um q) · g0, mit g0 = 'unten' senkrecht zu n, q = n × g0.
Abstand so, dass der tiefste Anschnitt (irgendwo am Horn) 'tmax' mm beträgt. Gesucht b, r mit
  - Anschnitttiefe an der Trennfläche (max) = 'twurzel' mm   (Seitenansicht)
  - Sehne des Anschnitts auf der Trennfläche von Anteil 'fl' bis 'fr' der Flächenbreite (Blick auf die Trennfläche;
    links/rechts wie im Bild: das Horn liegt rechts).
Aufruf: blender -b -P horn_ebene_vorgabe.py -- <horn_prefix> <nx,ny,nz> <kappe x,y,z> <tmax> <twurzel> <fl> <fr> <aus.json>"""
import bpy, sys, os, math, json
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib
a = sys.argv[sys.argv.index("--") + 1:]
bm = blib.load_bin(a[0]); n = Vector(tuple(map(float, a[1].split(",")))).normalized()
base = Vector(tuple(map(float, a[2].split(",")))); tmax, tw, fl, fr = map(float, a[3:7])
V = [v.co.copy() for v in bm.verts]
cap = [p for p in V if abs((p - base).dot(n)) < 0.05]
g0 = (Vector((0, 0, -1)) - n * (-n.z)).normalized(); q = n.cross(g0).normalized()
cc = sum(cap, Vector()) / len(cap); hc = sum(V, Vector()) / len(V)
side = 1 if (hc - cc).dot(q) > 0 else -1                      # Horn liegt im Bild rechts
uc = [side * p.dot(q) for p in cap]; u0, u1 = min(uc), max(uc)


def g_of(b, r):
    return (Matrix.Rotation(math.radians(r), 3, n) @ Matrix.Rotation(math.radians(b), 3, q) @ g0).normalized()


def eval_(b, r):
    g = g_of(b, r); off = max(p.dot(g) for p in V) - tmax
    d = [p.dot(g) - off for p in cap]
    cut = [uc[i] for i in range(len(cap)) if d[i] > 0]
    if not cut:
        return 1e9, None
    f0 = (min(cut) - u0) / (u1 - u0); f1 = (max(cut) - u0) / (u1 - u0)
    e = (max(d) - tw) ** 2 + (5 * (f0 - fl)) ** 2 + (5 * (f1 - fr)) ** 2
    return e, (g, off, max(d), f0, f1)


best = (1e9,)
for b in range(-30, 31, 2):
    for r in range(-30, 31, 2):
        e, info = eval_(b, r)
        if e < best[0]:
            best = (e, b, r, info)
e, b, r, info = best
for step in (1.0, 0.5, 0.25, 0.1):
    for _ in range(20):
        imp = False
        for db, dr in ((step, 0), (-step, 0), (0, step), (0, -step)):
            e2, i2 = eval_(b + db, r + dr)
            if e2 < e:
                e, b, r, info, imp = e2, b + db, r + dr, i2, True
        if not imp:
            break
g, off, dmax, f0, f1 = info
print(f"Kippung {b:.2f}°  Neigung {r:.2f}°  Wurzeltiefe {dmax:.2f} mm  Sehne {f0:.2f}..{f1:.2f}  Fehler {e:.4f}")
json.dump(dict(g=list(g), off=off, n=list(n), kippung=b, neigung=r, tmax=tmax, twurzel=dmax, sehne=[f0, f1], seite=side), open(a[7], "w"))
