"""Druckebene fürs Horn: Ausgangsrichtung g (0°-Anschnitt) wird um die Querachse u gekippt, bis die Ebene
die Unterkante der Wurzel-Trennfläche und den tiefsten Punkt der Hornmitte zugleich berührt.
Dann kann der Zapfen unten bündig mit der Druckfläche und trotzdem innerhalb der Außenform sitzen.
Aufruf: python3 horn_ebene_wurzel.py <horn_prefix> <ebene.json> <Kappenpunkt x,y,z>  -> druckt g=..."""
import sys, json, numpy as np
V = np.fromfile(sys.argv[1] + "_v.bin").reshape(-1, 3); e = json.load(open(sys.argv[2]))
base = np.array(list(map(float, sys.argv[3].split(","))))
g, n = np.array(e["g"]), np.array(e["n"]); u = np.cross(n, g); u /= np.linalg.norm(u)
cap = np.abs((V - base) @ n) < 0.05


def gb(b):
    r = np.radians(b); return g * np.cos(r) + np.cross(u, g) * np.sin(r)


def gap(b):
    h = V @ gb(b); return h.max() - h[cap].max()


lo, hi = -40.0, 0.0                                        # gap(lo)=0, gap(hi)>0: kleinste Kippung mit Berührung
for _ in range(40):
    m = (lo + hi) / 2
    lo, hi = (m, hi) if gap(m) < 1e-3 else (lo, m)
print(f"Kippung {lo:.2f}°", file=sys.stderr)
print("g=" + ",".join(f"{x:.6f}" for x in gb(lo)))
