"""Schwanz mit Haarbüschel. Liegt oben flach an der Rückplatte an (2x M3 von innen, Ruthex),
löst sich nach unten mit < 45° von der Platte und endet im Büschel. Druck aufrecht, Büschel unten."""
import math
import numpy as np
import cadquery as cq
from scipy.interpolate import CubicSpline, PchipInterpolator

from .params import *
from .util import V, unit, strand, teardrop, csk_hole, insert_hole, cut_all

TAIL_X = X_REAR - PLATE_T          # Anlagefläche (x = -8)
TAIL_Z0 = 76.0                     # Spitze des Büschels = Druckbett (hängt frei, wie im Bild)
SCREWS = [(-6.5, 166.0), (6.5, 166.0)]

# Mittellinie: oben an der Rückplatte, bogenförmig nach hinten/außen, dann herabhängend
_CTRL = np.array([
    (-12.0, 0.0, 180.0),
    (-15.0, 3.0, 170.0),
    (-23.0, 11.0, 160.0),
    (-33.0, 22.0, 148.0),
    (-41.0, 33.0, 132.0),
    (-46.0, 40.0, 114.0),
    (-48.0, 43.5, 96.0),
    (-48.0, 44.0, 72.0),
])
# Radius des Schwanzes über die Höhe (z -> r)
_RZ = np.array([(70, 12.0), (80, 16.5), (92, 19.5), (105, 19.0), (120, 16.0), (135, 13.0),
                (150, 10.5), (170, 9.0), (192, 8.5)])
_r = PchipInterpolator(_RZ[:, 0], _RZ[:, 1])


def _centerline(n=40):
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_CTRL, axis=0), axis=1))])
    cs = CubicSpline(t, _CTRL, bc_type="natural")
    tt = np.linspace(0, t[-1], n)
    return cs(tt), cs(tt, 1)


def _frames(pts, tan):
    n1s = []
    n1 = np.array([0, 1.0, 0])
    for t in tan:
        t = unit(t)
        n1 = unit(n1 - t * np.dot(n1, t))
        n1s.append(n1)
    n1s = np.array(n1s)
    n2s = np.array([unit(np.cross(unit(t), n1)) for t, n1 in zip(tan, n1s)])
    return n1s, n2s


def tail_strands():
    pts, tan = _centerline(80)
    n1s, n2s = _frames(pts, tan)
    R = np.array([float(_r(p[2])) for p in pts])
    M = len(pts)
    out = []
    # Kern
    idx = np.linspace(0, M - 1, 18).astype(int)
    out.append(strand(pts[idx], 2 * 0.6 * R[idx], 2 * 0.6 * R[idx], n1s[idx]))
    # Anlagepolster oben (flach an der Platte)
    pad = np.array([(-11.0, 0, 181.0), (-11.0, 0.3, 174.0), (-11.6, 0.8, 164.0), (-14.0, 2.0, 154.0),
                    (-20.0, 5.0, 146.0), (-28.0, 9.5, 138.0)])
    out.append(strand(pad, [16, 24, 24, 17, 9, 3], [12, 12, 12, 9, 5, 2.5], (0, 1, 0)))
    # Kappe oben + kleiner Haarwirbel am Ansatz
    out.append(cq.Solid.makeSphere(7.5, angleDegrees1=-90).translate(V(-12.0, 0.0, 178.0)))
    for a in (-0.9, 0.0, 0.9):
        d = np.array([-math.cos(a) * 0.6, math.sin(a), 0.0])
        p0 = np.array([-12.0, 0, 181.0])
        pts2 = [p0 - np.array([0, 0, 6]), p0 + d * 4 + np.array([0, 0, 1]), p0 + d * 9 + np.array([0, 0, -3]),
                p0 + d * 11 + np.array([0, 0, -9]), p0 + d * 8 + np.array([0, 0, -17])]
        out.append(strand(pts2, [8, 10, 9, 6, 2], [6, 7, 6, 4, 2], np.cross(d, [0, 0, 1])))
    return out


def tail_locks():
    """Lange, gewellte Bandsträhnen rund um den Kern (wie die Stirnlocken), unten aufgefächert."""
    from .ribbon import ribbon
    pts, tan = _centerline(120)
    n1s, n2s = _frames(pts, tan)
    R = np.array([float(_r(p[2])) for p in pts])
    M = len(pts)
    rng = np.random.default_rng(11)
    out = []
    N = 11
    for k in range(N):
        th0 = 2 * math.pi * k / N + rng.uniform(-0.1, 0.1)
        twist = rng.uniform(0.3, 0.6)
        amp = rng.uniform(1.8, 3.2)
        ph = rng.uniform(0, 2 * math.pi)
        i0 = int(rng.uniform(2, 10))
        i1 = M - 1 if k % 3 != 1 else int(M * rng.uniform(0.82, 0.92))
        sel = np.linspace(i0, i1, 26).astype(int)
        P, Nn, W, T, Bk = [], [], [], [], []
        for j, i in enumerate(sel):
            u = i / (M - 1)
            v = j / (len(sel) - 1)
            th = th0 + twist * u
            d = math.cos(th) * n1s[i] + math.sin(th) * n2s[i]
            side = np.cross(unit(tan[i]), d)
            tipf = max(0.0, (v - 0.8) / 0.2)
            flare = 3.0 * max(0.0, (u - 0.7) / 0.3) ** 1.3
            rr = R[i] * 0.72 + flare
            wv = amp * math.sin(3.2 * math.pi * u + ph)
            P.append(pts[i] + d * rr + side * wv)
            Nn.append(d)
            W.append((2 * math.pi * R[i] * 0.72 / N * 1.55) * (1 - 0.75 * tipf ** 1.5) + 0.6)
            T.append(R[i] * 0.42 * (1 - 0.6 * tipf) + 0.4)
            Bk.append(rr - R[i] * 0.45)
        out.append(ribbon(P, Nn, W, T, grooves=2 if max(W) > 9 else 1, gdepth=0.36, expo=0.8, back=Bk))
    return out


def build_tail(parts):
    from .mesh import to_manifold, union, subtract
    mans = [to_manifold(s, 0.05, 0.25) for s in tail_strands()]
    from .head import tm2man
    tail = union(mans + [tm2man(l) for l in tail_locks()])
    cuts = [to_manifold(cq.Solid.makeBox(100, 200, 200, V(TAIL_X, -100, 0))),            # Anlagefläche
            to_manifold(cq.Solid.makeBox(200, 200, 50, V(-150, -100, TAIL_Z0 - 50)))]   # Druckbett
    for y, z in SCREWS:
        cuts.append(to_manifold(insert_hole((TAIL_X, y, z), (-1, 0, 0), INSERT_L_STD, tip_up=(0, 0, 1))))
    from .mesh import printable_fill, printable_carve
    keep = union(cuts)
    tail = subtract(tail, cuts)
    tail = printable_fill(tail, TAIL_Z0, 0.2, keep_out=keep)     # 45°-Füllung unter Lockenspitzen
    tail = printable_carve(subtract(tail, [keep]), TAIL_Z0)
    tail = union([c for c in tail.decompose() if c.volume() > 5.0])

    # Rückplatte: Senkbohrungen von innen
    rp = parts["rueckplatte"]["shape"]
    rcuts = list(parts.get("_rueckplatte_cuts", []))
    for y, z in SCREWS:
        rcuts.append(csk_hole((X_REAR, y, z), (-1, 0, 0), PLATE_T + 1))
    parts["rueckplatte"]["shape"] = cut_all(rp, rcuts).clean()

    return {"schwanz": dict(mesh=tail, shape=None, color="braun", up=(0, 0, 1), qty=1, layer_check=True,
                            desc="Schwanz mit Büschel, 2x M3 von innen durch die Rückplatte")}
