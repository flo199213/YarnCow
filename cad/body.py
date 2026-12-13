"""Körper: Boden, Deckbrett, Rippen, Front-/Rückplatte, Beine, Hufe."""
import math
import numpy as np
import cadquery as cq

from .params import *
from .util import (V, yz_face, extrude_x, extrude_z, arc_pts, superellipse_pts, circle_yz,
                   insert_hole, csk_hole, cyl, fuse_all, cut_all, xy_face)

UP_X, UP_Z, DN_Z = (1, 0, 0), (0, 0, 1), (0, 0, -1)


# ------------------------------------------------------------------ Profile (YZ)
def _circle_hit(y0, z0, dy, dz, r, cz=ZC):
    """Schnitt des Strahls (y0,z0)+t(dy,dz) mit Kreis um (0,cz), kleinstes t>0."""
    a = dy * dy + dz * dz
    b = 2 * (y0 * dy + (z0 - cz) * dz)
    c = y0 * y0 + (z0 - cz) ** 2 - r * r
    t = (-b - math.sqrt(b * b - 4 * a * c)) / (2 * a)
    if t < 0:
        t = (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a)
    return y0 + t * dy, z0 + t * dz


def base_profile(off=0.0):
    hw, z0, zs = BASE_HW + off, BASE_Z0 - off, BASE_ZS + off
    r = R_C - off
    py, pz = _circle_hit(hw, zs, -1, 1, r)
    a0 = math.degrees(math.atan2(pz - ZC, py))           # rechts, z.B. -42°
    a1 = 180 - a0
    arc = arc_pts(0, ZC, r, a0, -90, 30)[:-1] + arc_pts(0, ZC, r, -90, -180 - a0, 30)
    pts = [(-hw, z0), (hw, z0), (hw, zs)] + arc + [(-hw, zs)]
    return yz_face(pts)


def plank_profile(off=0.0):
    hw, zt, zs = PLANK_HW + off, PLANK_ZT + off, PLANK_ZS - off
    r = R_C - off
    py, pz = _circle_hit(hw, zs, -1, -1, r)
    a0 = math.degrees(math.atan2(pz - ZC, py))           # ~ 65°
    fr = 2.5
    top = [(-hw, zt - fr), (-hw + fr, zt), (hw - fr, zt), (hw, zt - fr)]
    arc = arc_pts(0, ZC, r, a0, 180 - a0, 40)
    pts = top + [(hw, zs)] + arc + [(-hw, zs)]
    # Reihenfolge: oben links -> oben rechts -> rechts unten -> Bogen (rechts->links) -> links unten
    return yz_face(pts)


def front_plate_profile(off=0.0):
    pts = superellipse_pts(FP_A + off, FP_B + off, FP_N, 0, ZC)
    return yz_face(pts)


# ------------------------------------------------------------------ Einzelteile
def ring_solid(xc, off=0.0, with_key=True):
    w = RING_W + 2 * off
    outer = cq.Solid.makeCylinder(R_O + off, w, V(xc - w / 2, 0, ZC), V(1, 0, 0))
    inner = cq.Solid.makeCylinder(R_I - off, w + 2, V(xc - w / 2 - 1, 0, ZC), V(1, 0, 0))
    r = outer.cut(inner)
    if not off:
        r = cq.Workplane().add(r).edges("%CIRCLE").chamfer(RING_CH).val()
    if with_key:
        for s in (-1, 1):
            zk0 = ZC + s * (R_O - 1.0)
            zk1 = ZC + s * (R_O + 2.5 + off)
            k = cq.Solid.makeBox(w, 8 + 2 * off, abs(zk1 - zk0),
                                 V(xc - w / 2, -4 - off, min(zk0, zk1)))
            r = r.fuse(k)
    return r.clean()


def front_plate_raw():
    face = front_plate_profile()
    face = face.cut(circle_yz(R_C, 0, ZC)).cut(base_profile(TOL_PRESS))
    return extrude_x(face, X_FRONT, X_FRONT + PLATE_T)


def rear_plate_raw():
    face = circle_yz(REAR_R, 0, ZC).cut(base_profile(TOL_PRESS))
    return extrude_x(face, X_REAR - PLATE_T, X_REAR)


def plate_tabs(x0):
    tabs = []
    hole = cq.Solid.makeCylinder(R_C, PLATE_T + 2, V(x0 - 1, 0, ZC), V(1, 0, 0))
    for s in (-1, 1):
        tabs.append(cq.Solid.makeBox(PLATE_T, 8, 20, V(x0, s * 39 - 4, 52)).cut(hole))
    return tabs


def rail_solid(s, off=0.0, extend_down=0.0):
    """Konische Schwalbenschwanzschiene auf der Frontplatte. s = ±1 (Seite)."""
    x0 = X_FRONT + PLATE_T
    h = 5.0
    flank = math.tan(math.radians(15))
    wires = []
    for z, w0 in ((RAIL_Z0 - extend_down, 9.0), (RAIL_Z0, 9.0), (RAIL_Z1, 7.6)):
        hw0, hw1 = w0 / 2 + off, w0 / 2 + h * flank + off
        pts = [(x0 - 1.0, -hw0 - flank), (x0 + h + off, -hw1), (x0 + h + off, hw1), (x0 - 1.0, hw0 + flank)]
        wires.append(cq.Wire.makePolygon([V(px, s * RAIL_Y + py, z) for px, py in pts], close=True))
    if extend_down <= 0:
        wires = wires[1:]
    from .util import loft_sections
    sol = loft_sections(wires, ruled=True)
    return sol


def build_body():
    parts = {}
    # ---------------- Boden
    base = extrude_x(base_profile(), X_REAR - PLATE_T, X_FRONT + PLATE_T)
    cuts = [ring_solid(x, TOL_PRESS) for x in RING_X]
    fp_tabs = plate_tabs(X_FRONT)
    rp_tabs = plate_tabs(X_REAR - PLATE_T)
    for t in fp_tabs + rp_tabs:
        bb = t.BoundingBox()
        cuts.append(cq.Solid.makeBox(bb.xlen + 2 * TOL_PRESS, bb.ylen + 2 * TOL_PRESS, 60,
                                     V(bb.xmin - TOL_PRESS, bb.ymin - TOL_PRESS, bb.zmin - TOL_PRESS)))
    # Schrauben Platten (von unten, M3x12 Senkkopf)
    for xs in (X_FRONT + PLATE_T / 2, X_REAR - PLATE_T / 2):
        for s in (-1, 1):
            cuts.append(csk_hole((xs, s * 39, BASE_Z0), (0, 0, 1), 9))
    # Beine (von innen aus der Wiege, M3x16 Senkkopf)
    for lx in LEG_X:
        for s in (-1, 1):
            cuts.append(csk_hole((lx, s * LEG_Y, ZC - 40), (0, 0, -1), 15, recess=(ZC - 40) - 56.0))
    base = cut_all(base, cuts).clean()
    parts["boden"] = dict(shape=base, color="holz", up=UP_Z, qty=1,
                          desc="Boden mit Wiege, Nuten für Rippen und Platten")

    # ---------------- Frontplatte
    fp = fuse_all([front_plate_raw()] + fp_tabs + [rail_solid(-1), rail_solid(1)])
    fcuts = []
    for s in (-1, 1):
        fcuts.append(insert_hole((X_FRONT + PLATE_T / 2, s * 39, 52), (0, 0, 1), INSERT_L_SHORT, tip_up=UP_X))
    fcuts.append(csk_hole((X_FRONT + PLATE_T, 0, ZC + 62.5), (-1, 0, 0), PLATE_T + 1))
    fp = cut_all(fp, fcuts).clean()
    parts["frontplatte"] = dict(shape=fp, color="holz", up=UP_X, qty=1,
                                desc="Frontplatte mit konischer Schwalbenschwanzführung für den Kopf")

    # ---------------- Rückplatte
    rp = fuse_all([rear_plate_raw()] + rp_tabs)
    rcuts = []
    for s in (-1, 1):
        rcuts.append(insert_hole((X_REAR - PLATE_T / 2, s * 39, 52), (0, 0, 1), INSERT_L_SHORT, tip_up=UP_X))
    rcuts.append(csk_hole((X_REAR - PLATE_T, 0, ZC + 61.5), (1, 0, 0), PLATE_T + 1))
    parts["_rueckplatte_cuts"] = rcuts
    parts["rueckplatte"] = dict(shape=rp, color="holz", up=UP_X, qty=1,
                                desc="Rückplatte, Halter für den Schwanz")

    # ---------------- Deckbrett
    plank = extrude_x(plank_profile(), X_REAR - PLATE_T, X_FRONT + PLATE_T)
    pcuts = [ring_solid(x, TOL_PRESS) for x in RING_X]
    fpo = extrude_x(front_plate_profile(TOL_PRESS), X_FRONT - TOL_PRESS, X_FRONT + PLATE_T + 1)
    rpo = extrude_x(circle_yz(REAR_R + TOL_PRESS, 0, ZC), X_REAR - PLATE_T - 1, X_REAR + TOL_PRESS)
    pcuts += [fpo, rpo]
    pcuts.append(insert_hole((X_FRONT - TOL_PRESS, 0, ZC + 62.5), (-1, 0, 0), INSERT_L_SHORT, tip_up=DN_Z))
    pcuts.append(insert_hole((X_REAR + TOL_PRESS, 0, ZC + 61.5), (1, 0, 0), INSERT_L_STD, tip_up=DN_Z))
    # Werkzeugköcher
    zt = PLANK_ZT
    depth = 10.0    # zylindrischer Teil; darunter 45°-Kegel (Druck kopfüber -> keine flache Decke)
    for x, d in ((147.0, 9.0), (115.2, 11.0), (80.0, 13.0)):
        r = d / 2
        h = min(r - 0.05, 5.0)
        pcuts.append(cq.Solid.makeCylinder(r, depth + 1, V(x, 0, zt - depth)))
        pcuts.append(cq.Solid.makeCone(r, r - h, h, V(x, 0, zt - depth + 0.01), V(0, 0, -1)))
        pcuts.append(cq.Solid.makeCone(r, r + 1.0, 1.01, V(x, 0, zt - 1.0)))        # Fase oben
    slot = cq.Workplane("XY").workplane(offset=zt - depth).center(44.8, 0).slot2D(24, 10, 90).extrude(depth + 1).val()
    pcuts.append(slot)
    roof = (cq.Workplane("XY").workplane(offset=zt - depth + 0.01).center(44.8, 0).slot2D(24, 10, 90)
            .workplane(offset=-4.9).slot2D(14.2, 0.2, 90).loft(ruled=True).val())
    pcuts.append(roof)
    slot_ch = (cq.Workplane("XY").workplane(offset=zt - 1.0).center(44.8, 0).slot2D(24, 10, 90)
               .workplane(offset=1.01).slot2D(26, 12, 90).loft().val())
    pcuts.append(slot_ch)
    plank = cut_all(plank, pcuts).clean()
    parts["deckbrett"] = dict(shape=plank, color="holz", up=DN_Z, qty=1,
                              desc="Deckbrett mit Köchern für Häkelnadeln und Schere")

    # ---------------- Rippen
    for i, x in enumerate(RING_X):
        parts[f"rippe_{i+1}"] = dict(shape=ring_solid(x), color="holz", up=UP_X, qty=1,
                                     desc="Rippe (flach gedruckt)")

    # ---------------- Beine + Hufe
    leg_prof = [(0, BASE_Z0), (LEG_TOP_D / 2 - 2.0, BASE_Z0), (LEG_TOP_D / 2, BASE_Z0 - 2.0)]
    # sanfte Taille
    for z, r in ((38, 17.6), (32, 16.6), (26, 15.9), (20, 15.4), (HOOF_H + 0.6, 15.0)):
        leg_prof.append((r, z))
    leg_prof += [(14.4, HOOF_H), (6.0 - 0.0, HOOF_H), (6.0, HOOF_H - 7.0), (0, HOOF_H - 7.0)]
    hoof_prof = [(0, 0), (16.2, 0), (16.6, 0.4), (16.6, 1.0), (15.4, HOOF_H - 0.8), (14.6, HOOF_H), (0, HOOF_H)]
    def revolve(prof):
        w = cq.Wire.makePolygon([V(r, 0, z) for r, z in prof], close=True)
        f = cq.Face.makeFromWires(w)
        return cq.Solid.revolve(f, 360, V(0, 0, 0), V(0, 0, 1))
    leg0 = revolve(leg_prof)
    leg0 = leg0.cut(insert_hole((0, 0, BASE_Z0), (0, 0, -1), INSERT_L_STD))
    hoof0 = revolve(hoof_prof)
    hoof0 = hoof0.cut(cq.Solid.makeCylinder(6.0 + TOL_PRESS, 7.5, V(0, 0, HOOF_H - 7.5)))
    k = 0
    for lx in LEG_X:
        for s in (-1, 1):
            k += 1
            parts[f"bein_{k}"] = dict(shape=leg0.translate(V(lx, s * LEG_Y, 0)), color="holz", up=DN_Z, qty=1,
                                      desc="Bein")
            parts[f"huf_{k}"] = dict(shape=hoof0.translate(V(lx, s * LEG_Y, 0)), color="dunkel", up=UP_Z, qty=1,
                                     desc="Huf (eingepresst)")
    return parts


def head_envelope(tol=TOL_SLIDE):
    """Bereich, den der Kopf beim senkrechten Aufschieben nicht berühren darf
    (Körperteile nach unten 'verlängert'). Gilt für x < HEAD_BACK_X."""
    from .util import loft_sections
    pts = superellipse_pts(FP_A + tol, FP_B + tol, FP_N, 0, ZC, 400)
    upper = [p for p in pts if p[1] >= ZC]
    upper.sort(key=lambda p: -p[0])
    ph = PLANK_HW + tol
    zt = PLANK_ZT + tol
    right = [p for p in upper if p[0] > ph]
    left = [p for p in upper if p[0] < -ph]
    poly = [(FP_A + tol, -50)] + right + [(ph, zt), (-ph, zt)] + left + [(-(FP_A + tol), -50)]
    f = yz_face(poly)
    env = extrude_x(f, X_FRONT - 20, HEAD_BACK_X + tol)
    # 45°-Dach hinter der Kopfrückseite: Kapuze druckbar ohne Stützen
    outer = f.outerWire()
    w0 = outer.translate(V(HEAD_BACK_X + tol, 0, 0))
    w1 = outer.translate(V(HEAD_BACK_X + tol - 14, 0, 14))
    roof = loft_sections([w0, w1], ruled=True)
    rails = [rail_solid(s, TOL_DOVETAIL, extend_down=200) for s in (-1, 1)]
    # Spitzdach über den Nuten (statt waagrechter Decke)
    gables = []
    for s in (-1, 1):
        hw = 9.0 / 2 * (7.6 / 9.0) + 5 * math.tan(math.radians(15)) + TOL_DOVETAIL + 0.6
        tri = [(s * RAIL_Y - hw, RAIL_Z1 - 0.01), (s * RAIL_Y + hw, RAIL_Z1 - 0.01), (s * RAIL_Y, RAIL_Z1 + hw)]
        gables.append(extrude_x(yz_face(tri), HEAD_BACK_X - 1, HEAD_BACK_X + 5 + TOL_DOVETAIL + 0.5))
    return fuse_all([env, roof] + rails + gables)
