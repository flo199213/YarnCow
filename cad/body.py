"""Körper: Fass aus 5 Ringen (Mitte größer als Enden), dünnes Bodenbrett, flaches Deckbrett,
Front-/Rückplatte, gespreizte Beine mit runder Hüfte und Hufen."""
import math
import numpy as np
import cadquery as cq

from .params import *
from .util import (V, unit, yz_face, extrude_x, superellipse_pts, insert_hole, csk_hole,
                   fuse_all, cut_all, loft_sections, _orient_solid)

UP_X, DN_X, UP_Z, DN_Z = (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)


def _box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _rounded_rect(x0, x1, hw, r0, r1, z0, z1):
    """Grundriss-Rechteck mit Eckradius r0 hinten, r1 vorne, als Prisma z0..z1."""
    def arc(cx, cy, r, a0, a1, n=10):
        return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
                for a in np.linspace(a0, a1, n)]
    pts = (arc(x1 - r1, -hw + r1, r1, -90, 0) + arc(x1 - r1, hw - r1, r1, 0, 90) +
           arc(x0 + r0, hw - r0, r0, 90, 180) + arc(x0 + r0, -hw + r0, r0, 180, 270))
    return cq.Workplane("XY").workplane(offset=z0).polyline(pts).close().extrude(z1 - z0).val()


def _grow(sol, off):
    bb = sol.BoundingBox()
    return _box(bb.xmin - off, bb.xmax + off, bb.ymin - off, bb.ymax + off, bb.zmin - off, bb.zmax + off)


# ------------------------------------------------------------------ Ringe
def ring_flats(xc):
    """Abflachung unten/oben: mind. EMB tief in Boden/Deckbrett, aber >= 2 mm Ringmaterial."""
    xa, xb = xc - RING_W / 2, xc + RING_W / 2
    rin_max = max(r_in(xa), r_in(xb))
    zb = min(BASE_ZT - EMB, ZC - rin_max - 2.0)
    zt = max(PLANK_ZB + EMB, ZC + rin_max + 2.0)
    return zb, zt


def ring_solid(xc, off=0.0, chamfer=True, slot=False):
    """Ring als Kegelstumpf-Band (Fassform), unten/oben abgeflacht für Boden und Deckbrett.
    slot=True: Nutkörper (volle Scheibe, von oben/unten einsetzbar, kein Hinterschnitt)."""
    w = RING_W + 2 * off
    x0, x1 = xc - w / 2, xc + w / 2
    def disk(r0, r1, xa, xb):
        return loft_sections([cq.Wire.makeCircle(r0, V(xa, 0, ZC), V(1, 0, 0)),
                              cq.Wire.makeCircle(r1, V(xb, 0, ZC), V(1, 0, 0))], ruled=True)
    outer = disk(r_out(x0) + off, r_out(x1) + off, x0, x1)
    zb, zt = ring_flats(xc)
    if slot:
        return outer.intersect(_box(x0 - 1, x1 + 1, -100, 100, zb - off, zt + off))
    inner = disk(r_in(x0 - 1) - off, r_in(x1 + 1) - off, x0 - 1, x1 + 1)
    r = outer.cut(inner)
    if chamfer and not off:
        # nur die obere Druckkante fasen (Bettseite: Fase + Kegel wäre > 45°)
        sel = "<X" if ring_up(xc)[0] < 0 else ">X"
        r = cq.Workplane().add(r).faces(sel).edges().chamfer(RING_CH).val()
    r = r.intersect(_box(x0 - 1, x1 + 1, -100, 100, zb - off, zt + off))
    return r.clean()


def ring_up(xc):
    """Druckrichtung: größere Ringseite aufs Bett."""
    return DN_X if xc < XM - 1 else UP_X


# ------------------------------------------------------------------ Platten
def front_plate_outline(off=0.0):
    return yz_face(superellipse_pts(FP_A + off, FP_B + off, FP_N, 0, ZC, 240))


def rear_plate_outline(off=0.0):
    return yz_face(superellipse_pts(r_out(X_REAR - PLATE_T / 2) + off, FP_B + off, 2.6, 0, ZC, 240))


def plate_solid(front, off=0.0):
    """Platte mit Fuß (unten, Einsätze) und Lasche (oben, Schraube ins Deckbrett).
    off > 0: volle Kontur für Nuten in Boden/Deckbrett."""
    x0 = X_FRONT if front else X_REAR - PLATE_T
    xp = x0 + PLATE_T / 2
    face = front_plate_outline(off) if front else rear_plate_outline(off)
    p = extrude_x(face, x0 - off, x0 + PLATE_T + off)
    foot = _box(x0, x0 + PLATE_T, -38, 38, BASE_ZT - EMB, ZC - 40)
    tab = _box(x0, x0 + PLATE_T, -PLATE_TAB_W / 2, PLATE_TAB_W / 2, ZC + 40, PLATE_TAB_Z)
    if off:
        return fuse_all([p, _grow(foot, off), _grow(tab, off)])
    p = fuse_all([p, foot, tab])
    if front:
        p = p.cut(cq.Solid.makeCylinder(R_OPEN, PLATE_T + 2, V(x0 - 1, 0, ZC), V(1, 0, 0)))
    return p.clean()


def rail_solid(s, off=0.0):
    """Konische Schwalbenschwanzschienen auf der Frontplatte (oben schmaler -> verkeilt)."""
    x0 = X_FRONT + PLATE_T
    h = 5.0
    flank = math.tan(math.radians(15))
    segs = []
    for z0, z1, wa, wb in RAIL_SEGS:
        wires = []
        for z, w0 in ((z0, wa), (z1, wb)):
            hw0, hw1 = w0 / 2 + off, w0 / 2 + h * flank + off
            pts = [(x0 - 1.0, -hw0 + flank), (x0 + h + off, -hw1), (x0 + h + off, hw1), (x0 - 1.0, hw0 - flank)]
            wires.append(cq.Wire.makePolygon([V(px, s * RAIL_Y + py, z) for px, py in pts], close=True))
        segs.append(loft_sections(wires, ruled=True))
    return fuse_all(segs)


# ------------------------------------------------------------------ Beine
def leg_axis(lx, ly):
    sx = 1.0 if lx > XM else -1.0
    sy = 1.0 if ly > 0 else -1.0
    d = unit((sx * math.tan(math.radians(LEG_SPLAY_X)), sy * math.tan(math.radians(LEG_SPLAY_Y)), -1.0))
    return np.array([lx, ly, BASE_Z0]), d


def _revolve_axis(prof, top, d):
    """prof: [(r, s)], s = Abstand entlang der Beinachse ab top (nach unten positiv)."""
    w = cq.Wire.makePolygon([V(r, 0, -s) for r, s in prof], close=True)
    sol = cq.Solid.revolve(cq.Face.makeFromWires(w), 360, V(0, 0, 0), V(0, 0, 1))
    return _orient_solid(sol, top, -np.asarray(d))


def _axis_at_z(top, d, z):
    t = (z - top[2]) / d[2]
    return top + d * t


def leg_and_hoof(lx, ly):
    top, d = leg_axis(lx, ly)
    L = BASE_Z0 / -d[2]
    R, RD = LEG_R, LEG_DOME_R
    dome = [(RD * math.sin(a), 4.0 - RD * math.cos(a)) for a in np.linspace(0, math.pi / 2, 12)]
    prof = dome + [(R + 0.8, 12.0), (R, 20.0), (R - 0.6, L * 0.75), (R - 0.8, L + 5), (0, L + 5)]
    leg = _revolve_axis(prof, top, d)
    # Hüfte: innerhalb des Bodens (mit Spiel) wegschneiden, unten Trennebene zum Huf
    leg = leg.cut(_box(X_REAR - PLATE_T - 0.3, X_FRONT + PLATE_T + 0.3, -BASE_HW - 0.3, BASE_HW + 0.3,
                       BASE_Z0, BASE_ZT + 30))
    leg = leg.cut(_box(lx - 60, lx + 60, ly - 60, ly + 60, -10, HOOF_H))
    hoof = _revolve_axis([(0, L - 40), (R + 0.6, L - 40), (R + 0.6, L + 5), (0, L + 5)], top, d)
    hoof = hoof.intersect(_box(lx - 60, lx + 60, ly - 60, ly + 60, 0, HOOF_H))
    c = _axis_at_z(top, d, HOOF_H)
    # Zapfen am Huf (dunkel, unsichtbar), Loch im Bein mit Kegelspitze
    peg = cq.Solid.makeCylinder(8.0, 8.0, V(c[0], c[1], HOOF_H - 0.01))
    peg = cq.Workplane().add(peg).faces(">Z").edges().chamfer(0.8).val()
    hoof = hoof.fuse(peg).clean()
    rh = 8.0 + TOL_PRESS
    leg = leg.cut(cq.Solid.makeCylinder(rh, 8.6, V(c[0], c[1], HOOF_H - 0.5)))
    leg = leg.cut(cq.Solid.makeCone(rh, 0.05, rh, V(c[0], c[1], HOOF_H + 8.09)))
    return leg.clean(), hoof.clean()


def leg_screw_points(lx, ly):
    sx = 1.0 if lx > XM else -1.0
    return [(lx + sx * LEG_SCREW_DX[0], ly), (lx + sx * LEG_SCREW_DX[1], ly)]


# ------------------------------------------------------------------ Köcher im Deckbrett
TOOLS = [(128.0, 9.0), (96.0, 10.5), (64.0, 12.0)]     # (x, Ø) zwischen den Ringen
SCISSOR_X, SCISSOR_L, SCISSOR_W = 32.0, 26.0, 9.0
TUBE_WALL = 1.6


# ------------------------------------------------------------------ Aufbau
def build_body():
    parts = {}

    # ---------------- Boden
    base = _rounded_rect(X_REAR - PLATE_T, X_FRONT + PLATE_T, BASE_HW, 10, 10, BASE_Z0, BASE_ZT)
    base = cq.Workplane().add(base).faces(">Z").edges().chamfer(1.5).val()
    base = cq.Workplane().add(base).faces("<Z").edges().chamfer(0.6).val()
    cuts = [ring_solid(x, TOL_PRESS, slot=True) for x in RING_X]
    cuts += [plate_solid(True, TOL_PRESS), plate_solid(False, TOL_PRESS)]
    for xp in (X_FRONT + PLATE_T / 2, X_REAR - PLATE_T / 2):          # Platten: M3x12 von unten
        for s in (-1, 1):
            cuts.append(csk_hole((xp, s * 28, BASE_Z0), (0, 0, 1), 9.5))
    for lx in LEG_X:                                                  # Beine: 2x M3x16 von innen
        for s in (-1, 1):
            for px, py in leg_screw_points(lx, s * LEG_Y):
                cuts.append(csk_hole((px, py, BASE_ZT), (0, 0, -1), 11.0, recess=BASE_ZT - (BASE_Z0 + 10.0)))
    base = cut_all(base, cuts).clean()
    parts["boden"] = dict(shape=base, color="braun", up=UP_Z, qty=1,
                          desc="Bodenbrett mit Nuten für Ringe und Platten")

    # ---------------- Frontplatte
    fp = fuse_all([plate_solid(True), rail_solid(-1), rail_solid(1)])
    xp = X_FRONT + PLATE_T / 2
    fcuts = [insert_hole((xp, s * 28, BASE_ZT - EMB), (0, 0, 1), INSERT_L_SHORT, tip_up=UP_X) for s in (-1, 1)]
    fcuts.append(csk_hole((X_FRONT + PLATE_T, 0, PLATE_SCREW_Z), (-1, 0, 0), PLATE_T + 1))
    fp = cut_all(fp, fcuts).clean()
    parts["frontplatte"] = dict(shape=fp, color="braun", up=UP_X, qty=1,
                                desc="Frontplatte mit konischer Schwalbenschwanzführung für den Kopf")

    # ---------------- Rückplatte
    rp = plate_solid(False)
    xp = X_REAR - PLATE_T / 2
    rcuts = [insert_hole((xp, s * 28, BASE_ZT - EMB), (0, 0, 1), INSERT_L_SHORT, tip_up=DN_X) for s in (-1, 1)]
    rcuts.append(csk_hole((X_REAR - PLATE_T, 0, PLATE_SCREW_Z), (1, 0, 0), PLATE_T + 1))
    parts["_rueckplatte_cuts"] = rcuts
    parts["rueckplatte"] = dict(shape=rp, color="braun", up=DN_X, qty=1,
                                desc="Rückplatte, Halter für den Schwanz")

    # ---------------- Deckbrett
    plank = _rounded_rect(PLANK_X0, PLANK_X1, PLANK_HW, 24, 4, PLANK_ZB, PLANK_ZT)
    plank = cq.Workplane().add(plank).faces(">Z").edges().chamfer(2.0).val()
    tubes = []
    for x, d in TOOLS:
        tubes.append(cq.Solid.makeCylinder(d / 2 + TUBE_WALL, PLANK_ZB - YARN_TOP + 1, V(x, 0, YARN_TOP)))
    tubes.append(cq.Workplane("XY").workplane(offset=YARN_TOP).center(SCISSOR_X, 0)
                 .slot2D(SCISSOR_L + 2 * TUBE_WALL, SCISSOR_W + 2 * TUBE_WALL, 90)
                 .extrude(PLANK_ZB - YARN_TOP + 1).val())
    plank = fuse_all([plank] + tubes)
    pcuts = [ring_solid(x, TOL_PRESS, slot=True) for x in RING_X]
    pcuts += [plate_solid(True, TOL_PRESS), plate_solid(False, TOL_PRESS)]
    pcuts.append(insert_hole((X_FRONT - TOL_PRESS, 0, PLATE_SCREW_Z), (-1, 0, 0), INSERT_L_SHORT, tip_up=DN_Z))
    pcuts.append(insert_hole((X_REAR + TOL_PRESS, 0, PLATE_SCREW_Z), (1, 0, 0), INSERT_L_STD, tip_up=DN_Z))
    zt, zfloor = PLANK_ZT, YARN_TOP + 2.0
    for x, d in TOOLS:                      # 45°-Kegelboden (Druck kopfüber)
        r = d / 2
        h = r - 0.05
        z0 = zfloor + h
        pcuts.append(cq.Solid.makeCylinder(r, zt - z0 + 1, V(x, 0, z0)))
        pcuts.append(cq.Solid.makeCone(r, 0.05, h, V(x, 0, z0 + 0.01), V(0, 0, -1)))
        pcuts.append(cq.Solid.makeCone(r, r + 1.2, 1.21, V(x, 0, zt - 1.2)))
    h = SCISSOR_W / 2 - 0.1
    z0 = zfloor + h
    pcuts.append(cq.Workplane("XY").workplane(offset=z0).center(SCISSOR_X, 0)
                 .slot2D(SCISSOR_L, SCISSOR_W, 90).extrude(zt - z0 + 1).val())
    pcuts.append(cq.Workplane("XY").workplane(offset=z0 + 0.01).center(SCISSOR_X, 0)
                 .slot2D(SCISSOR_L, SCISSOR_W, 90).workplane(offset=-h)
                 .slot2D(SCISSOR_L - SCISSOR_W + 0.2, 0.2, 90).loft(ruled=True).val())
    pcuts.append(cq.Workplane("XY").workplane(offset=zt - 1.2).center(SCISSOR_X, 0)
                 .slot2D(SCISSOR_L, SCISSOR_W, 90).workplane(offset=1.21)
                 .slot2D(SCISSOR_L + 2.4, SCISSOR_W + 2.4, 90).loft().val())
    plank = cut_all(plank, pcuts).clean()
    parts["deckbrett"] = dict(shape=plank, color="braun", up=DN_Z, qty=1,
                              desc="Deckbrett mit Köchern für Häkelnadeln und Schere")

    # ---------------- Ringe
    for i, x in enumerate(RING_X):
        parts[f"ring_{i+1}"] = dict(shape=ring_solid(x), color="braun", up=ring_up(x), qty=1,
                                    desc=f"Ring {i+1} (Fassform, flach gedruckt)")

    # ---------------- Beine + Hufe
    k = 0
    for lx in LEG_X:
        for s in (-1, 1):
            k += 1
            leg, hoof = leg_and_hoof(lx, s * LEG_Y)
            lc = [insert_hole((px, py, BASE_Z0), (0, 0, -1), INSERT_L_STD)
                  for px, py in leg_screw_points(lx, s * LEG_Y)]
            # Hüftkuppe reicht seitlich am Boden hoch: Ringe und Platten freistellen
            lc += [ring_solid(x, TOL_SLIDE, slot=True) for x in RING_X if abs(x - lx) < 30]
            lc += [plate_solid(lx > XM, TOL_SLIDE)]
            leg = cut_all(leg, lc).clean()
            parts[f"bein_{k}"] = dict(shape=leg, color="braun", up=UP_Z, qty=1, desc="Bein (gespreizt) mit Hüfte")
            parts[f"huf_{k}"] = dict(shape=hoof, color="schwarz", up=UP_Z, qty=1, desc="Huf mit Zapfen (eingepresst)")
    return parts
