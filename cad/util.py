"""Hilfsfunktionen: Profile, Bohrungen, Strähnen (Lofts), Transformationen."""
import math
import numpy as np
import cadquery as cq
from OCP.gp import gp_Pnt, gp_Dir, gp_Ax2, gp_Elips, gp_Vec, gp_Trsf, gp_Ax1
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire,
                                BRepBuilderAPI_MakePolygon)
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections

from .params import INSERT_D, SCREW_CLEAR_D, CSK_HEAD_D


V = cq.Vector


def vec(*a):
    return np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


# ---------------------------------------------------------------- Profile
def yz_face(pts):
    """Geschlossenes Polygon in der YZ-Ebene (x=0) -> Face. pts: [(y,z),...]"""
    w = cq.Wire.makePolygon([V(0, y, z) for y, z in pts], close=True)
    return cq.Face.makeFromWires(w)


def xy_face(pts, z=0.0):
    w = cq.Wire.makePolygon([V(x, y, z) for x, y in pts], close=True)
    return cq.Face.makeFromWires(w)


def _extrude(face, offset, vec):
    faces = face.Faces() if not isinstance(face, cq.Face) else [face]
    sols = [cq.Solid.extrudeLinear(f.translate(offset), vec) for f in faces]
    if len(sols) == 1:
        return sols[0]
    return sols[0].fuse(*sols[1:]).clean()


def extrude_x(face, x0, x1):
    return _extrude(face, V(x0, 0, 0), V(x1 - x0, 0, 0))


def extrude_z(face, z0, z1):
    return _extrude(face, V(0, 0, z0), V(0, 0, z1 - z0))


def arc_pts(cy, cz, r, a0, a1, n=48):
    """Punkte auf Kreisbogen (Winkel in Grad, 0 = +Y, 90 = +Z)."""
    return [(cy + r * math.cos(math.radians(a)), cz + r * math.sin(math.radians(a)))
            for a in np.linspace(a0, a1, n)]


def superellipse_pts(a, b, n, cy=0.0, cz=0.0, num=160):
    pts = []
    for t in np.linspace(0, 2 * math.pi, num, endpoint=False):
        c, s = math.cos(t), math.sin(t)
        y = a * math.copysign(abs(c) ** (2 / n), c)
        z = b * math.copysign(abs(s) ** (2 / n), s)
        pts.append((cy + y, cz + z))
    return pts


def spline_face_yz(pts):
    """Glatte geschlossene Kontur (Spline) in YZ."""
    w = cq.Wire.assembleEdges([cq.Edge.makeSpline([V(0, y, z) for y, z in pts], periodic=True)])
    return cq.Face.makeFromWires(w)


def spline_face_xy(pts, z=0.0):
    w = cq.Wire.assembleEdges([cq.Edge.makeSpline([V(x, y, z) for x, y in pts], periodic=True)])
    return cq.Face.makeFromWires(w)


def circle_yz(r, cy=0.0, cz=0.0):
    return cq.Face.makeFromWires(cq.Wire.makeCircle(r, V(0, cy, cz), V(1, 0, 0)))


# ---------------------------------------------------------------- Bohrungen
def _orient_solid(sol, origin, direction, ref_up=None):
    """Bringt einen entlang +Z (lokal) gebauten Körper auf origin/direction.
    ref_up: Richtung, auf die die lokale +Y-Achse zeigen soll (für Tropfenform)."""
    d = unit(direction)
    if ref_up is None:
        ref_up = (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)
    u = np.asarray(ref_up, float)
    u = unit(u - d * np.dot(u, d))
    x = np.cross(u, d)
    loc = cq.Location(cq.Plane(origin=tuple(origin), xDir=tuple(x), normal=tuple(d)))
    return sol.moved(loc)


def cyl(origin, direction, d, length):
    s = cq.Solid.makeCylinder(d / 2, length)
    return _orient_solid(s, origin, direction)


def teardrop(origin, direction, d, length, tip_up):
    """Waagrechte Bohrung im Druck: Kreis + 45°-Spitze in Richtung tip_up (Druck-oben)."""
    r = d / 2
    pts = []
    for a in np.linspace(135, 405, 40):
        pts.append((r * math.cos(math.radians(a)), r * math.sin(math.radians(a))))
    pts.append((0, r * math.sqrt(2)))
    # lokal: x quer, y = Spitze
    w = cq.Wire.makePolygon([V(px, py, 0) for px, py in pts], close=True)
    sol = cq.Solid.extrudeLinear(cq.Face.makeFromWires(w), V(0, 0, length))
    return _orient_solid(sol, origin, direction, ref_up=tip_up)


def insert_hole(origin, direction, length, tip_up=None):
    """Bohrung für Ruthex M3 (Ø4), origin = Oberfläche, direction = in das Material."""
    L = length + 1.0
    if tip_up is None:
        return cyl(origin, direction, INSERT_D, L)
    return teardrop(origin, direction, INSERT_D, L, tip_up)


def csk_hole(origin, direction, length, tip_up=None, recess=0.0):
    """Senkkopfbohrung: origin = Oberfläche (Kopfseite), direction = Schraubrichtung."""
    d = unit(direction)
    o = np.asarray(origin, float)
    parts = []
    if recess > 0:
        parts.append(cyl(o - d * 0.01, d, CSK_HEAD_D + 0.4, recess + 0.01))
    o2 = o + d * recess
    cone = cq.Solid.makeCone(CSK_HEAD_D / 2 + 0.01, SCREW_CLEAR_D / 2, (CSK_HEAD_D - SCREW_CLEAR_D) / 2)
    parts.append(_orient_solid(cone, o2 - d * 0.01, d))
    parts.append(cyl(o2, d, SCREW_CLEAR_D, length) if tip_up is None
                 else teardrop(o2, d, SCREW_CLEAR_D, length, tip_up))
    res = parts[0]
    for p in parts[1:]:
        res = res.fuse(p)
    return res


# ---------------------------------------------------------------- Strähnen
def _ell_wire(c, n, xdir, a, b):
    if a < b:
        a, b = b, a
        xdir = np.cross(n, xdir)
    ax = gp_Ax2(gp_Pnt(*map(float, c)), gp_Dir(*map(float, n)), gp_Dir(*map(float, xdir)))
    e = gp_Elips(ax, float(a), float(b))
    return BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(e).Edge()).Wire()


def strand(pts, widths, thicks, side, ruled=False):
    """Lofted Strähne entlang pts. widths: Breite in Richtung 'side', thicks: Dicke quer dazu.
    side: Vektor oder Liste von Vektoren (Breitenrichtung je Punkt)."""
    pts = np.array(pts, float)
    n = len(pts)
    sides = np.array(side, float)
    if sides.ndim == 1:
        sides = np.tile(sides, (n, 1))
    th = BRepOffsetAPI_ThruSections(True, ruled, 1e-5)
    for i, p in enumerate(pts):
        t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        t = unit(t)
        s = sides[i] - t * np.dot(sides[i], t)
        s = unit(s)
        th.AddWire(_ell_wire(p, t, s, max(widths[i] / 2, 0.05), max(thicks[i] / 2, 0.05)))
    th.CheckCompatibility(False)
    th.Build()
    return _oriented(th.Shape())


def _oriented(shp):
    from OCP.BRepLib import BRepLib
    from OCP.TopoDS import TopoDS
    from OCP.TopAbs import TopAbs_SOLID
    if shp.ShapeType() == TopAbs_SOLID:
        sol = TopoDS.Solid_s(shp)
        BRepLib.OrientClosedSolid_s(sol)
        return cq.Solid(sol)
    return cq.Solid(shp)


def loft_sections(wires, ruled=False):
    th = BRepOffsetAPI_ThruSections(True, ruled, 1e-5)
    for w in wires:
        th.AddWire(w.wrapped if hasattr(w, "wrapped") else w)
    th.CheckCompatibility(False)
    th.Build()
    return _oriented(th.Shape())


def spline_wire3(pts):
    return cq.Wire.assembleEdges([cq.Edge.makeSpline([V(*p) for p in pts], periodic=True)])


# ---------------------------------------------------------------- Bool
def fuse_all(shapes):
    shapes = [s for s in shapes if s is not None]
    if len(shapes) == 1:
        return shapes[0]
    return shapes[0].fuse(*shapes[1:]).clean()


def cut_all(base, tools):
    tools = [t for t in tools if t is not None]
    if not tools:
        return base
    res = base
    for t in tools:
        res = res.cut(t)
    return res


# ---------------------------------------------------------------- Transformation
def rot(shape, axis_pt, axis_dir, deg):
    return shape.rotate(V(*axis_pt), V(*(np.asarray(axis_pt) + np.asarray(axis_dir))), deg)


def to_bed(shape):
    """Verschiebt so, dass min z = 0 und XY-Mitte im Ursprung."""
    bb = shape.BoundingBox()
    return shape.translate(V(-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))
