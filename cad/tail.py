"""Schwanz mit Haarbüschel. Liegt oben flach an der Rückplatte an (2x M3 von innen, Ruthex),
löst sich nach unten mit < 45° von der Platte und endet im Büschel. Druck aufrecht, Büschel unten."""
import math
import numpy as np
import cadquery as cq
from scipy.interpolate import CubicSpline, PchipInterpolator

from .params import *
from .util import V, unit, strand, teardrop, csk_hole, insert_hole, cut_all

TAIL_X = X_REAR - PLATE_T          # Anlagefläche (x = -8)
TAIL_Z0 = 54.0                     # Unterkante Büschel = Druckbett
SCREWS = [(-6.5, 160.0), (6.5, 160.0)]

_CTRL = np.array([
    (-12.0, 0.0, 182.0),
    (-12.8, -1.5, 170.0),
    (-16.5, -7.0, 153.0),
    (-24.0, -16.5, 131.0),
    (-32.0, -26.0, 109.0),
    (-37.5, -33.0, 89.0),
    (-39.5, -36.0, 71.0),
    (-40.0, -37.0, 50.0),
])
# Radius des Schwanzes über die Höhe (z -> r)
_RZ = np.array([(48, 13.0), (58, 14.5), (68, 17.5), (80, 19.5), (94, 18.5), (108, 14.0), (122, 10.5),
                (140, 8.5), (165, 8.0), (190, 8.0)])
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
    rng = np.random.default_rng(5)
    # Locken: welliger Verlauf, verschiedene Längen; kurze Locken tauchen unten in den Kern ein
    N = 12
    for k in range(N):
        th0 = 2 * math.pi * k / N + rng.uniform(-0.12, 0.12)
        tw = math.radians(35) + rng.uniform(-0.15, 0.15)
        amp = rng.uniform(1.5, 3.0)
        ph = rng.uniform(0, 2 * math.pi)
        short = (k % 3 == 1)
        i0 = int(rng.uniform(0, 6))
        i1 = M - 1 if not short else int(M * rng.uniform(0.80, 0.88))
        sel = np.linspace(i0, i1, 16).astype(int)
        P, W, T, S = [], [], [], []
        for j, i in enumerate(sel):
            u = i / (M - 1)
            v = j / (len(sel) - 1)
            th = th0 + tw * u + amp * 0.05 * math.sin(3 * math.pi * u + ph)
            d = math.cos(th) * n1s[i] + math.sin(th) * n2s[i]
            rr = R[i] * 0.68
            if short and v > 0.75:            # langsam in den Kern eintauchen
                rr *= 1.0 - (v - 0.75) / 0.25 * 0.85
            wv = amp * math.sin(4 * math.pi * u + ph)
            side = np.cross(unit(tan[i]), d)
            P.append(pts[i] + d * rr + side * wv)
            fac = 1.0 if not (short and v > 0.75) else 1.0 - (v - 0.75) / 0.25 * 0.8
            W.append(2 * math.pi * R[i] / N * 1.45 * fac)
            T.append(R[i] * 0.6 * fac)
            S.append(side)
        out.append(strand(P, W, T, S))
    # äußere Büschel-Locken (bauschig), enden am Druckbett
    for k in range(7):
        th0 = 2 * math.pi * k / 7 + 0.3
        sel = np.linspace(int(M * 0.55), M - 1, 12).astype(int)
        P, W, T, S = [], [], [], []
        for j, i in enumerate(sel):
            v = j / (len(sel) - 1)
            th = th0 + 0.5 * v
            d = math.cos(th) * n1s[i] + math.sin(th) * n2s[i]
            bul = math.sin(math.pi * min(1.0, v * 1.15)) ** 0.8
            rr = R[i] * (0.55 + 0.5 * bul)
            side = np.cross(unit(tan[i]), d)
            P.append(pts[i] + d * rr)
            W.append(9 + 4 * bul)
            T.append(4.5 + 3 * bul)
            S.append(side)
        out.append(strand(P, W, T, S))
    # Anlagepolster oben (flach an der Platte)
    pad = np.array([(-11.0, 0, 183.0), (-11.0, -0.3, 174.0), (-11.6, -0.8, 160.0), (-13.5, -2.0, 146.0),
                    (-15.2, -3.6, 138.0), (-18.4, -7.8, 130.5), (-22.5, -13.0, 121.5)])
    out.append(strand(pad, [16, 24, 24, 17, 9, 5, 2], [12, 12, 12, 9, 5, 3.5, 2], (0, 1, 0)))
    # Kappe oben + kleiner Haarwirbel am Ansatz
    out.append(cq.Solid.makeSphere(7.5).translate(V(-12.0, 0.0, 180.0)))
    for a in (-0.9, 0.0, 0.9):
        d = np.array([-math.cos(a) * 0.6, math.sin(a), 0.0])
        p0 = np.array([-12.0, 0, 184.0])
        pts2 = [p0 - np.array([0, 0, 6]), p0 + d * 4 + np.array([0, 0, 1]), p0 + d * 9 + np.array([0, 0, -3]),
                p0 + d * 11 + np.array([0, 0, -9]), p0 + d * 8 + np.array([0, 0, -17])]
        out.append(strand(pts2, [8, 10, 9, 6, 2], [6, 7, 6, 4, 2], np.cross(d, [0, 0, 1])))
    return out


def build_tail(parts):
    from .mesh import to_manifold, union, subtract
    mans = [to_manifold(s, 0.05, 0.25) for s in tail_strands()]
    tail = union(mans)
    cuts = [to_manifold(cq.Solid.makeBox(100, 200, 200, V(TAIL_X, -100, 0))),            # Anlagefläche
            to_manifold(cq.Solid.makeBox(200, 200, 50, V(-150, -100, TAIL_Z0 - 50)))]   # Druckbett
    for y, z in SCREWS:
        cuts.append(to_manifold(insert_hole((TAIL_X, y, z), (-1, 0, 0), INSERT_L_STD, tip_up=(0, 0, 1))))
    tail = subtract(tail, cuts)
    tail = union([c for c in tail.decompose() if c.volume() > 5.0])

    # Rückplatte: Senkbohrungen von innen
    rp = parts["rueckplatte"]["shape"]
    rcuts = list(parts.get("_rueckplatte_cuts", []))
    for y, z in SCREWS:
        rcuts.append(csk_hole((X_REAR, y, z), (-1, 0, 0), PLATE_T + 1))
    parts["rueckplatte"]["shape"] = cut_all(rp, rcuts).clean()

    return {"schwanz": dict(mesh=tail, shape=None, color="holz", up=(0, 0, 1), qty=1,
                            overhang_ok=10.0,   # nur Locken-Spitzen, je Stelle <= 2 mm²
                            desc="Schwanz mit Büschel, 2x M3 von innen durch die Rückplatte")}
