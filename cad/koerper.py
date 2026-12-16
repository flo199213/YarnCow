"""Schritt 2: Körper an den fertigen Kopf (cad/kopf_import.py) anbauen.

Koordinaten wie beim Kopf: x nach vorn, y nach links, z nach oben; Kopfrückseite x = 0.
Aufbau (von vorn nach hinten):
  - Kopf (fest): Deck- und Bodenplatte sind vorn mit je einer Lasche an seine Rückseite
    geschraubt (M3-Senkkopf von innen, Ruthex im Kopf).
  - 5 Ringe (Fassform, Mitte größer), oben/unten eingekerbt für die Platten, von oben bzw. unten
    mit den Platten verschraubt (M3-Senkkopf, Ruthex kurz im Ring).
  - Bodenplatte mit vier Hüften zwischen den Ringen; dort sitzen die Beine (Schraube von innen).
  - Hinterteil: wird auf die gefasten Schwalbenschwänze am Ende von Deck- und Bodenplatte gesteckt.
    Eine Tasche unter dem oberen Schlitz erlaubt: etwas höher ansetzen, waagrecht heranschieben,
    nach unten drücken.
  - Beine zweiteilig (Bein + Huf, Pressfit), leicht gespreizt, nach unten dicker.
"""
import math
import numpy as np
import cadquery as cq

from .params import TOL_PRESS, TOL_SLIDE, INSERT_D, INSERT_L_SHORT, INSERT_L_STD, SCREW_CLEAR_D, CSK_HEAD_D
from .util import V, unit, teardrop, csk_hole, cyl, _orient_solid, fuse_all, cut_all

# ------------------------------------------------------------------ Maße
ZC = 82.0                                   # Fassachse (Höhe im Kopf-Koordinatensystem)
RING_R = [67.0, 71.0, 73.0, 71.0, 67.0]     # Außenradius je Ring (Mitte größer)
RING_T = 8.0                                # radiale Stärke
RING_W = 18.0                               # Breite (x), > Stärke
RING_PITCH = 37.5
RING_C = [-14.5 - RING_PITCH * i for i in range(5)]
RING_CH = 1.0

PLATE_HW = 32.0                             # halbe Plattenbreite
PLATE_T = 8.0
TOP_Z0, TOP_Z1 = 146.0, 154.0               # Deckplatte
BOT_Z0, BOT_Z1 = 10.0, 18.0                 # Bodenplatte
CHORD_T, CHORD_B = 139.0, 25.0              # innen oben/unten abgeflacht (Material für die Einsätze)
NOTCH_TOL = 0.25                            # Spiel Kerbe/Platte seitlich
RING_SCREW_Y = 12.0

FLANGE_T = 5.0                              # Laschen an der Kopfrückseite (x = -5 .. 0)
TOP_FLANGE = dict(hw=32.0, z0=126.0, z1=TOP_Z0, sz=136.0, sy=16.0)
BOT_FLANGE = dict(hw=24.0, z0=BOT_Z1, z1=38.0, sz=28.0, sy=12.0)

# Hinterteil + Schwalbenschwanz
X_PLATE_END = -173.75                       # Plattenende = Ansatz der Zunge
X_REAR_F, X_REAR_B = -174.0, -186.0         # Hinterteil Vorder-/Rückseite
DT_NECK, DT_HEAD, DT_LEN = 9.0, 13.0, 7.0   # halbe Breiten am Hals / am Ende, Zungenlänge
DT_TOL = TOL_SLIDE                          # Spiel pro Seite
DT_CH = 1.0                                 # Fasen an der Zunge
LIFT = PLATE_T + 1.5                        # so viel höher ansetzen (Bodenzunge frei)
REAR_TOP = TOP_Z1 + 4.0                     # Decke über dem oberen Schlitz
REAR_R = 67.0

# Beine
GROUND = -26.0
LEG_X = [-33.25, -145.75]                   # zwischen Ring 1/2 und Ring 4/5
LEG_Y = 40.0
LEG_SPLAY_Y, LEG_SPLAY_X = 6.0, 3.0         # Grad nach außen / nach vorn bzw. hinten
LEG_R_TOP, LEG_R_JOINT, LEG_R_SOLE = 17.0, 18.6, 19.6
JOINT_Z = GROUND + 12.0                     # Trennung Bein / Huf (Huf ≈ 1/3 der Beinhöhe)
PEG_R, PEG_L = 6.0, 6.0                     # Pressfit-Zapfen am Bein
LEG_SCREW_DY = 6.0                          # zwei Schrauben je Bein (±y um die Beinmitte)
SEAT_Z = 22.0                               # Sitz des Senkkopfs in der Hüfte
HIP_Y0, HIP_Y1, HIP_Z1, HIP_HX = 20.0, 57.0, 24.0, 18.0
BOSS_ZTOP = 55.0
R_INNER_CLEAR = 59.5                        # Hüften bleiben außerhalb des Wollraums

UP_X, DN_X, UP_Z, DN_Z = (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)


def _box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _prism_xy(pts, z0, z1):
    w = cq.Wire.makePolygon([V(x, y, z0) for x, y in pts], close=True)
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(w), V(0, 0, z1 - z0))


def _prism_yz(pts, x0, x1):
    w = cq.Wire.makePolygon([V(x0, y, z) for y, z in pts], close=True)
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(w), V(x1 - x0, 0, 0))


def _xcyl(r, x0, x1, cy=0.0, cz=ZC):
    return cq.Solid.makeCylinder(r, x1 - x0, V(x0, cy, cz), V(1, 0, 0))


def _blind_hole(origin, direction, d, depth):
    """Senkrechte Sackbohrung, deren Ende im Druck eine Decke ist: 45°-Kegelspitze."""
    o = np.asarray(origin, float); dd = unit(direction)
    h = cq.Solid.makeCylinder(d / 2, depth + 0.01)
    tip = cq.Solid.makeCone(d / 2, 0.05, d / 2 - 0.05, V(0, 0, depth))
    return _orient_solid(h.fuse(tip), o - dd * 0.01, dd)


def _chamfer_faces(sol, sel, d):
    try:
        return cq.Workplane().add(sol).faces(sel).edges().chamfer(d).val()
    except Exception:
        return sol


# ------------------------------------------------------------------ Ringe
def ring_envelope(i, off=0.0):
    c, R = RING_C[i], RING_R[i]
    return _xcyl(R + off, c - RING_W / 2 - off, c + RING_W / 2 + off)


def ring(i):
    c, R = RING_C[i], RING_R[i]
    x0, x1 = c - RING_W / 2, c + RING_W / 2
    r = _xcyl(R, x0, x1)
    inner = _xcyl(R - RING_T, x0 - 1, x1 + 1).intersect(_box(x0 - 1, x1 + 1, -100, 100, CHORD_B, CHORD_T))
    r = r.cut(inner)
    r = cq.Workplane().add(r).faces("<X or >X").edges().chamfer(RING_CH).val()
    hw = PLATE_HW + NOTCH_TOL
    r = r.cut(_box(x0 - 1, x1 + 1, -hw, hw, TOP_Z0, 300))
    r = r.cut(_box(x0 - 1, x1 + 1, -hw, hw, -300, BOT_Z1))
    holes = []
    for s in (-1, 1):
        holes.append(teardrop((c, s * RING_SCREW_Y, TOP_Z0 + 0.01), DN_Z, INSERT_D, INSERT_L_SHORT + 1.0, UP_X))
        holes.append(teardrop((c, s * RING_SCREW_Y, BOT_Z1 - 0.01), UP_Z, INSERT_D, INSERT_L_SHORT + 1.0, UP_X))
    return cut_all(r, holes).clean()


# ------------------------------------------------------------------ Platten
def _dt_half(x, off=0.0):
    """halbe Breite der Schwalbenschwanz-Zunge an der Stelle x (wird nach hinten breiter)."""
    return DT_NECK + (X_PLATE_END - x) * (DT_HEAD - DT_NECK) / DT_LEN + off


def tongue(z0, z1):
    xe = X_PLATE_END - DT_LEN
    xs = X_PLATE_END + 1.5
    pts = [(xs, -_dt_half(xs)), (xe, -_dt_half(xe)), (xe, _dt_half(xe)), (xs, _dt_half(xs))]
    t = _prism_xy(pts, z0, z1)
    # Fasen an Ober-/Unterkante und hinten (Einführhilfe); vorn steckt die Zunge 1,5 mm in der Platte
    t = cq.Workplane().add(t).edges("not(|Z)").chamfer(DT_CH).val()
    return cq.Workplane().add(t).edges("|Z and <X").chamfer(DT_CH).val()


def _plate(z0, z1, flange, ch_sel, ch):
    p = _box(X_PLATE_END, 0.0, -PLATE_HW, PLATE_HW, z0, z1)
    p = cq.Workplane().add(p).edges("|Z and <X").fillet(5.0).val()
    p = cq.Workplane().add(p).faces(ch_sel).edges().chamfer(ch).val()
    f = _box(-FLANGE_T, 0.0, -flange["hw"], flange["hw"], flange["z0"], flange["z1"])
    p = fuse_all([p, f, tongue(z0, z1)])
    return p


def deckplatte():
    p = _plate(TOP_Z0, TOP_Z1, TOP_FLANGE, ">Z", 1.2)
    holes = []
    for c in RING_C:
        for s in (-1, 1):
            holes.append(csk_hole((c, s * RING_SCREW_Y, TOP_Z1), DN_Z, PLATE_T + 1.0))
    for s in (-1, 1):
        holes.append(csk_hole((-FLANGE_T, s * TOP_FLANGE["sy"], TOP_FLANGE["sz"]), UP_X, FLANGE_T + 1.0, tip_up=DN_Z))
    return cut_all(p, holes).clean()


def _hip(xl, s):
    """Hüfte (Erhöhung der Bodenplatte zwischen zwei Ringen) für ein Bein."""
    # runder Sockel: setzt das Bein nach oben fort, oben als Kuppel (Schulter, läuft unter die Ringe)
    yc = s * LEG_Y
    sock = cq.Solid.makeCylinder(LEG_R_TOP, HIP_Z1 - BOT_Z0, V(xl, yc, BOT_Z0))
    dome = cq.Solid.makeSphere(LEG_R_TOP, V(xl, yc, HIP_Z1)).intersect(
        _box(xl - 30, xl + 30, yc - 30, yc + 30, HIP_Z1 - 0.01, HIP_Z1 + 30))
    sock = sock.fuse(dome)
    sock = sock.fuse(_box(xl - HIP_HX, xl + HIP_HX, min(s * HIP_Y0, yc), max(s * HIP_Y0, yc), BOT_Z0, BOT_Z1))
    # Bogen zwischen den Ringen (folgt der Fassform), nur in der Lücke
    gap = [(RING_C[i] - RING_W / 2, RING_C[i + 1] + RING_W / 2) for i in range(4)]
    g0, g1 = [g for g in gap if g[1] < xl < g[0]][0]
    rmin = min(RING_R[i] for i in range(5) if abs(RING_C[i] - xl) < RING_PITCH)
    # Querschnitt: Fassbogen (Radius des kleineren Nachbarrings) bis zur 45°-Stelle, darunter 45°-Fase
    a45 = math.radians(45)
    y45, z45 = rmin * math.cos(a45), ZC - rmin * math.sin(a45)
    pts = [(HIP_Y0, BOT_Z1 - 1.0), (y45 - (z45 - BOT_Z1 + 1.0), BOT_Z1 - 1.0), (y45, z45)]
    for a in np.linspace(45, math.degrees(math.asin((ZC - BOSS_ZTOP) / rmin)), 12)[1:]:
        pts.append((rmin * math.cos(math.radians(a)), ZC - rmin * math.sin(math.radians(a))))
    pts.append((HIP_Y0, BOSS_ZTOP))
    arc = _prism_yz([(s * y, z) for y, z in pts], g1 + 0.3, g0 - 0.3)
    h = sock.fuse(arc)
    # Sockel nur in der Lücke über die Schulter hinaus hochziehen, sonst unter den Ringen bleiben
    h = h.cut(_xcyl(R_INNER_CLEAR, xl - 40, xl + 40))
    h = h.cut(_box(xl - 40, xl + 40, -100, 100, BOSS_ZTOP, 300))
    return h


def leg_screw_pts(xl, s):
    return [(xl, s * (LEG_Y - LEG_SCREW_DY)), (xl, s * (LEG_Y + LEG_SCREW_DY))]


def bodenplatte():
    p = _plate(BOT_Z0, BOT_Z1, BOT_FLANGE, "<Z", 0.8)
    hips = [_hip(xl, s) for xl in LEG_X for s in (-1, 1)]
    p = fuse_all([p] + hips)
    cuts = [ring_envelope(i, 0.3).intersect(_box(-300, 300, -300, 300, BOT_Z1, 300)) for i in range(5)]
    for c in RING_C:
        for s in (-1, 1):
            cuts.append(csk_hole((c, s * RING_SCREW_Y, BOT_Z0), UP_Z, PLATE_T + 1.0))
    for s in (-1, 1):
        cuts.append(csk_hole((-FLANGE_T, s * BOT_FLANGE["sy"], BOT_FLANGE["sz"]), UP_X, FLANGE_T + 1.0, tip_up=UP_Z))
    for xl in LEG_X:
        for s in (-1, 1):
            for px, py in leg_screw_pts(xl, s):
                cuts.append(csk_hole((px, py, 80.0), DN_Z, SEAT_Z - BOT_Z0 + 1.0, recess=80.0 - SEAT_Z))
    return cut_all(p, cuts).clean()


# ------------------------------------------------------------------ Hinterteil
def _dt_slot(z0, z1, entry_below):
    """Schwalbenschwanz-Schlitz im Hinterteil (Zunge + Spiel), vorn offen, mit Einführfasen."""
    xa, xe = X_REAR_F + 2.0, X_PLATE_END - DT_LEN - DT_TOL - 0.25
    pts = [(xa, -_dt_half(xa, DT_TOL)), (xe, -_dt_half(xe, DT_TOL)), (xe, _dt_half(xe, DT_TOL)), (xa, _dt_half(xa, DT_TOL))]
    slot = _prism_xy(pts, z0, z1)
    # Mundfase an der Vorderseite
    m = 1.2
    mouth = _prism_xy([(xa, -_dt_half(X_REAR_F, DT_TOL) - m), (X_REAR_F - m - 0.6, -_dt_half(X_REAR_F - m - 0.6, DT_TOL)),
                       (X_REAR_F - m - 0.6, _dt_half(X_REAR_F - m - 0.6, DT_TOL)), (xa, _dt_half(X_REAR_F, DT_TOL) + m)], z0, z1)
    # Einführfase unten (Zunge kommt von unten in den Schlitz)
    big = [(xa, -_dt_half(xa, DT_TOL + 1.0)), (xe - 1.0, -_dt_half(xe, DT_TOL + 1.0)),
           (xe - 1.0, _dt_half(xe, DT_TOL + 1.0)), (xa, _dt_half(xa, DT_TOL + 1.0))]
    w0 = cq.Wire.makePolygon([V(x, y, entry_below - 0.01) for x, y in big], close=True)
    w1 = cq.Wire.makePolygon([V(x, y, entry_below + 1.2) for x, y in pts], close=True)
    from .util import loft_sections
    lead = loft_sections([w0, w1], ruled=True)
    return fuse_all([slot, mouth, lead])


def hinterteil():
    # Umriss: Kreis (Ringgröße) + Plattenstreifen oben/unten, Ecken gerundet
    disk = _xcyl(REAR_R, X_REAR_B, X_REAR_F)
    band = _box(X_REAR_B, X_REAR_F, -PLATE_HW, PLATE_HW, BOT_Z0, REAR_TOP)
    band = cq.Workplane().add(band).edges("|X").fillet(6.0).val()
    r = disk.fuse(band).clean()
    r = _chamfer_faces(r, "<X", 1.2)
    r = _chamfer_faces(r, ">X", 0.8)
    t0 = TOP_Z0 - DT_TOL
    cuts = [
        _dt_slot(t0, TOP_Z1 + DT_TOL, t0),                              # oberer Schlitz, Decke darüber
        _dt_slot(BOT_Z0 - 5.0, BOT_Z1 + DT_TOL, BOT_Z0 - 0.6),          # unterer Schlitz, unten offen
        # Tasche unter dem oberen Schlitz: Zunge kommt beim Ansetzen (LIFT höher) waagrecht hinein
        _box(X_PLATE_END - DT_LEN - DT_TOL - 0.25, X_REAR_F + 2.0, -(_dt_half(X_PLATE_END - DT_LEN, DT_TOL) + 0.5),
             _dt_half(X_PLATE_END - DT_LEN, DT_TOL) + 0.5, TOP_Z0 - LIFT - 0.5, t0 + 0.01),
    ]
    return cut_all(r, cuts).clean()


# ------------------------------------------------------------------ Beine
def leg_axis(xl, s):
    sx = 1.0 if xl > -90 else -1.0
    d = np.array([sx * math.tan(math.radians(LEG_SPLAY_X)), s * math.tan(math.radians(LEG_SPLAY_Y)), -1.0])
    top = np.array([xl, s * LEG_Y, BOT_Z0])
    return top, d


def _at(top, d, z):
    return top + d * (z - top[2]) / d[2]


def _hcircle(c, r):
    return cq.Wire.makeCircle(r, V(*c), V(0, 0, 1))


def bein_huf(xl, s):
    from .util import loft_sections
    top, d = leg_axis(xl, s)
    cj, cg = _at(top, d, JOINT_Z), _at(top, d, GROUND)
    # Bein: waagrechte Kreisschnitte entlang der gespreizten Achse, nach unten dicker
    zs = np.linspace(BOT_Z0, JOINT_Z, 5)
    rs = np.interp(zs, [JOINT_Z, BOT_Z0], [LEG_R_JOINT, LEG_R_TOP])
    leg = loft_sections([_hcircle(_at(top, d, z), r) for z, r in zip(zs, rs)])
    leg = cq.Workplane().add(leg).faces("<Z").edges().fillet(2.0).val()           # Rundung am Übergang
    peg = cq.Solid.makeCylinder(PEG_R, PEG_L + 0.01, V(cj[0], cj[1], JOINT_Z - PEG_L), V(0, 0, 1))
    peg = cq.Workplane().add(peg).faces("<Z").edges().chamfer(0.8).val()
    leg = leg.fuse(peg).clean()
    holes = [_blind_hole((px, py, BOT_Z0), DN_Z, INSERT_D, INSERT_L_STD + 1.0) for px, py in leg_screw_pts(xl, s)]
    leg = cut_all(leg, holes).clean()
    # Huf
    hz = np.linspace(JOINT_Z, GROUND, 3)
    hr = np.interp(hz, [GROUND, JOINT_Z], [LEG_R_SOLE, LEG_R_JOINT])
    hoof = loft_sections([_hcircle(_at(top, d, z), r) for z, r in zip(hz, hr)])
    hoof = cq.Workplane().add(hoof).faces("<Z").edges().fillet(4.0).val()         # Rundung am Boden
    # Sackloch mit ebenem Grund (im Druck kurze Brücke Ø12)
    sock = cq.Solid.makeCylinder(PEG_R + TOL_PRESS, PEG_L + 0.5 + 0.01, V(cj[0], cj[1], JOINT_Z - PEG_L - 0.5), V(0, 0, 1))
    hoof = hoof.cut(sock).clean()
    return leg, hoof


# ------------------------------------------------------------------ Kopf: Einsätze an der Rückseite
def kopf_insert_holes():
    holes = []
    for fl in (TOP_FLANGE, BOT_FLANGE):
        for s in (-1, 1):
            holes.append(_blind_hole((0.0, s * fl["sy"], fl["sz"]), UP_X, INSERT_D, INSERT_L_STD + 1.0))
    return holes


# ------------------------------------------------------------------ Aufbau
def build_koerper():
    parts = {}
    for i in range(5):
        parts[f"ring_{i + 1}"] = dict(shape=ring(i), color="holz", up=UP_X,
                                      desc=f"Ring {i + 1}, Ø{2 * RING_R[i]:.0f}, flach gedruckt")
    parts["deckplatte"] = dict(shape=deckplatte(), color="holz", up=DN_Z,
                               desc="Deckplatte: Lasche an den Kopf, Schwalbenschwanz hinten")
    parts["bodenplatte"] = dict(shape=bodenplatte(), color="holz", up=UP_Z,
                                desc="Bodenplatte mit 4 Hüften für die Beine, Lasche an den Kopf, Schwalbenschwanz hinten")
    parts["hinterteil"] = dict(shape=hinterteil(), color="holz", up=UP_X,
                               desc="Hinterteil, auf die Schwalbenschwänze gesteckt (Wolle einlegen)")
    k = 0
    for xl in LEG_X:
        for s in (1, -1):
            k += 1
            leg, hoof = bein_huf(xl, s)
            parts[f"bein_{k}"] = dict(shape=leg, color="holz", up=DN_Z, desc="Bein (Oberteil), Zapfen unten")
            parts[f"huf_{k}"] = dict(shape=hoof, color="dunkel", up=DN_Z, desc="Huf, auf den Zapfen gepresst")
    return parts
