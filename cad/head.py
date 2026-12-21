"""Kopf (Holz, Fell aus Bandsträhnen), Maul (Beige, abnehmbar, Fadenführung), Hörner (Beige),
Ohren (Holz, separat, flach gedruckt), Augen (Schwarz).

Alles wird im Kopf-eigenen System gebaut (Gesicht blickt nach +X) und dann mit head_tf()
um HEAD_YAW um die senkrechte Achse gedreht."""
import math
import numpy as np
import cadquery as cq
import manifold3d as m3

from .params import *
from .util import V, unit, strand, loft_sections, teardrop, fuse_all, cut_all, superellipse_pts, _orient_solid
from .headcore import core_pt, core_normal, phi_for_y, core_mesh, XC, HEAD_Z0, CORE_Z1
from .mesh import union, subtract, to_manifold

HEAD_YAW = 28.0                     # Grad, + = Gesicht zur linken Kuhseite (+Y)
PIVOT = np.array([HEAD_BACK_X, 0.0, 0.0])


# ------------------------------------------------------------------ Transformation Kopf-lokal -> Montage
def head_R():
    a = math.radians(HEAD_YAW)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])


def tf_dir(d):
    return head_R() @ np.asarray(d, float)


def tf_man(m):
    R = head_R()
    M = np.hstack([R, (PIVOT - R @ PIVOT)[:, None]])
    return m.transform(M)


def tf_shape(s):
    if abs(HEAD_YAW) < 1e-9:
        return s
    return s.rotate(V(*PIVOT), V(*(PIVOT + [0, 0, 1])), HEAD_YAW)


def largest_component(man):
    """Größte zusammenhängende Komponente (speicherschonend statt Manifold.decompose)."""
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    mesh = man.to_mesh()
    V = np.asarray(mesh.vert_properties)[:, :3]
    F = np.asarray(mesh.tri_verts)
    nv = len(V)
    rows = np.concatenate([F[:, 0], F[:, 1]])
    cols = np.concatenate([F[:, 1], F[:, 2]])
    g = sp.coo_matrix((np.ones(len(rows), np.int8), (rows, cols)), shape=(nv, nv))
    n, lab = connected_components(g, directed=False)
    if n <= 1:
        return man
    fl = lab[F[:, 0]]
    vol = np.zeros(n)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    np.add.at(vol, fl, np.einsum("ij,ij->i", a, np.cross(b, c)) / 6.0)
    keep = int(np.argmax(vol))
    print(f"   lose Splitter entfernt: {n - 1} Stück, zusammen {np.abs(vol).sum() - abs(vol[keep]):.1f} mm³")
    Fk = F[fl == keep]
    used, inv = np.unique(Fk, return_inverse=True)
    return m3.Manifold(m3.Mesh(vert_properties=V[used].astype(np.float32),
                               tri_verts=inv.reshape(-1, 3).astype(np.uint32)))


def tm2man(tm):
    m = m3.Manifold(m3.Mesh(vert_properties=np.asarray(tm.vertices, np.float32),
                            tri_verts=np.asarray(tm.faces, np.uint32)))
    if m.status().name != "NoError":
        raise RuntimeError(f"Netz nicht geschlossen: {m.status()}")
    return m


def CS(pts):
    return m3.CrossSection([np.asarray(pts, float)])


def yz_prism(cs, x0, x1):
    """CrossSection in (y, z) -> Prisma entlang X von x0 bis x1."""
    m = m3.Manifold.extrude(cs, float(x1 - x0))
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def ray_hit(shape, origin, direction):
    from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
    from OCP.gp import gp_Lin, gp_Pnt, gp_Dir
    it = IntCurvesFace_ShapeIntersector()
    it.Load(shape.wrapped, 1e-4)
    it.Perform(gp_Lin(gp_Pnt(*map(float, origin)), gp_Dir(*map(float, unit(direction)))), -1e5, 1e5)
    best = None
    for i in range(1, it.NbPnt() + 1):
        w = it.WParameter(i)
        if w > 0 and (best is None or w < best[0]):
            p = it.Pnt(i)
            best = (w, np.array([p.X(), p.Y(), p.Z()]))
    return None if best is None else best[1]


def sweep(man, direction, length, step=1.0, jitter=0.2, back=0.0):
    """Einfügeweg: Teil von der Endlage aus um 0..length entlang direction verschoben, seitlich
    um jitter verbreitert (= Spiel), optional 'back' entgegen der Richtung (Spiel am Anschlag)."""
    d = unit(direction)
    a1 = unit(np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)))
    a2 = np.cross(d, a1)
    offs = [(0, 0)] if jitter <= 0 else [(0, 0), (jitter, 0), (-jitter, 0), (0, jitter), (0, -jitter)]
    out = []
    for k in np.arange(-back, length + 1e-9, step):
        for j0, j1 in offs:
            out.append(man.translate(tuple(d * k + a1 * j0 + a2 * j1)))
    return union(out)


# ------------------------------------------------------------------ Maul
MZ = 130.5              # Höhe Maulmitte
MX0 = 222.0             # Rückseite Maul (steckt in der Tasche)
MB_BOT = 107.0          # Unterkante Maul
SMILE_Z = 118.5         # tiefster Punkt des Lächelns = Fadenloch
MUZZLE_TOL = 0.20       # Steckpassung (abnehmbar)


_MSEC = np.array([  # dx, Breite, Höhe, Exponent  (hinten oben 45°, PCHIP -> kein Überschwingen)
    [0.0, 64, 35, 2.9], [7.5, 72, 41, 2.9], [15.0, 77, 46.5, 2.8], [24.0, 78, 47, 2.8],
    [31.0, 75, 45, 2.7], [36.0, 69, 41.5, 2.5]])
M_H = 47.0
M_DOME0, M_LEN = 36.0, 44.6


def muzzle_profile(dx, off=0.0, pocket=False):
    """Breite, Höhe, z-Mitte, Exponent des Maulquerschnitts bei x = MX0 + dx.
    Maul oben hinten mit 38.7° (druckbar auf der Rückseite); pocket=True: Tasche im Kopf mit
    45°-Decke (druckbar im stehenden Kopf) – der kleine Keil dazwischen bleibt verdeckt."""
    from scipy.interpolate import PchipInterpolator
    if dx <= M_DOME0:
        w, h, n = (float(PchipInterpolator(_MSEC[:, 0], _MSEC[:, i])(dx)) for i in (1, 2, 3))
    else:
        t = min(1.0, (dx - M_DOME0) / (M_LEN - M_DOME0))
        f = math.sqrt(max(0.0, 1 - t * t))
        w, h, n = 69 * f, 41.5 * f, 2.5 - 0.4 * t
    if pocket:                          # Taschendecke steigt überall mit > 45° (kein Flachdach)
        h = max(h, 30.0 + 1.1 * dx)
        if dx > 15.0:
            w, n = max(w, 78.0), 2.8
        return w + 2 * off, h + 2 * off, MB_BOT + h / 2, n
    zc = MB_BOT + h / 2 if dx <= 24 else MZ - 0.15 - (M_H - h) * 0.04
    return w + 2 * off, h + 2 * off, zc, n


def muzzle_mesh(off=0.0, nring=96, pocket=False):
    xs = np.concatenate([np.linspace(0, M_DOME0, 30), M_DOME0 + (M_LEN - M_DOME0) * np.sin(np.linspace(0, 1, 26)[1:-1] * math.pi / 2)])
    rings = []
    for dx in xs:
        w, h, zc, n = muzzle_profile(dx, off, pocket)
        pts = superellipse_pts(w / 2, h / 2, n, 0, zc, nring)
        rings.append([(MX0 + dx - (off if dx == 0 else 0), y, z) for y, z in pts[:nring]])
    V = np.array([p for r in rings for p in r])
    m = len(rings)
    F = []
    for i in range(m - 1):
        for j in range(nring):
            a0, b0 = i * nring + j, i * nring + (j + 1) % nring
            c0, d0 = (i + 1) * nring + (j + 1) % nring, (i + 1) * nring + j
            F += [(a0, b0, c0), (a0, c0, d0)]
    w, h, zc, n = muzzle_profile(M_LEN, off)
    _, _, zc0, _ = muzzle_profile(0, off)
    V = np.vstack([V, [MX0 - off, 0, zc0], [MX0 + M_LEN + off, 0, muzzle_profile(M_LEN - 0.01)[2]]])
    cb, cf = len(V) - 2, len(V) - 1
    for j in range(nring):
        F.append((cb, (j + 1) % nring, j))
        F.append((cf, (m - 1) * nring + j, (m - 1) * nring + (j + 1) % nring))
    F = np.array(F)
    mm = m3.Manifold(m3.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32)))
    if mm.status().name != "NoError" or mm.volume() <= 0:
        mm = m3.Manifold(m3.Mesh(vert_properties=V.astype(np.float32), tri_verts=F[:, ::-1].astype(np.uint32)))
    assert mm.status().name == "NoError" and mm.volume() > 0, mm.status()
    return mm


def muzzle_inside(x, y, z):
    dx = x - MX0
    if dx < 0 or dx > M_LEN:
        return False
    w, h, zc, n = muzzle_profile(dx)
    return (abs(y) / (w / 2)) ** n + (abs(z - zc) / (h / 2)) ** n <= 1.0


def muzzle_surface(y, z):
    """Vorderster Oberflächenpunkt des Mauls bei (y, z) und Normale (numerisch)."""
    def front_x(yy, zz):
        lo, hi = MX0, MX0 + M_LEN + 0.01
        if not muzzle_inside(MX0 + 20, yy, zz):
            return None
        lo = MX0 + 20
        for _ in range(50):
            mid = (lo + hi) / 2
            if muzzle_inside(mid, yy, zz):
                lo = mid
            else:
                hi = mid
        return lo
    x = front_x(y, z)
    e = 0.3
    gy = (front_x(y + e, z) - front_x(y - e, z)) / (2 * e)
    gz = (front_x(y, z + e) - front_x(y, z - e)) / (2 * e)
    return np.array([x, y, z]), unit(np.array([1.0, -gy, -gz]))


def smile_path():
    ys = [-22.5, -21.6, -19.5, -14, -7, 0, 7, 14, 19.5, 21.6, 22.5]
    zs = [SMILE_Z + d for d in (6.0, 4.0, 2.4, 1.0, 0.25, 0.0, 0.25, 1.0, 2.4, 4.0, 6.0)]
    return list(zip(ys, zs))


MUZZLE_PEGS = [(-23.0, 120.5), (23.0, 120.5)]
PEG_R = 3.4


def diamond_cs(y, z, r):
    return CS([(y - r, z), (y, z - r), (y + r, z), (y, z + r)])


def _ellipsoid(c, axes, radii):
    M = np.column_stack([np.asarray(axes[i], float) * radii[i] for i in range(3)] + [np.asarray(c, float)])
    return m3.Manifold.sphere(1.0, 48).transform(M)


def build_muzzle():
    man = muzzle_mesh()
    tools = []
    for s in (-1, 1):                               # Nasenlöcher: kleine, tiefe Tropfen (wie im Bild)
        p, n = muzzle_surface(s * 18.0, 140.0)
        n = unit(n + np.array([0, 0, -0.1]))
        l0 = unit(np.cross((0, 0, 1), n))            # waagrecht in der Maulfläche
        h0 = np.cross(n, l0)                         # nach oben
        a = math.radians(16.0)                       # oben leicht zur Mitte geneigt
        dtip = s * l0 * math.sin(a) * np.sign(l0[1] if abs(l0[1]) > 1e-6 else 1) + h0 * math.cos(a)
        tip_dir = unit(dtip)
        cs = (m3.CrossSection.circle(4.0, 40) + m3.CrossSection.circle(2.9, 32).translate((0, 3.6))).hull()
        hole = m3.Manifold.extrude(cs, 11.0).translate((0, -1.8, -10.0))   # Tiefe 10 mm, Rand 1 mm drüber
        ex = unit(np.cross(tip_dir, n))
        R = np.column_stack([ex, tip_dir, n])
        tools.append(hole.transform(np.hstack([R, p[:, None]])))
    caps = []                                       # Lächeln: Rille aus Kugelketten
    pts = []
    for y, z in smile_path():
        for k in range(1):
            p, n = muzzle_surface(y, z)
            pts.append(p - n * 0.35)
    from scipy.interpolate import CubicSpline
    pts = np.array(pts)
    t = np.linspace(0, 1, len(pts))
    cs = CubicSpline(t, pts)
    dense = cs(np.linspace(0, 1, 60))
    rad = 1.35 - 0.45 * np.abs(np.linspace(-1, 1, 60)) ** 6
    for i in range(len(dense) - 1):
        caps.append(m3.Manifold.batch_hull([m3.Manifold.sphere(rad[i], 16).translate(tuple(dense[i])),
                                            m3.Manifold.sphere(rad[i + 1], 16).translate(tuple(dense[i + 1]))]))
    tools.append(union(caps))
    for s in (-1, 1):                               # Grübchen
        p, n = muzzle_surface(s * 24.0, SMILE_Z + 6.8)
        tools.append(m3.Manifold.sphere(1.8, 24).translate(tuple(p - n * 0.6)))
    front, _ = muzzle_surface(0, SMILE_Z)
    tools.append(thread_muzzle_cuts(front[0]))
    for y, z in MUZZLE_PEGS:                        # Rautenlöcher mit Spitzdach (Druck: Rückseite unten)
        r = PEG_R + MUZZLE_TOL * 1.414
        tools.append(yz_prism(diamond_cs(y, z, r), MX0 - 1, MX0 + 6.5))
        tip = m3.Manifold.cylinder(r, r * 1.0, 0.01, 4)
        tools.append(tip.transform(np.array([[0, 0, 1, MX0 + 6.49], [1, 0, 0, y], [0, 1, 0, z]], float)))
    return subtract(man, tools)


# ------------------------------------------------------------------ Fadenführung
THREAD_D = 2.6          # Loch im Lächeln
SLIT_W = 1.1            # Haarschlitz vom Loch nach unten (der Faden hängt genau davor)
SPIRAL_W = 1.3
SPIRAL_R = 7.0
SPIRAL_TURNS = 1.25
BACK_WALL = 3.0         # Rückwand mit Spiralschlitz
ROOM_R = 8.0            # Kegelraum zwischen Rückwand und Loch
CHANNEL_D = 5.0         # Kanal im Kopf hinter dem Maul


def spiral_pts(n=90):
    pts = []
    for i in range(n + 1):
        t = i / n
        a = -math.pi / 2 + 2 * math.pi * SPIRAL_TURNS * t
        r = SPIRAL_R * (1 - t)
        pts.append((r * math.cos(a), SMILE_Z + r * math.sin(a)))
    return pts


def _capsules(pts, w):
    cs = []
    circ = [(w / 2 * math.cos(a), w / 2 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
    for (y0, z0), (y1, z1) in zip(pts[:-1], pts[1:]):
        cs.append(m3.CrossSection.hull_points(np.array([(y0 + cy, z0 + cz) for cy, cz in circ] +
                                              [(y1 + cy, z1 + cz) for cy, cz in circ])))
    out = cs[0]
    for c in cs[1:]:
        out = out + c
    return out


def thread_muzzle_cuts(x_front):
    """Loch im Lächeln -> Kegelraum -> Spiralschlitz in der Rückwand -> Kanal im Kopf.
    Einfädeln: Faden von unten in den Haarschlitz bis ins Loch schieben, hinter dem Maul den
    Faden 1¼ Runden durch die Spirale in die Mitte führen, Maul einstecken."""
    zb = MB_BOT - 5
    t = []
    t.append(m3.Manifold.cylinder(x_front - MX0 + 3, THREAD_D / 2, THREAD_D / 2, 24)
             .transform(np.array([[0, 0, 1, MX0], [1, 0, 0, 0], [0, 1, 0, SMILE_Z]], float)))
    slit = m3.CrossSection.square((SLIT_W, SMILE_Z - zb)).translate((-SLIT_W / 2, zb))
    # vorne schräg (45° in der Draufsicht): von vorn sieht man nicht durch den Schlitz;
    # er trifft das Loch an der Oberfläche, dahinter läuft er seitlich versetzt in den Kegelraum
    k, sl = 1.0, 6.0
    xf = x_front - sl
    t.append(yz_prism(slit.translate((-k * sl, 0)), MX0 + BACK_WALL, xf + 0.3))
    t.append(yz_prism(slit, xf, x_front + 3).transform(np.array([[1, 0, 0, 0], [k, 1, 0, -k * x_front], [0, 0, 1, 0]], float)))
    cone = m3.Manifold.cylinder(ROOM_R - 0.4, ROOM_R, 0.4, 48)
    t.append(cone.transform(np.array([[0, 0, 1, MX0 + BACK_WALL - 0.01], [1, 0, 0, 0], [0, 1, 0, SMILE_Z]], float)))
    sp = spiral_pts()
    cs = _capsules(sp, SPIRAL_W)
    cs = cs + m3.CrossSection.square((SPIRAL_W, sp[0][1] - zb)).translate((sp[0][0] - SPIRAL_W / 2, zb))
    t.append(yz_prism(cs, MX0 - 1, MX0 + BACK_WALL + 0.5))
    return union(t)


# ------------------------------------------------------------------ Augen
EYE_D = 10.0
EYE_Y, EYE_Z = 35.0, 161.0


def eye_solid():
    """Perle mit Zapfen, entlang +Z gebaut, Ursprung = Gesichtsoberfläche. Druck: Zapfen unten."""
    r = EYE_D / 2
    zc = r * 0.15
    zcut = zc - r * 0.55
    ball = cq.Solid.makeSphere(r, V(0, 0, zc), angleDegrees1=-90)
    ball = ball.cut(cq.Solid.makeBox(40, 40, 40, V(-20, -20, zcut - 40)))
    rc = math.sqrt(r * r - (zc - zcut) ** 2)
    neck = cq.Solid.makeCone(rc, 2.4, rc - 2.4, V(0, 0, zcut + 0.4), V(0, 0, -1))
    peg = cq.Solid.makeCylinder(2.4, 7.0, V(0, 0, zcut - 8.0))
    return fuse_all([ball, neck, peg]).clean()


def eye_frame(s):
    phi = phi_for_y(EYE_Z, s * EYE_Y)
    p = core_pt(EYE_Z, phi)
    d = unit(core_normal(EYE_Z, phi) + np.array([0.35, 0, 0]))
    return p + d * 1.0, d


def eye_socket(p, d):
    r = EYE_D / 2
    zcut = -r * 0.4
    return [teardrop(p + d * (zcut - 0.15), d, 2 * r + 0.4, 30, (0, 0, 1)),
            teardrop(p + d * (zcut - 2.6), d, 2 * (r * 0.835) + 0.4, 2.7, (0, 0, 1)),
            teardrop(p + d * (zcut - 8.6), d, 4.8 + 2 * TOL_PRESS, 7.0, (0, 0, 1))]


# ------------------------------------------------------------------ Hörner
HORN_PEG_D = 14.0
HORN_PEG_L = 12.0


def horn_path(s):
    ctrl = [(196.0, 34.0, 201.0), (199.0, 56.0, 205.0), (200.5, 77.0, 211.0),
            (200.0, 93.0, 223.0), (197.5, 100.0, 240.0), (193.5, 98.5, 257.0)]
    return np.array([(x, s * y, z) for x, y, z in ctrl])


def horn_samples(s, n=26):
    from scipy.interpolate import CubicSpline
    ctrl = horn_path(s)
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ctrl, axis=0), axis=1))])
    cs = CubicSpline(t, ctrl, bc_type="natural")
    tt = np.linspace(0, t[-1], n)
    u = tt / t[-1]
    rad = 19.5 * (1 - u) ** 0.85 + 5.8 * u ** 1.1
    return cs(tt), rad


def horn_frame(s):
    """Wurzelpunkt und Druck-/Steckrichtung (zwischen Wurzel- und Spitzentangente, leicht
    gekippt: so bleibt das ganze Horn ohne Überhang)."""
    pts = horn_path(1)
    t0 = unit(pts[1] - pts[0])
    t1 = unit(pts[-1] - pts[-2])
    base = unit(t0 + t1)
    e1 = unit(np.cross(base, (1, 0, 0)))
    e2 = unit(np.cross(base, e1))
    up = unit(base + 0.15 * e2)
    mir = np.array([1, s, 1])
    return (pts[0] + t0 * 11.0) * mir, up * mir


def build_horn(s):
    pts, rad = horn_samples(s)
    t_end = unit(pts[-1] - pts[-2])
    pts = np.vstack([pts, pts[-1] + t_end * 2.6, pts[-1] + t_end * 4.6, pts[-1] + t_end * 5.5])
    rad = np.concatenate([rad, [rad[-1] * 0.86, rad[-1] * 0.5, 0.6]])
    h = strand(pts, 2 * rad, 2 * rad, (1, 0, 0))
    root, up = horn_frame(s)
    h = h.cut(_orient_solid(cq.Solid.makeBox(300, 300, 200, V(-150, -150, -200)), root, up))
    rh = HORN_PEG_D / 2 + TOL_PRESS
    h = h.cut(_orient_solid(cq.Solid.makeCylinder(rh, HORN_PEG_L + 1.0, V(0, 0, -0.5)), root, up))
    h = h.cut(_orient_solid(cq.Solid.makeCone(rh, 0.05, rh, V(0, 0, HORN_PEG_L + 0.49)), root, up))
    return h.clean(), root, up


# ------------------------------------------------------------------ Ohren
EAR_ROOT = np.array([204.0, 46.0, 160.0])   # linkes Ohr, Kopf-lokal
EAR_LEN = 50.0          # Blatt (ohne Haarspitzen)
EAR_H = 38.0
EAR_T = 3.2             # Blattstärke; Strähnen liegen darauf (gesamt ~6.5)


def ear_frame():
    u = unit((0.45, 1.0, -0.38))                         # nach außen, vorne (Kopfdrehung!), hängend
    v = unit(np.array([0, 0, 1.0]) - u * u[2])
    w = unit(np.cross(u, v))                              # Vorderseite (x>0)
    return EAR_ROOT, u, v, w


def _leaf_pts(n=60):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x = EAR_LEN / 2 * (1 + math.cos(a))               # 0..EAR_LEN
        y = EAR_H / 2 * math.sin(a) * (0.55 + 0.45 * max(0.0, math.sin(math.pi * x / EAR_LEN)) ** 0.5) - 2.0
        pts.append((x, y))
    return pts


def _ear_locks():
    """Breite, geschnitzte Locken (wie im Bild): oben über die Muschel nach außen und dann
    nach unten hängend, an Spitze und Unterkante herabhängende Fransen.
    (x0, y0, Winkel Start, Winkel Ende, Länge, Breite); Winkel 0 = nach außen, -90 = nach unten."""
    return [(2, 14, 10, -14, 50, 15), (12, 17, 2, -34, 44, 14), (24, 16, -12, -62, 36, 13),
            (6, -11, -78, -102, 17, 12), (15, -14, -72, -96, 17, 12), (25, -15, -64, -88, 16, 12),
            (34, -13, -52, -76, 15, 11), (42, -8, -38, -62, 14, 11)]


def _ear_lines():
    """Feine Haarlinien in der Ohrmuschel (wie im Bild)."""
    return [(8, 5, -4, -16, 30), (10, 0, -12, -28, 26), (12, -5, -22, -40, 22), (10, 9, 2, -10, 28)]


EAR_LOCKS = _ear_locks()

def ear_local():
    """Ohr lokal: x nach außen, y nach oben, z = Dicke (z=0 Rückseite = Druckbett).
    Blatt + aufliegende Haarsträhnen (Spitzen über den Rand hinaus, flach auf dem Bett),
    Ohrmuschel als Mulde, Rautenzapfen + Wurzelklotz zum Einstecken in die Kopfseite."""
    from .ribbon import ribbon
    leaf = m3.Manifold.extrude(CS(_leaf_pts()), EAR_T)
    locks = []
    rng = np.random.default_rng(5)
    for k, (x0, y0, a0, a1, L, W) in enumerate(EAR_LOCKS):
        P, Wl, Tl, N = [], [], [], []
        q = np.array([x0, y0], float)
        n_s = 14
        for i in range(n_s + 1):
            t = i / n_s
            a = math.radians(a0 + (a1 - a0) * t ** 1.3)
            if i:
                q = q + np.array([math.cos(a), math.sin(a)]) * (L / n_s)
            wf = (0.65 + 0.35 * min(1, t / 0.2)) * (1 - 0.9 * max(0.0, (t - 0.45) / 0.55) ** 1.2) + 0.05
            tf = 1.0 - 0.55 * max(0.0, (t - 0.55) / 0.45)
            zc = EAR_T * (1 - min(1.0, max(0.0, (t - 0.45) / 0.35)))     # Spitzen liegen auf dem Bett
            P.append((q[0], q[1], zc)); Wl.append(W * wf); Tl.append(5.5 * tf); N.append((0, 0, 1))
        locks.append(tm2man(ribbon(P, N, Wl, Tl, grooves=3, gdepth=0.3, gspan=0.45, gwidth=0.12, k=24,
                                   expo=1.0, step=1.2)))
    for x0, y0, a0, a1, L in _ear_lines():          # flache Haarlinien auf dem Blatt (Muschel)
        P, Wl, Tl, N = [], [], [], []
        q = np.array([x0, y0], float)
        for i in range(9):
            t = i / 8
            a = math.radians(a0 + (a1 - a0) * t)
            if i:
                q = q + np.array([math.cos(a), math.sin(a)]) * (L / 8)
            P.append((q[0], q[1], EAR_T - 0.6)); Wl.append(6.0 * (1 - 0.7 * t) + 0.5); Tl.append(1.8); N.append((0, 0, 1))
        locks.append(tm2man(ribbon(P, N, Wl, Tl, grooves=2, gdepth=0.45, gspan=0.45, gwidth=0.14, k=18,
                                   expo=0.7, step=1.2)))
    ear = union([leaf] + locks)
    ear = ear ^ m3.Manifold.cube([300, 300, 50]).translate([-150, -150, 0])      # flache Rückseite
    cup = m3.Manifold.sphere(1.0, 48).scale((17, 11, 4.8)).translate((23, -0.5, EAR_T + 3.2))
    ear = ear - cup
    r = 3.2
    peg = m3.Manifold.extrude(CS([(0, 0.0), (r, r), (0, 2 * r), (-r, r)]), 13.0)
    peg = peg.transform(np.array([[0, 0, -1, 0.5], [1, 0, 0, 0], [0, 1, 0, 0]], float))   # entlang -x
    block = m3.Manifold.extrude(CS([(-12, 0), (12, 0), (12, EAR_T + 2.0), (0, EAR_T + 6.0),
                                                   (-12, EAR_T + 2.0)]), 10.0)
    block = block.transform(np.array([[0, 0, -1, 4.0], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    return union([ear, peg, block])


def build_ears():
    root, u, v, w = ear_frame()
    M = np.array([[u[0], v[0], w[0], root[0] - w[0] * EAR_T],
                  [u[1], v[1], w[1], root[1] - w[1] * EAR_T],
                  [u[2], v[2], w[2], root[2] - w[2] * EAR_T]])
    from .mesh import printable_fill, printable_carve
    left = largest_component(printable_carve(printable_fill(ear_local(), 0.0, 0.2), 0.0, report=False)).transform(M)
    right = left.mirror((0, 1, 0))
    mir = np.array([1, -1, 1])
    return {"ohr_links": (left, w, u), "ohr_rechts": (right, w * mir, u * mir)}


# ------------------------------------------------------------------ Aufbau
def _mem():
    import resource
    return f"{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.1f} GB"


def build_head(body_parts):
    import time
    from .fur import all_fur
    t0 = time.time()
    parts = {}

    head = union([tm2man(core_mesh())] + [tm2man(l) for l in all_fur()])
    adds, cuts, late = [], [], []
    pocket_cuts = []

    # Maul + Tasche (Steckweg nach vorne)
    muzzle_man = build_muzzle()
    pocket_cuts.append(sweep(muzzle_mesh(MUZZLE_TOL, 64, pocket=True), (1, 0, 0), 70, step=1.0, jitter=0.0))
    pocket_floor = superellipse_pts(36, 20, 3.0, 0, 120.5, 72)
    adds.append(yz_prism(CS(pocket_floor), MX0 - 16, MX0 + 1))
    for y, z in MUZZLE_PEGS:
        late.append(yz_prism(diamond_cs(y, z, PEG_R), MX0 - 3, MX0 + 6.0))
    print(f"   Maul ({time.time()-t0:.1f}s, {_mem()})")

    # Augen
    eyes = {}
    for s, nm in ((1, "auge_links"), (-1, "auge_rechts")):
        p, d = eye_frame(s)
        cuts += [to_manifold(c, 0.05, 0.3) for c in eye_socket(p, d)]
        eyes[nm] = (_orient_solid(eye_solid(), p, d), d)

    # Hörner: Sockel + Zapfen am Kopf, Steckweg frei
    horns = {}
    for s, nm in ((1, "horn_links"), (-1, "horn_rechts")):
        h, root, up = build_horn(s)
        horns[nm] = (h, up)
        cuts.append(sweep(to_manifold(h, 0.1, 0.3), up, 70, step=1.0, jitter=0.12))
        adds.append(to_manifold(_orient_solid(cq.Solid.makeCylinder(16.0, 24.0, V(0, 0, -24.0)), root, up)))
        late.append(to_manifold(_orient_solid(cq.Solid.makeCylinder(HORN_PEG_D / 2, HORN_PEG_L, V(0, 0, -1.0)),
                                              root, up)))
    print(f"   Hörner ({time.time()-t0:.1f}s, {_mem()})")

    # Ohren: Steckweg nach außen
    ears = build_ears()
    for nm, (e, w, u) in ears.items():
        cuts.append(sweep(e, u, 60, step=1.0, jitter=0.2))
    print(f"   Ohren ({time.time()-t0:.1f}s, {_mem()})")

    # Fadenkanal: hinter dem Maul waagrecht nach hinten, Einführschlitz von unten (Bartlücke)
    cuts.append(to_manifold(teardrop((HEAD_BACK_X - 5, 0, SMILE_Z), (1, 0, 0), CHANNEL_D,
                                     MX0 + 2 - (HEAD_BACK_X - 5), (0, 0, 1)), 0.05, 0.3))
    slit = CS([(-1.1, HEAD_Z0 - 10), (1.1, HEAD_Z0 - 10), (1.1, SMILE_Z), (0, SMILE_Z + 1.1),
                             (-1.1, SMILE_Z)])
    cuts.append(yz_prism(slit, HEAD_BACK_X - 5, MX0 + 2))     # nur bis in die Maultasche: Bart vorne bleibt zu

    from .mesh import roof_keepout
    cuts = [roof_keepout(union(cuts), HEAD_Z0, dz=0.2)] + pocket_cuts
    print(f"   Freiräume mit Dach ({time.time()-t0:.1f}s, {_mem()})")
    head = union([head] + adds)
    head = subtract(head, cuts)
    head = union([head] + late)
    print(f"   Kopf lokal ({time.time()-t0:.1f}s, {_mem()})")

    # Montagelage, Fügeweg (senkrecht von oben auf die Frontplatte) freischneiden
    head = tf_man(head)
    from .mesh import slide_envelope
    from .body import rail_solid
    rails = [to_manifold(rail_solid(s, TOL_DOVETAIL), 0.05, 0.3) for s in (-1, 1)]
    rails = [union([r.translate((-k, 0, 0)) for k in (0, 4, 8, 12)]) for r in rails]   # nach hinten verlängert:
    env = slide_envelope(rails,                                                         # Dach lehnt an der Platte
                         HEAD_Z0 - 5, PLANK_ZT + 2, tol=0.0, dz=0.4)
    back = m3.Manifold.cube([300, 600, 600]).translate([HEAD_BACK_X + TOL_SLIDE - 300, -300, -100])
    bed = m3.Manifold.cube([800, 800, 300]).translate([-200, -400, HEAD_Z0 - 300])
    head = subtract(head, [env, back, bed])
    print(f"   Fügeweg ({time.time()-t0:.1f}s, {_mem()})")
    from .mesh import printable_fill
    keep = union([tf_man(union(cuts + [muzzle_mesh(MUZZLE_TOL)])), env, back])   # Maul selbst immer frei
    head = printable_fill(head, HEAD_Z0, 0.2, keep_out=keep)
    head = subtract(head, [keep])
    from .mesh import printable_carve
    head = printable_carve(head, HEAD_Z0)
    print(f"   Stützfüllung ({time.time()-t0:.1f}s, {_mem()})")
    head = largest_component(head)
    print(f"   Kopf fertig ({time.time()-t0:.1f}s, {_mem()})")

    parts["kopf"] = dict(mesh=head, shape=None, color="braun", up=(0, 0, 1), qty=1, layer_check=True,
                         desc="Kopf mit Fell, wird senkrecht von oben auf die Schwalbenschwänze der Frontplatte geschoben")
    parts["maul"] = dict(mesh=tf_man(muzzle_man), shape=None, color="beige", up=tuple(tf_dir((1, 0, 0))), qty=1,
                         desc="Maul (abnehmbar): Nasenlöcher, Lächeln, Fadenloch, verdeckte Spirale")
    for nm, (h, up) in horns.items():
        parts[nm] = dict(shape=tf_shape(h), color="beige", up=tuple(tf_dir(up)), qty=1,
                         desc="Horn, auf Zapfen gepresst")
    for nm, (e, d) in eyes.items():
        parts[nm] = dict(shape=tf_shape(e), color="schwarz", up=tuple(tf_dir(d)), qty=1,
                         desc="Auge, eingepresst")
    for nm, (e, w, u) in ears.items():
        parts[nm] = dict(mesh=tf_man(e), shape=None, color="braun", up=tuple(tf_dir(w)), qty=1, layer_check=True,
                         insert=tuple(tf_dir(u)), desc="Ohr, flach gedruckt, von außen eingesteckt")
    return parts
