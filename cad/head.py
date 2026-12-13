"""Kopf (Holz, zottelig), Maul (Beige), Hörner (Beige), Augen (Schwarz)."""
import math
import numpy as np
import cadquery as cq
from scipy.interpolate import PchipInterpolator

from .params import *
from .util import (V, unit, strand, loft_sections, cyl, teardrop, fuse_all, cut_all, superellipse_pts,
                   yz_face, extrude_x, _orient_solid)
from .body import head_envelope

UP_Z = (0, 0, 1)

# ------------------------------------------------------------------ Kern (analytisch)
XC = 196.0           # vertikale Kopfachse
X_BACK = 160.0       # Rückseite roh (Kapuze), wird durch Hüllkörper beschnitten
# z, halbe Breite, Front-Tiefe (ab XC), Exponent Front
_CORE = np.array([
    #  z     w     a     n
    [52.0, 49.0, 25.0, 2.4],
    [70.0, 58.0, 33.0, 2.4],
    [90.0, 66.0, 38.0, 2.6],
    [110.0, 72.0, 40.0, 2.8],
    [130.0, 74.0, 40.0, 2.8],
    [150.0, 73.0, 39.0, 2.7],
    [166.0, 69.0, 35.0, 2.6],
    [180.0, 61.0, 29.0, 2.4],
    [191.0, 50.0, 21.0, 2.3],
    [199.0, 35.0, 12.0, 2.2],
    [204.0, 18.0, 5.0, 2.2],
])
_w = PchipInterpolator(_CORE[:, 0], _CORE[:, 1])
_a = PchipInterpolator(_CORE[:, 0], _CORE[:, 2])
_n = PchipInterpolator(_CORE[:, 0], _CORE[:, 3])
CORE_Z0, CORE_Z1 = _CORE[0, 0], _CORE[-1, 0]


def core_r(z, phi):
    """Radius des Kerns in Höhe z, Winkel phi (0 = vorne/+X, 90° = links/+Y)."""
    z = float(np.clip(z, CORE_Z0, CORE_Z1))
    w, a, n = float(_w(z)), float(_a(z)), float(_n(z))
    c = XC - X_BACK + 6.0       # hinten
    p = math.radians(phi)
    cp, sp = math.cos(p), math.sin(p)
    A = a if cp >= 0 else c
    nn = n if cp >= 0 else 4.0
    return 1.0 / ((abs(cp) / A) ** nn + (abs(sp) / w) ** nn) ** (1.0 / nn)


def core_pt(z, phi, off=0.0):
    r = core_r(z, phi) + off
    p = math.radians(phi)
    return np.array([XC + r * math.cos(p), r * math.sin(p), z])


def phi_for_y(z, y):
    """Winkel phi (vorne, -90..90), bei dem der Kern in Höhe z die Breite y hat."""
    lo, hi = (0.0, 90.0) if y > 0 else (-90.0, 0.0)
    for _ in range(40):
        m = (lo + hi) / 2
        if (core_pt(z, m)[1] < y) == (y > 0):
            lo, hi = (m, hi) if y > 0 else (lo, m)
        else:
            lo, hi = (lo, m) if y > 0 else (m, hi)
    return (lo + hi) / 2


def core_normal(z, phi, h=0.5):
    p0 = core_pt(z, phi)
    du = core_pt(z, phi + h) - core_pt(z, phi - h)
    dv = core_pt(z + h, phi) - core_pt(z - h, phi)
    n = np.cross(du, dv)
    n = unit(n)
    if np.dot(n, p0 - np.array([XC, 0, z])) < 0:
        n = -n
    return n


def build_core():
    zs = list(np.linspace(CORE_Z0, CORE_Z1, 23))
    wires = []
    for z in zs:
        pts = [core_pt(z, phi) for phi in np.linspace(0, 360, 48, endpoint=False)]
        wires.append(cq.Wire.assembleEdges([cq.Edge.makeSpline([V(*p) for p in pts], periodic=True)]))
    return loft_sections(wires)


# ------------------------------------------------------------------ Strahl-Treffer
def ray_hit(shape, origin, direction, far=False):
    from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
    from OCP.gp import gp_Lin, gp_Pnt, gp_Dir
    it = IntCurvesFace_ShapeIntersector()
    it.Load(shape.wrapped, 1e-4)
    it.Perform(gp_Lin(gp_Pnt(*map(float, origin)), gp_Dir(*map(float, unit(direction)))), -1e5, 1e5)
    best = None
    for i in range(1, it.NbPnt() + 1):
        w = it.WParameter(i)
        if best is None or (w > best[0] if far else w < best[0]):
            p = it.Pnt(i)
            best = (w, np.array([p.X(), p.Y(), p.Z()]))
    return None if best is None else best[1]


# ------------------------------------------------------------------ Maul
MZ = 118.0           # Mitte Maul (z)
MX0 = 233.0          # Rückseite Maul
MOUTH_Y = -27.0      # Mundwinkel mit Fadenführung (linke Bildseite = rechte Kuhseite)
MOUTH_Z = 104.0      # Oberkante Fadenschlitz
MB_W, MB_H = 76.0, 42.0   # Maul-Rückseite


def muzzle_sections(off=0.0):
    # x, Breite, Höhe, z-Mitte, Exponent
    sec = [
        (MX0, MB_W, MB_H, MZ, 2.9),
        (MX0 + 10, 82, 47, MZ, 2.7),
        (MX0 + 21, 81, 46, MZ - 0.5, 2.55),
        (MX0 + 30, 73, 40, MZ - 1.0, 2.4),
        (MX0 + 37, 58, 30, MZ - 1.5, 2.3),
        (MX0 + 41, 36, 17, MZ - 2.0, 2.2),
        (MX0 + 42.8, 16, 7, MZ - 2.2, 2.0),
    ]
    return [(x, w + 2 * off, h + 2 * off, zc, n) for x, w, h, zc, n in sec]


def muzzle_solid(off=0.0):
    wires = []
    for x, w, h, zc, n in muzzle_sections(off):
        pts = superellipse_pts(w / 2, h / 2, n, 0, zc, 64)
        wires.append(cq.Wire.assembleEdges([cq.Edge.makeSpline([V(x, y, z) for y, z in pts], periodic=True)]))
    return loft_sections(wires)


def muzzle_pegs():
    pegs = []
    for s in (-1, 1):
        f = yz_face([(s * 16 - 3.5, MZ), (s * 16, MZ + 3.5), (s * 16 + 3.5, MZ), (s * 16, MZ - 3.5)])
        pegs.append(extrude_x(f, MX0 - 2, MX0 + 7))
    return pegs


def build_muzzle():
    m = muzzle_solid()
    cuts = []
    # Löcher für Rauten-Zapfen
    for s in (-1, 1):
        r = 3.5 + TOL_PRESS * 1.414
        f = yz_face([(s * 16 - r, MZ), (s * 16, MZ + r), (s * 16 + r, MZ), (s * 16, MZ - r)])
        cuts.append(extrude_x(f, MX0 - 1, MX0 + 7.5))
        # Pyramidenspitze statt flacher Decke (Druck mit +X nach oben)
        x1 = MX0 + 7.5
        base = cq.Wire.makePolygon([V(x1, s * 16 - r, MZ), V(x1, s * 16, MZ + r),
                                    V(x1, s * 16 + r, MZ), V(x1, s * 16, MZ - r)], close=True)
        tip = cq.Wire.makePolygon([V(x1 + r, s * 16 - 0.05, MZ), V(x1 + r, s * 16, MZ + 0.05),
                                   V(x1 + r, s * 16 + 0.05, MZ), V(x1 + r, s * 16, MZ - 0.05)], close=True)
        cuts.append(loft_sections([base, tip], ruled=True))
    # Nasenlöcher
    for s in (-1, 1):
        p = ray_hit(m, (MX0 + 80, s * 15.5, MZ + 7), (-1, 0, 0))
        e = cq.Solid.makeSphere(1.0)
        e = e.transformGeometry(cq.Matrix([[6.5, 0, 0, 0], [0, 4.6, 0, 0], [0, 0, 7.6, 0]]))
        e = e.rotate(V(0, 0, 0), V(1, 0, 0), s * 30)
        cuts.append(e.translate(V(*(p + np.array([0.4, 0, 0])))))
    # Lächeln (Kerbe)
    path = []
    for t in np.linspace(-1, 1, 17):
        y = t * (-MOUTH_Y)
        z = MOUTH_Z + 1.0 - 3.5 * (1 - t * t)
        p = ray_hit(m, (MX0 + 80, y, z), (-1, 0, 0))
        path.append(p - np.array([0.3, 0, 0]))
    path = np.array(path)
    groove = strand(path, [4.0] * len(path), [2.2] * len(path), (1, 0, 0))
    cuts.append(groove)
    # Fadenkerbe im linken Mundwinkel (durchgehend nach hinten)
    cuts.append(cq.Solid.makeBox(60, 2.4, MOUTH_Z - 85.0, V(MX0 - 5, MOUTH_Y - 1.2, 85)))
    from .mesh import to_manifold, subtract
    mesh = subtract(to_manifold(m, 0.03, 0.15), [to_manifold(c, 0.03, 0.15) for c in cuts])
    m = cut_all(m, cuts).clean()
    return m, mesh


# ------------------------------------------------------------------ Augen
EYE_D = 12.0


def eye_solid():
    """Auge entlang +Z gebaut: Zapfen (z<0), Kegel, Kuppel. Ursprung = Kegelrand (Oberfläche)."""
    r = EYE_D / 2
    peg = cq.Solid.makeCylinder(2.0, 4.0, V(0, 0, -4.0 - 3.0))
    cone = cq.Solid.makeCone(2.0, r, r - 2.0, V(0, 0, -(r - 2.0)))
    dome = cq.Solid.makeSphere(r, angleDegrees1=0, angleDegrees2=90).transformGeometry(
        cq.Matrix([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0.62, 0]]))
    return fuse_all([peg, cone, dome])


def eye_socket(loc_p, d):
    """Sitz für das Auge: Zapfenloch + Kegel + Freiraum nach vorne (Tropfenform, Spitze oben)."""
    r = EYE_D / 2 + TOL_PRESS
    cone = cq.Solid.makeCone(2.0 + TOL_PRESS, r, r - 2.0, V(0, 0, -(r - 2.0)))
    cone = _orient_solid(cone, loc_p, d)
    top = teardrop(loc_p, d, 2 * r, 8.0, (0, 0, 1))
    peg = teardrop(np.asarray(loc_p) - np.asarray(d) * 7.5, d, 2 * (2.0 + TOL_PRESS), 5.0, (0, 0, 1))
    return [peg, cone, top]


# ------------------------------------------------------------------ Hörner
def horn_path(s):
    """Mittellinie des Horns (Montagelage). s = +1 links, -1 rechts."""
    ctrl = [
        (192.0, 52.0, 186.0),
        (196.0, 72.0, 192.0),
        (199.0, 92.0, 202.0),
        (202.0, 106.0, 216.0),
        (204.0, 111.0, 231.0),
        (203.0, 109.0, 243.0),
    ]
    return np.array([(x, s * y, z) for x, y, z in ctrl])


def horn_samples(s, n=16):
    from scipy.interpolate import CubicSpline
    ctrl = horn_path(s)
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ctrl, axis=0), axis=1))])
    cs = CubicSpline(t, ctrl, bc_type="natural")
    tt = np.linspace(0, t[-1], n)
    pts = cs(tt)
    u = tt / t[-1]
    rad = 12.6 * (1 - u) ** 0.85 + 2.6 * u
    return pts, rad


def horn_raw(s):
    pts, rad = horn_samples(s)
    t_end = unit(pts[-1] - pts[-2])
    pts = np.vstack([pts, pts[-1] + t_end * 2.2, pts[-1] + t_end * 3.6])
    rad = np.concatenate([rad, [rad[-1] * 0.7, 0.6]])
    return strand(pts, 2 * rad, 2 * rad, (1, 0, 0))


def horn_frame(s):
    """Druckrichtung (Montagelage) und Ebene der Hornwurzel."""
    pts = horn_path(s)
    t0 = unit(pts[1] - pts[0])
    t1 = unit(pts[-1] - pts[-2])
    up = unit(t0 + t1)          # Winkelhalbierende -> Druck-oben
    return up


# ------------------------------------------------------------------ Aufbau
def mesh_ray(tm, origin, direction):
    loc, idx, _ = tm.ray.intersects_location([origin], [unit(direction)])
    if len(loc) == 0:
        return None
    d = np.linalg.norm(loc - np.asarray(origin), axis=1)
    return loc[np.argmin(d)]


def build_head(body_parts=None, fur=True):
    from .mesh import to_manifold, union, subtract, to_trimesh
    import time
    t0 = time.time()
    parts = {}
    core = build_core()
    mans = [to_manifold(core, 0.05, 0.2)]
    if fur:
        from .fur import fur_waypoints, make_strand
        from .fur import tuft_strands, ear_strands
        for g, lst in fur_waypoints().items():
            for wp in lst:
                mans.append(to_manifold(make_strand(core_pt, core_normal, wp), 0.05, 0.25))
        for st in ear_strands(1) + ear_strands(-1):
            mans.append(to_manifold(st, 0.05, 0.25))
    head = union(mans)
    print(f"   Kopf: {len(mans)} Körper vereinigt ({time.time()-t0:.1f}s)")
    adds, cuts = [], []
    # Unterseite plan (Druckbett)
    cuts.append(to_manifold(cq.Solid.makeBox(400, 400, 50, V(0, -200, CORE_Z0 - 50))))

    # ---- Hörner: Auflagefläche, Zapfen
    horns = {}
    pegs = []
    for s, nm in ((1, "horn_links"), (-1, "horn_rechts")):
        up = horn_frame(s)
        pts = horn_path(s)
        root = pts[0] + unit(pts[1] - pts[0]) * 4.0
        h = horn_raw(s)
        big = _orient_solid(cq.Solid.makeBox(200, 200, 100, V(-100, -100, -100)), root, up)
        h = h.cut(big)
        peg_len, peg_d = 10.0, 10.0
        rh = peg_d / 2 + TOL_PRESS
        h = h.cut(_orient_solid(cq.Solid.makeCylinder(rh, peg_len + 1.0, V(0, 0, -0.5)), root, up))
        # Kegelspitze statt flacher Decke im Sackloch
        h = h.cut(_orient_solid(cq.Solid.makeCone(rh, 0.05, rh, V(0, 0, peg_len + 0.49)), root, up))
        horns[nm] = (h, up)
        adds.append(to_manifold(_orient_solid(cq.Solid.makeCylinder(9.0, 18.0, V(0, 0, -18.0)), root, up)))
        hm = to_manifold(h, 0.1, 0.3)
        a1 = unit(np.cross(up, (1, 0, 0)))
        a2 = np.cross(up, a1)
        sweep = []
        for k in np.arange(0, 60, 1.0):
            for j in ((0, 0), (0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3)):
                sweep.append(hm.translate(tuple(up * k + a1 * j[0] + a2 * j[1])))
        cuts.append(union(sweep))
        pegs.append(to_manifold(_orient_solid(cq.Solid.makeCylinder(peg_d / 2, peg_len, V(0, 0, -1.0)), root, up)))

    # ---- Maul
    sec = muzzle_sections(TOL_PRESS)[1]
    cuts.append(to_manifold(muzzle_solid(TOL_PRESS)))
    sface = yz_face(superellipse_pts(sec[1] / 2, sec[2] / 2, sec[4], 0, sec[3], 96)).translate(V(MX0, 0, 0))
    cuts.append(to_manifold(cq.Solid.extrudeLinear(sface, V(80, 0, 0))))
    cuts.append(to_manifold(cq.Solid.extrudeLinear(sface, V(60, 0, 60))))
    cuts.append(to_manifold(extrude_x(yz_face(superellipse_pts(MB_W / 2 + TOL_PRESS, MB_H / 2 + TOL_PRESS, 3.2, 0, MZ, 64)),
                                      MX0, MX0 + 12)))
    adds.append(to_manifold(extrude_x(yz_face(superellipse_pts(MB_W / 2 - 1, MB_H / 2 - 1, 3.2, 0, MZ, 64)), MX0 - 30, MX0)))
    head = union([head] + adds)
    head = subtract(head, cuts)
    head = union([head] + pegs + [to_manifold(p) for p in muzzle_pegs()])

    # ---- Augen
    eyes = {}
    tm = to_trimesh(head)
    ecuts = []
    for s, nm in ((1, "auge_links"), (-1, "auge_rechts")):
        d = unit((1.0, s * 0.30, 0.05))
        tgt = np.array([XC, s * 31.0, 147.0])
        p = mesh_ray(tm, tgt + d * 200, -d)
        loc_p = p - d * 1.2
        ecuts += [to_manifold(x) for x in eye_socket(loc_p, d)]
        eyes[nm] = (_orient_solid(eye_solid(), loc_p, d), d)

    # ---- Rückseite (Aufschieben von oben), Ebene, Fadenschlitz
    ecuts.append(to_manifold(head_envelope()))
    ecuts.append(to_manifold(cq.Solid.makeBox(100, 400, 400, V(X_BACK - 100, -200, 0))))
    ecuts.append(to_manifold(cq.Solid.makeBox(150, 2.2, MOUTH_Z - 30, V(X_BACK - 5, MOUTH_Y - 1.1, 30))))
    # Giebel über dem Schlitz (keine flache Decke)
    gf = yz_face([(MOUTH_Y - 1.1, MOUTH_Z - 0.01), (MOUTH_Y + 1.1, MOUTH_Z - 0.01), (MOUTH_Y, MOUTH_Z + 1.1)])
    ecuts.append(to_manifold(extrude_x(gf, X_BACK - 5, X_BACK + 145)))
    head = subtract(head, ecuts)
    head = union([c for c in head.decompose() if c.volume() > 5.0])
    print(f"   Kopf fertig ({time.time()-t0:.1f}s)")

    parts["kopf"] = dict(mesh=head, shape=None, color="holz", up=UP_Z, qty=1,
                         # Rest: verstreute Rundungen von Strähnenspitzen, je Stelle <= 3,5 mm²
                         overhang_ok=25.0,
                         desc="Kopf mit Fell, wird von oben aufgeschoben")
    mshape, mmesh = build_muzzle()
    parts["maul"] = dict(shape=mshape, mesh=mmesh, color="beige", up=(1, 0, 0), qty=1,
                         desc="Maul mit Nasenlöchern, Lächeln und Fadenkerbe")
    for nm, (h, up) in horns.items():
        parts[nm] = dict(shape=h, color="beige", up=tuple(up), qty=1, desc="Horn (auf Zapfen gepresst)")
    for nm, (e, d) in eyes.items():
        parts[nm] = dict(shape=e, color="schwarz", up=tuple(d), qty=1, desc="Auge (eingepresst)")
    return parts
