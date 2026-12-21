"""Schritt 2: Körper an den fertigen Kopf (cad/kopf_import.py) anbauen.

Koordinaten wie beim Kopf: x nach vorn, y nach links, z nach oben; Kopfrückseite x = 0.
Aufbau (von vorn nach hinten):
  - Kopf (fest): Deck- und Bodenplatte sind vorn mit je einer Lasche an seine Rückseite
    geschraubt (M3-Senkkopf von innen, Ruthex im Kopf).
  - 5 Ringe (Fassform, Mitte größer).  Ringe 1, 2, 4 und 5 zweigeteilt, die Hälften schräg montiert
    (Draufsicht: außen nach vorn bzw. hinten, 15° / 7,5° / 0° / -7,5° / -15° -> Rundung über alle Rippen).
    Außenseite mit leichtem Fell (flache Strähnenrillen, im Druck senkrechte Wand -> stützfrei).
  - Deck- und Bodenplatte halb in den Ringen versenkt (Überblattung): an jeder Kreuzung je halbe
    Plattenstärke und halbe Ringstärke, Spiel 0,3 mm seitlich / 0,1 mm in der Höhe.  Die Ringe liegen
    lose in den Kerben der Bodenplatte und werden von der Deckplatte gehalten; die Ringhälften haben
    oben und unten je einen Zapfen in einer Tasche der Platten (keine Schrauben an den Ringen).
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
RING_C = [-22.5, -54.5, -89.5, -124.5, -151.6]   # Ringmitte (Endringe: Drehachse am Plattenrand)
RING_CH = 1.0
# Ringe 1, 2, 4, 5 zweigeteilt, die Hälften schräg (Draufsicht: außen nach vorn bzw. hinten)
TILT = {0: 15.0, 1: 7.5, 3: -7.5, 4: -15.0}  # Ringindex -> Winkel (Grad), + = Außenseite nach vorn (+x)
TILT_U = 20.0                               # Drehachse (senkrecht) im Abstand |y| = 20
HALF_U0 = 3.0                               # Hälften enden bei |y| = 3 (Spalt unter den Platten)

PLATE_HW = 32.0                             # halbe Plattenbreite
PLATE_T = 8.0
TOP_Z0, TOP_Z1 = 137.0, 145.0               # Deckplatte (innen = Wollraum Ø110 um ZC)
BOT_Z0, BOT_Z1 = 19.0, 27.0                 # Bodenplatte
TOP_MID, BOT_MID = 0.5 * (TOP_Z0 + TOP_Z1), 0.5 * (BOT_Z0 + BOT_Z1)   # Überblattung: halbe Stärke
CHORD_T, CHORD_B = TOP_Z0, BOT_Z1           # Ring innen oben/unten abgeflacht (bündig mit den Platten)
NOTCH_TOL = 0.25                            # Spiel Ring/Plattenkante seitlich
LAP_TOL = 0.3                               # Spiel der Kerben in den Platten (Ringbreite, Ringbogen)
LAP_Z = 0.1                                 # Spiel in der Höhe (Kerbgrund)
# Verschraubung Ring <-> Platten: Lasche an der Ringinnenseite (Rückseite, ragt 8,5 mm in die Lücke),
# M3-Senkkopf von innen durch die Lasche in Ruthex kurz in der Platte (außen unsichtbar)
LUG_U0, LUG_U1 = 21.0, 29.0                 # Lasche bei |y| 21..29 (außerhalb des Wollraums Ø110)
LUG_T, LUG_L, LUG_HX = 4.0, 8.5, 4.6        # Stärke, Überstand hinter dem Ring, Schraubenabstand zur Ringfläche
CAP_K = 8.0                                 # Ringe oben/unten weich auf Plattenhöhe begrenzt (Glättbreite)

FLANGE_T = 5.0                              # Laschen an der Kopfrückseite (x = -5 .. 0)
TOP_FLANGE = dict(hw=32.0, z0=TOP_Z0 - 20.0, z1=TOP_Z0, sz=TOP_Z0 - 10.0, sy=16.0)
BOT_FLANGE = dict(hw=24.0, z0=BOT_Z1, z1=BOT_Z1 + 20.0, sz=BOT_Z1 + 10.0, sy=12.0)

# Hinterteil + Schwalbenschwanz
X_PLATE_END = -173.75                       # Plattenende = Ansatz der Zunge
X_REAR_F, X_REAR_B = -174.0, -184.5         # Hinterteil Vorder-/Rückseite
DT_NECK, DT_HEAD, DT_LEN = 9.0, 13.0, 7.0   # halbe Breiten am Hals / am Ende, Zungenlänge
DT_TOL = TOL_SLIDE                          # Spiel pro Seite
DT_CH = 1.0                                 # Fasen an der Zunge
# Platten hinten 45° zum Hinterteil abgeknickt (Deckplatte nach unten, Bodenplatte nach oben, gespiegelt um ZC).
# Außenfläche der Schräge = Ebene z - x = C_OUT (oben); sie läuft als 45°-Fase über die ganze Stärke des
# Hinterteils weiter.  Innenfläche parallel (Plattenstärke senkrecht zur Schräge = PLATE_T).
BEND_DROP = 11.0                            # Absenkung der Außenfläche bis zur Vorderseite des Hinterteils
X_BEND_O = X_REAR_F + BEND_DROP             # Knick außen
X_BEND_I = X_BEND_O + PLATE_T * (math.sqrt(2) - 1)   # Knick innen
C_OUT = TOP_Z1 - X_BEND_O                   # Deckplatte außen: z = x + C_OUT
C_IN = TOP_Z0 - X_BEND_I                    # Deckplatte innen:  z = x + C_IN
BEND_R_IN = 2.0                             # Rundung am Knick innen (außen = Druckbettseite: scharfer 45°-Knick)
REAR_Z1 = X_REAR_F + C_OUT                  # Hinterteil oben (Vorderkante) = Ende der Plattenschräge
REAR_Z0 = 2 * ZC - REAR_Z1                  # Hinterteil unten (gespiegelt)
DT_WALL = 2.5                               # Decke über der oberen Zunge (senkrecht gemessen)
LIFT = 10.0                                 # so viel höher ansetzen (obere Zunge in der Tasche)
BT_HW = 10.0                                # untere Zunge: gerade (halbe Breite), Verriegelung macht die obere
# Draufsicht: Platten in der Mitte breiter (Bogen wie das Fass), weich in die Plattenbreite übergehend
BULGE_W, BULGE_XC, BULGE_R, BULGE_K = 41.0, -89.5, 178.0, 10.0
PLATE_CR = 5.0                              # Eckenradius hinten (Draufsicht)

# Beine
GROUND = -10.0                               # Beinteil (Bein + Huf) 29 mm, sichtbares Bein wie bisher
LEG_Y = 52.0
LEG_SPLAY_Y, LEG_SPLAY_X = 12.0, 3.0        # Grad nach außen / nach vorn bzw. hinten
LEG_R_TOP, LEG_R_JOINT, LEG_R_SOLE = 17.0, 18.6, 19.6
# Vorderbeine (Bein + Huf) nach vorn gezogen für mehr Kippsicherheit nach vorn: Achse oben unverändert
# (Schnittstelle zur Bodenplatte identisch), nach unten weich nach vorn gekrümmt: dx = LEG_VOR_A * t^LEG_VOR_P,
# t = 0 an der Bodenplatte, 1 am Boden
LEG_VOR_A, LEG_VOR_P = 16.0, 1.6
# Klaue (Vorderhuf): Spalt vorn mittig von der Sohle (breit) bis zur Fuge (schmal), Kanten gerundet
KLAUE_B, KLAUE_T = (6.5, 1.2), (2.8, 0.8)       # Breite / Tiefe an Sohle und Fuge
KLAUE_R = 0.6                                # Rundung der Spaltkanten (Vorderhufe)
KLAUE_B_H, KLAUE_T_H = (4.5, 1.0), (1.8, 0.5)   # Hinterhufe: Klaue etwas schwächer
KLAUE_R_HINTEN = 0.6                         # Hinterhufe: Rundung der Spaltkanten
HUF_VOR_E = 9.0                              # Vorderhuf: Sohle zusätzlich nach vorn (Hufspitze), Front ≤ 45° (Druck Oberseite aufs Bett)
JOINT_Z = GROUND + 10.0                     # Trennung Bein / Huf (Huf ≈ 1/3 der Beinhöhe)
PEG_R, PEG_L = 6.0, 6.0                     # Pressfit-Zapfen am Bein
LEG_SCREW_DY = (-12.0, -4.0)                # zwei Schrauben je Bein (y-Versatz zur Beinmitte, nach innen:
                                            # Zugang von innen aus dem Wollraum, außen kein Loch)
SEAT_Z = BOT_Z0 + 12.0                      # Sitz des Senkkopfs in der Hüfte
HIP_Y0, HIP_Y1, HIP_Z1, HIP_HX = 20.0, 70.0, BOT_Z1 + 8.0, 18.0
BOSS_ZTOP = 70.0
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
def half_beta(i, s):
    """Drehwinkel (Grad, um +z) der Ringhälfte s (+1 links, -1 rechts) von Ring i."""
    return -s * TILT[i]


def tilt_xy(i, s, x, y):
    """Punkt (x, y) einer ungedrehten Ringhälfte in die Montagelage drehen."""
    if i not in TILT:
        return np.array([x, y], float)
    b = math.radians(half_beta(i, s))
    px, py = RING_C[i], s * TILT_U
    dx, dy = x - px, y - py
    return np.array([px + dx * math.cos(b) - dy * math.sin(b), py + dx * math.sin(b) + dy * math.cos(b)])


def _tilt(sol, i, s):
    return sol.rotate(V(RING_C[i], s * TILT_U, 0), V(RING_C[i], s * TILT_U, 1), half_beta(i, s))


def _tilt_mat(i, s):
    """4x3-Matrix (manifold3d) der Drehung der Ringhälfte in die Montagelage."""
    b = math.radians(half_beta(i, s))
    R = np.array([[math.cos(b), -math.sin(b), 0], [math.sin(b), math.cos(b), 0], [0, 0, 1.0]])
    p = np.array([RING_C[i], s * TILT_U, 0.0])
    return np.hstack([R, (p - R @ p)[:, None]])


def ring_face_x(i, s, y, side):
    """x der Vorder- (side=+1) bzw. Rückseite (-1) von Ring i auf der Seite s bei |y| (Montagelage)."""
    if i not in TILT:
        return RING_C[i] + side * RING_W / 2
    # ungedrehter Punkt (c + side*W/2, s*u) landet bei |y|: u numerisch suchen
    us = np.linspace(0, 100, 2001)
    ys = np.array([abs(tilt_xy(i, s, RING_C[i] + side * RING_W / 2, s * u)[1]) for u in us])
    u = np.interp(abs(y), ys, us)
    return float(tilt_xy(i, s, RING_C[i] + side * RING_W / 2, s * u)[0])


def _half_box(s, off=0.0):
    u0 = HALF_U0 - off
    return _box(-400, 400, u0, 300, -300, 300) if s > 0 else _box(-400, 400, -300, -u0, -300, 300)


def ring_envelope(i, off=0.0):
    """Hüllkörper (für Aussparungen) in Montagelage; geteilte Ringe als zwei gedrehte Halbscheiben."""
    c, R = RING_C[i], RING_R[i]
    full = _xcyl(R + off, c - RING_W / 2 - off, c + RING_W / 2 + off)
    if i not in TILT:
        return full
    return fuse_all([_tilt(full.intersect(_half_box(s, off)), i, s) for s in (-1, 1)])


def _ring_body(i, s=None):
    """Ring (s=None) bzw. Hälfte s, ungedreht: oben und unten im Plattenbereich auf halbe Höhe
    ausgeklinkt (Überblattung): Band zwischen Innenabflachung (= Platteninnenseite) und Plattenmitte.
    Die Ausklinkung wird in Montagelage parallel zur Plattenkante gelegt und für die Hälften
    in deren ungedrehte Lage zurückgedreht."""
    c, R = RING_C[i], RING_R[i]
    x0, x1 = c - RING_W / 2, c + RING_W / 2
    r = _xcyl(R, x0, x1)
    inner = _xcyl(R - RING_T, x0 - 1, x1 + 1).intersect(_box(x0 - 1, x1 + 1, -100, 100, CHORD_B, CHORD_T))
    r = r.cut(inner)
    r = cq.Workplane().add(r).faces("<X or >X").edges().chamfer(RING_CH).val()
    if s is not None:
        r = r.intersect(_half_box(s))
    cuts = [plate_prism(NOTCH_TOL, TOP_MID - LAP_Z, 300), plate_prism(NOTCH_TOL, -300, BOT_MID + LAP_Z)]
    if s is not None and i in TILT:
        cuts = [b.rotate(V(c, s * TILT_U, 0), V(c, s * TILT_U, 1), -half_beta(i, s)) for b in cuts]
    return cut_all(r, cuts)


def _lug_boxes(i, s, off=0.0):
    """Laschen von Ring i, Seite s (ungedreht), oben und unten; off > 0: Freiraum (Hüften)."""
    c = RING_C[i]
    xb = c - RING_W / 2                                  # Rückseite
    y0, y1 = (LUG_U0 - off, LUG_U1 + off) if s > 0 else (-LUG_U1 - off, -LUG_U0 + off)
    if off > 0:
        return [_box(xb - LUG_L - off, c + RING_W / 2 + off, y0, y1, BOT_Z1, 300)]
    zb0, zb1 = BOT_MID + LAP_Z, BOT_Z1 + LUG_T
    zt0, zt1 = TOP_Z0 - LUG_T, TOP_MID - LAP_Z
    boxes = [_box(xb, c + RING_W / 2, y0, y1, zb0, zb1), _box(xb - LUG_L, xb + 0.5, y0, y1, BOT_Z1, zb1),
             _box(xb, c + RING_W / 2, y0, y1, zt0, zt1), _box(xb - LUG_L, xb + 0.5, y0, y1, zt0, TOP_Z0)]
    if i != 4:
        return boxes
    # Ring 5: Laschen hinter dem Ring liegen unter der Schräge der Platten -> schräge Lasche (Stärke LUG_T
    # senkrecht zur Schräge, 0,1 mm Luft zur Platte); in Montagelage gebaut und zurückgedreht
    t = LUG_T * math.sqrt(2)
    top_slab = _slab(C_IN - LAP_Z - t, C_IN - LAP_Z, -400, 400)
    top_free = _slab(-1000, C_IN - LAP_Z, -400, 400)
    def asm(b):
        return _tilt(b, i, s)
    def back(b):
        return b.rotate(V(c, s * TILT_U, 0), V(c, s * TILT_U, 1), -half_beta(i, s))
    # Stirnseite unter dem Ring 45° geneigt (x + z <= ...): im Druck keine Brücke
    ze = xb + 0.5 + C_IN - LAP_Z
    end = _prism_xy([(-400, -400), (xb + 30, -400), (xb + 30, 400), (-400, 400)], 0, 300)
    end = end.cut(_slab_sum(xb + 0.5 + ze))
    big_t = asm(_box(xb - LUG_L, xb + 20, y0, y1, TOP_Z0 - 25, TOP_Z0)).intersect(asm(end))
    big_b = asm(_box(xb - LUG_L, xb + 20, y0, y1, BOT_Z1, BOT_Z1 + 25)).intersect(_mirror(asm(end)))
    out = [back(asm(boxes[0]).intersect(_mirror(top_free))), back(big_b.intersect(_mirror(top_slab))),
           back(asm(boxes[2]).intersect(top_free)), back(big_t.intersect(top_slab))]
    return out


N5_TOP = (-1 / math.sqrt(2), 0.0, 1 / math.sqrt(2))     # Ring 5: Schraubrichtung senkrecht zur Plattenschräge
N5_BOT = (-1 / math.sqrt(2), 0.0, -1 / math.sqrt(2))


def lug5_axes(s):
    """Ring 5, Seite s: (Punkt auf der Platteninnenfläche, Richtung in die Platte) oben und unten (Montagelage)."""
    xh = RING_C[4] - RING_W / 2 - LUG_HX
    x, y = tilt_xy(4, s, xh, s * 0.5 * (LUG_U0 + LUG_U1))
    return [((x, y, x + C_IN), N5_TOP), ((x, y, 2 * ZC - (x + C_IN)), N5_BOT)]


def _lug_holes(i, s):
    """Senkbohrungen in den Laschen (ungedreht), Schraube von innen zur Platte."""
    xh = RING_C[i] - RING_W / 2 - LUG_HX
    yh = s * 0.5 * (LUG_U0 + LUG_U1)
    if i == 4:
        out = []
        for p, n in lug5_axes(s):
            o = np.asarray(p) - np.asarray(n) * (LUG_T + LAP_Z)
            h = csk_hole(o, n, LUG_T + 1.0, tip_up=DN_X)
            out.append(h.rotate(V(RING_C[i], s * TILT_U, 0), V(RING_C[i], s * TILT_U, 1), -half_beta(i, s)))
        return out
    return [csk_hole((xh, yh, BOT_Z1 + LUG_T), DN_Z, LUG_T + 1.0, tip_up=DN_X),
            csk_hole((xh, yh, TOP_Z0 - LUG_T), UP_Z, LUG_T + 1.0, tip_up=DN_X)]


def lug_screw_pts(i):
    """(x, y) der Ringschrauben in Montagelage (je Seite eine, oben und unten gleich)."""
    xh = RING_C[i] - RING_W / 2 - LUG_HX
    return [tuple(tilt_xy(i, s, xh, s * 0.5 * (LUG_U0 + LUG_U1))) for s in (-1, 1)]


def lug_clear(i):
    """Freiraum für die unteren Laschen in Montagelage (für die Hüften der Bodenplatte)."""
    out = []
    if i == 4:                                           # Ring 5: Laschen hinten, keine Hüfte dort
        return out
    for s in (-1, 1):
        for b in _lug_boxes(i, s, 0.3):
            out.append(_tilt(b, i, s) if i in TILT else b)
    return out


# --- Fell auf der Ringaußenseite: Radius R - g(θ, x), g >= 0 (flache Strähnenrillen)
FUR_N, FUR_DX = 1080, 0.25          # Auflösung am Umfang / quer
FUR_W, FUR_A, FUR_FINE = 4.6, 0.62, 0.09   # Strähnenbreite, Rillentiefe, feine Haarlinien


def fur_depth(i, th, xr):
    """Rillentiefe (mm) am Winkel th (rad) und Querlage xr (mm, Ringmitte = 0)."""
    rng = np.random.default_rng(7 + i)
    ph = rng.uniform(0, 2 * np.pi, 64)
    # Strähnen laufen am Umfang entlang, leicht gewellt
    q = xr + 0.9 * np.sin(th * 11 + ph[0]) + 0.5 * np.sin(th * 23 + ph[1])
    q = q + FUR_W * 0.37 * i
    k = np.round(q / FUR_W)                       # nächste Rille (zwischen zwei Strähnen)
    t = q / FUR_W - k                             # -0.5 .. 0.5, Rille bei 0
    # Rillen werden entlang des Umfangs tiefer/flacher (Strähnen teilen sich und laufen zusammen)
    kk = k.astype(int) % 32
    nlen = np.array([5, 6, 7, 8, 9])[kk % 5]          # ganze Zahl -> nahtlos am Umfang
    m = 0.5 + 0.5 * np.cos(nlen * th + ph[kk])
    m = 0.25 + 0.75 * m ** 1.5
    prof = np.cos(np.pi * t)                      # 1 in der Rille, 0 auf dem Strähnenrücken
    g = FUR_A * m * prof ** 1.6
    g = g + FUR_FINE * 0.5 * (1 - np.cos(2 * np.pi * (q * 0.97) / 1.15 + 0.6 * np.sin(th * 17 + ph[2])))
    # an den Fasen auslaufen lassen
    d = RING_W / 2 - np.abs(xr)
    fade = np.clip((d - RING_CH - 0.4) / 2.2, 0, 1)
    fade = fade * fade * (3 - 2 * fade)
    return g * fade


def _smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def _capped_r(R, th):
    """Außenradius, oben/unten weich auf Ober- bzw. Unterkante der Platten begrenzt
    (Ringe enden bündig mit den Platten, die Rundung läuft in die Plattenkante aus)."""
    sn = np.sin(th)
    z = ZC + R * sn
    zt = _smin(z, TOP_Z1, CAP_K)
    zb = -_smin(-z, -BOT_Z0, CAP_K)
    r = np.full_like(th, R, dtype=float)
    up, dn = sn > 0.25, sn < -0.25
    r[up] = np.minimum(R, (zt[up] - ZC) / sn[up])
    r[dn] = np.minimum(R, (zb[dn] - ZC) / sn[dn])
    return r


def _fur_rod(i):
    """Massiver Rotationskörper um die Fassachse mit Fellrillen (manifold3d)."""
    from .mesh import _mk
    c, R = RING_C[i], RING_R[i]
    xs = np.arange(c - RING_W / 2 - 1.0, c + RING_W / 2 + 1.0 + 1e-6, FUR_DX)
    th = np.linspace(0, 2 * np.pi, FUR_N, endpoint=False)
    TH, XS = np.meshgrid(th, xs, indexing="ij")                   # [n_th, n_x]
    r = _capped_r(R, TH) - fur_depth(i, TH, XS - c)
    V3 = np.stack([XS, r * np.cos(TH), ZC + r * np.sin(TH)], -1).reshape(-1, 3)
    nt, nx = len(th), len(xs)
    idx = np.arange(nt * nx).reshape(nt, nx)
    a = idx; b = np.roll(idx, -1, 0)
    q00, q10, q01, q11 = a[:, :-1], b[:, :-1], a[:, 1:], b[:, 1:]
    F = np.concatenate([np.stack([q00, q11, q01], -1).reshape(-1, 3), np.stack([q00, q10, q11], -1).reshape(-1, 3)])
    c0, c1 = len(V3), len(V3) + 1
    V3 = np.vstack([V3, [[xs[0], 0, ZC], [xs[-1], 0, ZC]]])
    j, j1 = idx[:, 0], np.roll(idx[:, 0], -1)
    e, e1 = idx[:, -1], np.roll(idx[:, -1], -1)
    F = np.concatenate([F, np.stack([np.full(nt, c0), j1, j], -1), np.stack([np.full(nt, c1), e, e1], -1)])
    man = _mk(V3, F)
    if man is None or man.volume() < 0:
        man = _mk(V3, F[:, ::-1])
    return man


def _ring_solid(i, s=None):
    """Ring bzw. Hälfte (CadQuery, ungedreht) mit Laschen und Senkbohrungen, ohne Fell."""
    sides = (-1, 1) if s is None else (s,)
    body = fuse_all([_ring_body(i, s)] + [b for t in sides for b in _lug_boxes(i, t)])
    return cut_all(body, [h for t in sides for h in _lug_holes(i, t)]).clean()


def ring_mesh(i, s=None):
    """Ring (s=None) bzw. Ringhälfte s mit Fell als Manifold, in Montagelage."""
    from .mesh import to_manifold
    man = to_manifold(_ring_solid(i, s), 0.02, 0.1) ^ _fur_rod(i)
    if s is not None:
        man = man.transform(_tilt_mat(i, s))
    return man


def ring(i):
    return _ring_solid(i)


def ring_half(i, s):
    """Hälfte s eines geteilten Rings (ohne Fell, CadQuery), in Montagelage gedreht."""
    return _tilt(_ring_solid(i, s), i, s)


def ring_half_up(i, s):
    """Druckrichtung nach oben = Rückseite (Laschen zeigen nach oben)."""
    b = math.radians(half_beta(i, s))
    return (-math.cos(b), -math.sin(b), 0.0)


# ------------------------------------------------------------------ Platten
def _mirror(sol):
    """Deckplatte -> Bodenplatte: Spiegelung an der Fassachse (z -> 2 ZC - z)."""
    return sol.mirror("XY", V(0, 0, ZC))


def _slab(c_lo, c_hi, x0, x1, hw=300.0):
    """Bereich c_lo <= z - x <= c_hi (45°-Streifen) für x0 <= x <= x1."""
    pts = [(x0, x0 + c_lo), (x1, x1 + c_lo), (x1, x1 + c_hi), (x0, x0 + c_hi)]
    w = cq.Wire.makePolygon([V(x, -hw, z) for x, z in pts], close=True)
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(w), V(0, 2 * hw, 0))


def _slab_sum(c):
    """Bereich z + x >= c."""
    pts = [(-400, c + 400), (400, c - 400), (400, 1000), (-400, 1000)]
    w = cq.Wire.makePolygon([V(x, -300, z) for x, z in pts], close=True)
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(w), V(0, 600, 0))


def plate_hw(x):
    """halbe Plattenbreite (Draufsicht): Plattenbreite, in der Mitte als flacher Bogen breiter."""
    x = np.asarray(x, float)
    arc = BULGE_W - BULGE_R + np.sqrt(np.clip(BULGE_R ** 2 - (x - BULGE_XC) ** 2, 0, None))
    return -_smin(-np.full_like(x, PLATE_HW), -arc, BULGE_K)


def plate_outline(off=0.0, x1=0.0):
    """Draufsicht-Umriss (Wire): vorn gerade (Kopf), Seiten mit Bogen, hinten gerundete Ecken."""
    xe, r = X_PLATE_END - off, PLATE_CR + off
    xs = np.linspace(x1, xe + r, max(8, int((x1 - xe - r) / 2.0)))
    side = [V(x, float(plate_hw(x)) + off, 0) for x in xs]
    w0, wr = float(plate_hw(x1)) + off, float(plate_hw(xe + r)) + off
    c = math.cos(math.radians(45))
    edges = [cq.Edge.makeLine(V(x1, -w0, 0), V(x1, w0, 0)),
             cq.Edge.makeSpline(side, tangents=[V(-1, 0, 0), V(-1, 0, 0)]),
             cq.Edge.makeThreePointArc(V(xe + r, wr, 0), V(xe + r - r * c, wr - r + r * c, 0), V(xe, wr - r, 0)),
             cq.Edge.makeLine(V(xe, wr - r, 0), V(xe, -(wr - r), 0)),
             cq.Edge.makeThreePointArc(V(xe, -(wr - r), 0), V(xe + r - r * c, -(wr - r + r * c), 0), V(xe + r, -wr, 0)),
             cq.Edge.makeSpline([V(p.x, -p.y, 0) for p in side[::-1]], tangents=[V(1, 0, 0), V(1, 0, 0)])]
    return cq.Wire.assembleEdges(edges)


def plate_prism(off, z0, z1, x1=0.0):
    w = plate_outline(off, x1)
    f = cq.Face.makeFromWires(w).translate(V(0, 0, z0))
    return cq.Solid.extrudeLinear(f, V(0, 0, z1 - z0))


def _fillet_pts(p, d1, d2, r):
    """Tangentenpunkte und Bogenmitte einer Ecke p (Richtung vorher d1, nachher d2), Radius r."""
    p, d1, d2 = (np.asarray(v, float) for v in (p, d1, d2))
    d1, d2 = d1 / np.linalg.norm(d1), d2 / np.linalg.norm(d2)
    th = math.acos(np.clip(d1 @ d2, -1, 1))
    t = r * math.tan(th / 2)
    u = (d2 - d1) / np.linalg.norm(d2 - d1)
    cen = p + u * r / math.cos(th / 2)
    return p - d1 * t, cen - u * r, p + d2 * t


def _top_profile_solid():
    """Seitenansicht der Deckplatte (x, z): waagrecht, hinten 45° nach unten bis zum Hinterteil, als Prisma in y."""
    xe = X_PLATE_END
    s2 = 1 / math.sqrt(2)
    b1, bm, b2 = _fillet_pts((X_BEND_I, TOP_Z0), (s2, s2), (1, 0), BEND_R_IN)
    P = lambda q: V(q[0], -120, q[1])
    pts = [(0.0, TOP_Z1), (X_BEND_O, TOP_Z1), (xe, xe + C_OUT), (xe, xe + C_IN), b1, bm, b2, (0.0, TOP_Z0)]
    e = [cq.Edge.makeLine(P(pts[0]), P(pts[1])), cq.Edge.makeLine(P(pts[1]), P(pts[2])),
         cq.Edge.makeLine(P(pts[2]), P(pts[3])), cq.Edge.makeLine(P(pts[3]), P(pts[4])),
         cq.Edge.makeThreePointArc(P(pts[4]), P(pts[5]), P(pts[6])),
         cq.Edge.makeLine(P(pts[6]), P(pts[7])), cq.Edge.makeLine(P(pts[7]), P(pts[0]))]
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.assembleEdges(e)), V(0, 240, 0))


def _edges_between(sol, pa, pb):
    """Kanten zwischen einer Fläche mit pa(normale, mitte) und einer mit pb(...)."""
    fa, fb = [], []
    for f in sol.Faces():
        n = f.normalAt(f.Center()); c = f.Center()
        if pa(n, c):
            fa.append(f)
        if pb(n, c):
            fb.append(f)
    eb = [e for f in fb for e in f.Edges()]
    out = []
    for f in fa:
        for e in f.Edges():
            if any(e.isSame(x) for x in eb) and not any(e.isSame(x) for x in out):
                out.append(e)
    return out


def _plate_body(top, ch):
    """Platte mit Bogen (Draufsicht) und Knick (Seitenansicht); Außenkanten gefast (Druckbettseite)."""
    prof = _top_profile_solid()
    if not top:
        prof = _mirror(prof)
    p = prof.intersect(plate_prism(0.0, -10, 200))
    sg = 1 if top else -1
    outer = lambda n, c: sg * n.z > 0.3
    side = lambda n, c: abs(n.z) < 0.1 and abs(n.x) < 0.99
    try:
        p = p.chamfer(ch * 0.8, ch, _edges_between(p, outer, side))
    except Exception as ex:
        print("   Fase Plattenrand nicht möglich:", ex)
    return p


def _dt_half(x, off=0.0):
    """halbe Breite der Schwalbenschwanz-Zunge an der Stelle x (wird nach hinten breiter)."""
    return DT_NECK + (X_PLATE_END - x) * (DT_HEAD - DT_NECK) / DT_LEN + off


def tongue(top):
    """Obere Zunge: Schwalbenschwanz (nach hinten breiter), schräg wie die Plattenschräge, unter einer Decke
    im Hinterteil.  Untere Zunge: gerade, unten bündig mit der Fase des Hinterteils."""
    xe = X_PLATE_END - DT_LEN
    xs = X_PLATE_END + 1.5
    if top:
        pts = [(xs, -_dt_half(xs)), (xe, -_dt_half(xe)), (xe, _dt_half(xe)), (xs, _dt_half(xs))]
        t = _prism_xy(pts, 60, 200).intersect(_slab(C_IN, C_OUT - DT_WALL - DT_TOL, xe - 5, xs + 5))
    else:
        t = _prism_xy([(xs, -BT_HW), (xe, -BT_HW), (xe, BT_HW), (xs, BT_HW)], 60, 200)
        t = _mirror(t.intersect(_slab(C_IN, C_OUT, xe - 5, xs + 5)))
    try:
        t = cq.Workplane().add(t).edges("not(|Z)").chamfer(DT_CH * 0.8).val()
        t = cq.Workplane().add(t).edges("|Z and <X").chamfer(DT_CH).val()
    except Exception as ex:
        print("   Fase Zunge nicht möglich:", ex)
    return t


def _plate(top, flange, ch):
    p = _plate_body(top, ch)
    f = _box(-FLANGE_T, 0.0, -flange["hw"], flange["hw"], flange["z0"], flange["z1"])
    return fuse_all([p, f, tongue(top)])


def _lap_notch(i, top):
    """Kerbe für Ring i in der Platte (Überblattung): Ringband + Spiel, halbe Plattenstärke tief."""
    env = ring_envelope(i, LAP_TOL)
    if top:
        return [env.intersect(_box(-300, 300, -300, 300, -300, TOP_MID))]
    # unten: auch außerhalb der Platte alles im Hüllkörper frei (Hüften laufen unter die Ringe)
    keep = plate_prism(0.0, -300, BOT_MID, x1=40.0)
    return [env.cut(keep)] + lug_clear(i)


def deckplatte():
    """Deckplatte: halb in den Ringen versenkt (Kerben unten), Lasche an den Kopf, oben ohne Schrauben."""
    p = _plate(True, TOP_FLANGE, 1.2)
    holes = []
    for i in range(5):
        holes += _lap_notch(i, True)
        if i == 4:
            holes += [_blind_hole(a[0][0], a[0][1], INSERT_D, INSERT_L_SHORT + 1.0) for a in (lug5_axes(-1), lug5_axes(1))]
        else:
            holes += [_blind_hole((x, y, TOP_Z0), UP_Z, INSERT_D, INSERT_L_SHORT + 1.0) for x, y in lug_screw_pts(i)]
    for s in (-1, 1):
        holes.append(csk_hole((-FLANGE_T, s * TOP_FLANGE["sy"], TOP_FLANGE["sz"]), UP_X, FLANGE_T + 1.0, tip_up=DN_Z))
    return cut_all(p, holes).clean()


def _hip(xl, s):
    """Hüfte (Erhöhung der Bodenplatte zwischen zwei Ringen) für ein Bein."""
    # runder Sockel: setzt das Bein nach oben fort, oben als Kuppel (Schulter, läuft unter die Ringe)
    # Sockel folgt der (gespreizten) Beinachse nach oben -> kein Knick an der Trennfuge
    from .util import loft_sections
    yc = s * LEG_Y
    top, d = leg_axis(xl, s)
    zs = np.linspace(BOT_Z0, HIP_Z1, 5)
    sock = loft_sections([_hcircle(_at(top, d, z), LEG_R_TOP) for z in zs])
    ct = _at(top, d, HIP_Z1)
    dome = cq.Solid.makeSphere(LEG_R_TOP, V(*ct)).intersect(
        _box(ct[0] - 30, ct[0] + 30, ct[1] - 30, ct[1] + 30, HIP_Z1 - 0.01, HIP_Z1 + 30))
    sock = sock.fuse(dome)
    sock = sock.fuse(_box(xl - HIP_HX, xl + HIP_HX, min(s * HIP_Y0, yc), max(s * HIP_Y0, yc), BOT_Z0, BOT_Z1))
    # Bogen zwischen den Ringen (folgt der Fassform), nur in der Lücke; am schrägen Endring wird er
    # unten mit dessen Hüllkörper beschnitten (folgt so der schrägen Ringfläche)
    rmin = min(RING_R[0], RING_R[1]) if xl > -90 else min(RING_R[3], RING_R[4])
    # Querschnitt: Fassbogen (Radius des kleineren Nachbarrings) bis zur 45°-Stelle, darunter 45°-Fase
    a45 = math.radians(45)
    y45, z45 = rmin * math.cos(a45), ZC - rmin * math.sin(a45)
    pts = [(HIP_Y0, BOT_Z1 - 1.0), (y45 - (z45 - BOT_Z1 + 1.0), BOT_Z1 - 1.0), (y45, z45)]
    for a in np.linspace(45, math.degrees(math.asin((ZC - BOSS_ZTOP) / rmin)), 12)[1:]:
        pts.append((rmin * math.cos(math.radians(a)), ZC - rmin * math.sin(math.radians(a))))
    pts.append((HIP_Y0, BOSS_ZTOP))
    # Bogen genau in der Lücke: zwischen den (schrägen) Ringflächen der beiden Nachbarringe, 0,3 mm Spiel
    # (feste x-Grenzen ließen am schrägen Ring dünne Stege stehen)
    i_in, i_out = (1, 0) if xl > -90 else (3, 4)
    sd = 1 if i_out < i_in else -1
    arc = _prism_yz([(s * y, z) for y, z in pts], xl - 40, xl + 40)
    for i, side in ((i_in, sd), (i_out, -sd)):
        f = RING_C[i] + side * (RING_W / 2 + 0.3)
        slab = _box(f, f + 200, -300, 300, -300, 300) if side > 0 else _box(f - 200, f, -300, 300, -300, 300)
        arc = arc.intersect(_tilt(slab, i, s) if i in TILT else slab)
    h = sock.fuse(arc)
    # Sockel nur in der Lücke über die Schulter hinaus hochziehen, sonst unter den Ringen bleiben
    h = h.cut(_xcyl(R_INNER_CLEAR, xl - 40, xl + 40))
    h = h.cut(_box(xl - 40, xl + 40, -100, 100, BOSS_ZTOP, 300))
    return h


def _gap_faces(i_in, i_out, ys):
    """x-Grenzen zwischen innerem Ring i_in und äußerem Ring i_out (vorn: i_out=0, hinten: i_out=4)."""
    sd = 1 if i_out < i_in else -1           # Seite des inneren Rings, die zur Lücke zeigt
    f_in = [ring_face_x(i_in, 1, y, sd) for y in ys]
    f_out = [ring_face_x(i_out, 1, y, -sd) for y in ys]
    return f_in, f_out


def hip_gap(xl):
    """x-Bereich des Hüftbogens: vom inneren Nachbarring (Fläche, die zur Lücke zeigt) bis zur
    Außenseite des Endrings; was in den Ringen liegt, schneidet deren Hüllkörper wieder heraus."""
    ys = np.linspace(HIP_Y0, HIP_Y1, 11)
    if xl > -90:      # vorn: Ring 2 .. Ring 1
        f_in, _ = _gap_faces(1, 0, ys)
        lo = max(f_in) + 0.5
        hi = min(ring_face_x(0, 1, y, 1) for y in ys) - 0.5
    else:             # hinten: Ring 5 .. Ring 4
        f_in, _ = _gap_faces(3, 4, ys)
        lo = max(ring_face_x(4, 1, y, -1) for y in ys) + 0.5
        hi = min(f_in) - 0.5
    return lo, hi


def _leg_x():
    """Beine mittig in der Lücke Ring 1/2 bzw. 4/5 auf Höhe der Beinachse (|y| = LEG_Y)."""
    fi, fo = _gap_faces(1, 0, [LEG_Y])
    front = 0.5 * (fi[0] + fo[0])
    fi, fo = _gap_faces(3, 4, [LEG_Y])
    rear = 0.5 * (fi[0] + fo[0])
    return [round(front, 2), round(rear, 2)]


LEG_X = _leg_x()


def leg_screw_pts(xl, s):
    return [(xl, s * (LEG_Y + dy)) for dy in LEG_SCREW_DY]


def bodenplatte():
    p = _plate(False, BOT_FLANGE, 0.8)
    hips = [_hip(xl, s) for xl in LEG_X for s in (-1, 1)]
    p = fuse_all([p] + hips)
    cuts = []
    for i in range(5):
        cuts += _lap_notch(i, False)
        if i == 4:
            cuts += [_blind_hole(a[1][0], a[1][1], INSERT_D, INSERT_L_SHORT + 1.0) for a in (lug5_axes(-1), lug5_axes(1))]
        else:
            cuts += [_blind_hole((x, y, BOT_Z1), DN_Z, INSERT_D, INSERT_L_SHORT + 1.0) for x, y in lug_screw_pts(i)]
    for s in (-1, 1):
        cuts.append(csk_hole((-FLANGE_T, s * BOT_FLANGE["sy"], BOT_FLANGE["sz"]), UP_X, FLANGE_T + 1.0, tip_up=UP_Z))
    for xl in LEG_X:
        for s in (-1, 1):
            for px, py in leg_screw_pts(xl, s):
                cuts.append(csk_hole((px, py, 80.0), DN_Z, SEAT_Z - BOT_Z0 + 1.0, recess=80.0 - SEAT_Z))
    return cut_all(p, cuts).clean()


# ------------------------------------------------------------------ Hinterteil
def _rear_slots():
    """Aussparungen im Hinterteil für die Zungen der Platten.
    Montage: Hinterteil LIFT höher ansetzen, waagrecht heranschieben (obere Zunge in der Tasche, untere
    Zunge läuft unter dem Hinterteil), dann nach unten drücken: obere Zunge steigt in den Schwalbenschwanz
    unter die Decke, untere Zunge in den unten offenen geraden Schlitz."""
    xa = X_REAR_F + 2.0
    xe = X_PLATE_END - DT_LEN - DT_TOL - 0.25
    tt = C_OUT - DT_WALL - DT_TOL                         # Oberkante obere Zunge: z - x = tt
    lo = (X_PLATE_END - DT_LEN) + C_IN - LIFT - 0.5        # tiefster Punkt der abgesenkten oberen Zunge
    pts = [(xa, -_dt_half(xa, DT_TOL)), (xe, -_dt_half(xe, DT_TOL)), (xe, _dt_half(xe, DT_TOL)), (xa, _dt_half(xa, DT_TOL))]
    slot = _prism_xy(pts, lo, 250).intersect(_slab(-1000, C_OUT - DT_WALL, xe - 1, xa + 1))
    hw = _dt_half(X_PLATE_END - DT_LEN, DT_TOL) + 0.5
    pocket = _box(xe, xa, -hw, hw, lo, 250).intersect(_slab(-1000, tt - LIFT + 0.5, xe - 1, xa + 1))
    bw = BT_HW + DT_TOL
    bot = _box(xe, xa, -bw, bw, REAR_Z0 - 30, 250).intersect(_mirror(_slab(C_IN - DT_TOL, 1000, xe - 1, xa + 1)))
    return [slot, pocket, bot]


REAR_A, REAR_B, REAR_K = 58.0, 50.0, 16.0   # Hinterteil: Rundung (halbe Breite / halbe Höhe), Breite des S-Übergangs


def rear_outline(n=90):
    """Umriss des Hinterteils (y, z), geschlossen: oben und unten gerade in Plattenbreite,
    dazwischen mit S-Kurven in die Rundung (weiches Maximum aus Plattenstreifen und Kreis)."""
    rt = rb = 6.0                                        # Eckenradien
    z0, z1 = REAR_Z0 - 0.5, REAR_Z1 + 0.5            # etwas größer: die 45°-Fasen schneiden sauber durch
    zs = np.linspace(z0 + rb, z1 - rt, n)
    circ = REAR_A * np.sqrt(np.clip(1 - ((zs - ZC) / REAR_B) ** 2, 0, None))
    w = -_smin(-np.full_like(zs, PLATE_HW), -circ, REAR_K)
    side = list(zip(w, zs))
    a = np.linspace(0, np.pi / 2, 6)[1:-1]
    top = [(PLATE_HW - rt + rt * math.cos(t), z1 - rt + rt * math.sin(t)) for t in a]
    bot = [(PLATE_HW - rb + rb * math.sin(t), z0 + rb - rb * math.cos(t)) for t in a]
    right = [(0.0, z0)] + bot + side + top + [(0.0, z1)]
    left = [(-y, z) for y, z in right[1:-1][::-1]]
    P = np.array(right + left + right[:1], float)
    # gleichmäßig nach Bogenlänge abtasten (sonst schwingt der Spline auf langen Geraden)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, L[-1], int(L[-1] / 2.5), endpoint=False)
    return [(float(np.interp(u, L, P[:, 0])), float(np.interp(u, L, P[:, 1]))) for u in t]


def hinterteil():
    """Rückplatte: Höhe passend zu den abgeknickten Platten; oben und unten 45°-Fase über die ganze Stärke
    (setzt die Plattenschräge fort)."""
    from .util import spline_face_yz, extrude_x
    r = extrude_x(spline_face_yz(rear_outline()), X_REAR_B, X_REAR_F)
    keep = _slab(-1000, C_OUT, X_REAR_B - 5, X_REAR_F + 5)
    r = r.intersect(keep).intersect(_mirror(keep))
    # Fasen: Rückseite rundum, Vorderseite nur seitlich (oben/unten schließt die Plattenschräge bündig an),
    # Kanten Umriss/Schräge
    fr = lambda n, c: n.x > 0.99
    bk = lambda n, c: n.x < -0.99
    sd = lambda n, c: abs(n.x) < 0.05
    sl = lambda n, c: abs(abs(n.z) - 0.707) < 0.05 and n.x < -0.6
    for pa, pb, d in ((bk, sd, 1.2), (fr, sd, 0.8), (sl, sd, 0.8)):
        try:
            r = r.chamfer(d, None, _edges_between(r, pa, pb))
        except Exception as ex:
            print("   Fase Hinterteil nicht möglich:", ex)
    return cut_all(r, _rear_slots()).clean()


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


def bein_huf(xl, s, vor=None, flach=False):
    from .util import loft_sections
    top, d = leg_axis(xl, s)
    if vor is None:
        vor = LEG_VOR_A if xl > -90 else 0.0          # nur die Vorderbeine nach vorn
    def at(z):
        t = (BOT_Z0 - z) / (BOT_Z0 - GROUND)
        return _at(top, d, z) + np.array([vor * max(t, 0.0) ** LEG_VOR_P, 0.0, 0.0])
    cj = at(JOINT_Z)
    # Bein: waagrechte Kreisschnitte entlang der (vorn gekrümmten) Achse, nach unten dicker
    zs = np.linspace(BOT_Z0, JOINT_Z, 9 if vor else 5)
    rs = np.interp(zs, [JOINT_Z, BOT_Z0], [LEG_R_JOINT, LEG_R_TOP])
    leg = loft_sections([_hcircle(at(z), r) for z, r in zip(zs, rs)])
    leg = cq.Workplane().add(leg).faces("<Z").edges().fillet(2.0).val()           # Rundung am Übergang
    peg = cq.Solid.makeCylinder(PEG_R, PEG_L + 0.01, V(cj[0], cj[1], JOINT_Z - PEG_L), V(0, 0, 1))
    peg = cq.Workplane().add(peg).faces("<Z").edges().chamfer(0.8).val()
    leg = leg.fuse(peg).clean()
    if flach:   # ebener Grund (Hinterbein mit Muttern: Kegelspitze würde in die Tasche ragen; im Druck Brücke Ø4)
        holes = [cq.Solid.makeCylinder(INSERT_D / 2, INSERT_L_STD + 1.01, V(px, py, BOT_Z0 - INSERT_L_STD - 1.0), V(0, 0, 1))
                 for px, py in leg_screw_pts(xl, s)]
    else:
        holes = [_blind_hole((px, py, BOT_Z0), DN_Z, INSERT_D, INSERT_L_STD + 1.0) for px, py in leg_screw_pts(xl, s)]
    leg = cut_all(leg, holes).clean()
    # Huf
    hz = np.linspace(JOINT_Z, GROUND, 5 if vor else 3)
    hr = np.interp(hz, [GROUND, JOINT_Z], [LEG_R_SOLE, LEG_R_JOINT])
    if vor:     # Vorderhuf: nach unten zusätzlich nach vorn (Hufspitze), Hinterkante senkrecht
        # Querschnitte: Ellipsen, Hinterkante senkrecht über der Fuge, Vorderkante nach unten um HUF_VOR_E nach vorn
        c0 = at(JOINT_Z)
        secs = []
        for z, r, u in zip(hz, hr, np.linspace(0.0, 1.0, len(hz))):
            xb, xf = c0[0] - LEG_R_JOINT, c0[0] + LEG_R_JOINT + HUF_VOR_E * u
            cy = at(z)[1]
            secs.append(cq.Wire.makeEllipse((xf - xb) / 2, r, V((xf + xb) / 2, cy, z), V(0, 0, 1), V(1, 0, 0)))
        hoof = loft_sections(secs)
        hoof = cq.Workplane().add(hoof).faces("<Z").edges().fillet(4.0).val()      # Rundung am Boden wie hinten
    else:
        hoof = loft_sections([_hcircle(at(z), r) for z, r in zip(hz, hr)])
        hoof = cq.Workplane().add(hoof).faces("<Z").edges().fillet(4.0).val()     # Rundung am Boden
    # Sackloch mit ebenem Grund (im Druck kurze Brücke Ø12)
    sock = cq.Solid.makeCylinder(PEG_R + TOL_PRESS, PEG_L + 0.5 + 0.01, V(cj[0], cj[1], JOINT_Z - PEG_L - 0.5), V(0, 0, 1))
    hoof = hoof.cut(sock).clean()
    if True:    # alle Hufe wie die finalen Hufe: Rundung R 0,5 oben außen, Fase 0,5 am Steckloch; dazu die Klaue
        tf = [f for f in hoof.Faces() if f.Center().z > JOINT_Z - 0.01 and f.normalAt().z > 0.99][0]
        ed = sorted(tf.Edges(), key=lambda e: e.Length())
        hoof = cq.Workplane().add(hoof).newObject([ed[-1]]).fillet(0.5).val()
        tf = [f for f in hoof.Faces() if f.Center().z > JOINT_Z - 0.01 and f.normalAt().z > 0.99][0]
        ed = sorted(tf.Edges(), key=lambda e: e.Length())
        hoof = cq.Workplane().add(hoof).newObject([ed[0]]).chamfer(0.5).val()
        if vor:
            hoof = klaue(hoof, at(JOINT_Z), at(GROUND)[1])
        else:
            hoof = klaue(hoof, at(JOINT_Z), at(GROUND)[1], KLAUE_R_HINTEN, KLAUE_B_H, KLAUE_T_H)
    return leg, hoof


# Hinterbeine mit Ballast: 3 x 3 Muttern M8 (DIN 934, SW 13, 6,5 hoch) in einer Wabentasche, die der schrägen
# Beinachse folgt (waagrechte Schnitte = gleiche Wabe, Muttern liegen flach).  Von unten eingesetzt; Lage 1 im Huf,
# Lage 2 über der Fuge (in Huf und Bein = Verdrehsicherung), Lage 3 im Bein.  Huf von unten mit einer M3-Senkkopf-
# schraube (M3x25) durch den äußeren Mutternstapel in einen Ruthex in der Taschendecke geschraubt; in den beiden
# anderen Stapeln Stifte Ø4,6 (Bein: von oben bis knapp über die Fuge, Huf: vom Boden bis zur Fuge) als Zapfenrest.
MUT_SW, MUT_H, MUT_N = 13.0, 6.5, 3
MUT_TOL = TOL_SLIDE                         # Spiel seitlich pro Seite
MUT_Z0 = GROUND + 1.5                       # Taschenboden im Huf (1,5 mm Sohle, Senkkopf darin)
MUT_Z1 = MUT_Z0 + MUT_N * MUT_H + 0.3       # Taschendecke im Bein (1 mm unter den Ruthex-Bohrungen von oben)
MUT_TH, MUT_OFF = 74.0, (-0.4, -0.1)      # Drehung der Wabe / Versatz zur Achse (größte Mindestwand)
MUT_SCHRAUBEN = 2                           # Huf mit 2 x M3x25 durch zwei Mutternstapel (Verdrehsicherung)
MUT_FASE, RUTHEX_FASE = 0.5, 0.2               # Fasen an Taschenöffnung / Ruthex-Bohrung (wie gedruckte Teile)
MUT_STIFT_D = 4.6                           # Stift im Mutterloch (Kerndurchmesser M8 = 6,65; Schrägung 1,4 je Mutter)


def mutter_saeulen(xl, s):
    """Mittelpunkte (relativ zur Beinachse) der drei Mutternstapel; [0], [1] = Hufschrauben, [2] = Stift (Montagehilfe)."""
    R = (MUT_SW + 2 * MUT_TOL) / math.sqrt(3)
    off = np.array([MUT_OFF[0], s * MUT_OFF[1]])
    return [(a, off + R * np.array([math.cos(a), math.sin(a)]))
            for a in [s * (math.radians(MUT_TH) + k * 2 * math.pi / 3) for k in range(3)]]


def _schraeg(at, off, z0, z1, wire_fn):
    """Prisma entlang der Beinachse: waagrechte Schnitte gleich, Mittelpunkt folgt at(z) + off."""
    from .util import loft_sections
    ws = [wire_fn(np.array([*(at(z)[:2] + off), z])) for z in (z0, z1)]
    return loft_sections(ws, ruled=True)


def mutter_positionen(xl, s):
    """(Mittelpunkt unten xyz, Drehwinkel) jeder Mutter M8 im Hinterbein (Lage 1..3, je 3 Stapel)."""
    top, d = leg_axis(xl, s)
    out = []
    for L in range(MUT_N):
        z0 = MUT_Z0 + 0.1 * (L + 1) + L * MUT_H
        for a, off in mutter_saeulen(xl, s):
            c = _at(top, d, z0 + MUT_H / 2)[:2] + off
            out.append(((c[0], c[1], z0), a))
    return out


def mutter_m8(pos, a):
    hx = cq.Workplane().polygon(6, MUT_SW / math.cos(math.pi / 6)).extrude(MUT_H).val()
    hx = hx.cut(cq.Solid.makeCylinder(8.0 / 2, MUT_H)).rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(a))
    return hx.translate(V(*pos))


def hinterbein_teile(xl, s):
    """Werkzeugkörper für das Hinterbein mit Ballast (Montagelage)."""
    top, d = leg_axis(xl, s)
    at = lambda z: _at(top, d, z)
    R = (MUT_SW + 2 * MUT_TOL) / math.sqrt(3)
    dl = 0.5 * (at(MUT_H / 2) - at(-MUT_H / 2))[:2]   # Versatz der Achse über eine halbe Mutterhöhe

    def hexp(a, f=0.0):
        """Mutter liegt flach, die Tasche folgt der schrägen Achse: Schnitt = Hülle der Sechsecke um +-dl
        (Hülle einmal lokal berechnet -> gleiche Eckenfolge in allen Schnitten, kein Verdrehen im Loft).
        f > 0: Kanten um f nach außen versetzt (für die Fase an der Öffnung), gleiche Eckenzahl."""
        from scipy.spatial import ConvexHull
        P = np.array([[sg * dl[0] + R * math.cos(a + math.pi + j * math.pi / 3),
                       sg * dl[1] + R * math.sin(a + math.pi + j * math.pi / 3)] for sg in (-1, 1) for j in range(6)])
        P = P[ConvexHull(P).vertices]                  # gegen den Uhrzeigersinn
        if f:
            n = len(P); E = np.roll(P, -1, 0) - P
            N = np.stack([E[:, 1], -E[:, 0]], 1) / np.linalg.norm(E, axis=1)[:, None]   # Außennormalen
            Q = []
            for i in range(n):          # Schnitt der versetzten Kanten i-1 und i
                n0, n1 = N[i - 1], N[i]
                A = np.array([n0, n1]); b = np.array([n0 @ P[i] + f, n1 @ P[i] + f])
                Q.append(np.linalg.solve(A, b))
            P = np.array(Q)
        return P

    def hexw(a, f=0.0):
        P = hexp(a, f)
        return lambda c: cq.Wire.makePolygon([V(c[0] + x, c[1] + y, c[2]) for x, y in P], close=True)

    def fase(a, off, z_open, tiefe):
        """Fase an der Taschenöffnung bei z_open, tiefe > 0: Tasche geht nach oben (Bein), < 0: nach unten (Huf)."""
        from .util import loft_sections
        z1 = z_open + tiefe
        # Huf: Öffnung liegt im Druck auf dem Bett -> Fase etwas schmaler als tief, damit sie trotz der schrägen
        # Taschenwand (12°) nirgends flacher als 45° wird
        f = abs(tiefe) + 0.05 if tiefe > 0 else abs(tiefe) - 0.2
        w0 = hexw(a, f)(np.array([*(at(z_open)[:2] + off), z_open - np.sign(tiefe) * 0.05]))
        w1 = hexw(a)(np.array([*(at(z1)[:2] + off), z1]))
        return loft_sections([w0, w1], ruled=True)

    sae = mutter_saeulen(xl, s)
    stift = lambda off, z0, z1: _schraeg(at, off, z0, z1, lambda c: _hcircle(c, MUT_STIFT_D / 2))
    zm = MUT_Z0 + 1.5 * MUT_H                      # Hufschrauben senkrecht durch die Mitte der Stapel in Lage 2
    sp = [at(zm)[:2] + off for a, off in sae[:MUT_SCHRAUBEN]]
    t = dict(schrauben=sp)
    t["tasche"] = fuse_all([_schraeg(at, off, MUT_Z0, MUT_Z1, hexw(a)) for a, off in sae])
    t["unten"] = cq.Solid.makeBox(200, 200, 50, V(sp[0][0] - 100, sp[0][1] - 100, JOINT_Z - 50))   # alles unter der Fuge (Zapfen)
    t["stifte_bein"] = [cq.Workplane().add(stift(off, JOINT_Z + 0.3, MUT_Z1 + 0.5)).faces("<Z").edges().chamfer(0.6).val()
                        for a, off in sae[MUT_SCHRAUBEN:]]
    t["stifte_huf"] = [stift(off, MUT_Z0 - 0.5, JOINT_Z) for a, off in sae[MUT_SCHRAUBEN:]]
    # je Schraube ein Ruthex kurz (M3x4) in der Taschendecke, ebener Grund (im Druck offen nach oben), Senkung in der Sohle
    t["ruthex"] = [cq.Solid.makeCylinder(INSERT_D / 2, INSERT_L_SHORT + 1.01, V(x, y, MUT_Z1 - 0.01), V(0, 0, 1)) for x, y in sp]
    t["senkkopf"] = [csk_hole((x, y, GROUND), UP_Z, MUT_Z0 - GROUND + 1.0) for x, y in sp]
    # Fasen wie an den gedruckten Teilen: 0,5 an der Taschenöffnung im Huf (im Druck auf dem Bett, wie das Steckloch),
    # 0,2 an den neuen Ruthex-Bohrungen (wie die Ruthex-Bohrungen von oben).  Bein-Öffnung ohne Fase: liegt im Druck
    # oben (kein Elefantenfuß), und die Wand läuft dort in der Rundung R 2 an der Fuge ohnehin dünn aus.
    t["fase_huf"] = [fase(a, off, JOINT_Z, -MUT_FASE) for a, off in sae]
    t["fase_ruthex"] = [cq.Solid.makeCone(INSERT_D / 2 + RUTHEX_FASE + 0.05, INSERT_D / 2 - 0.01, RUTHEX_FASE + 0.06,
                                          V(x, y, MUT_Z1 - 0.05), V(0, 0, 1)) for x, y in sp]
    # Ruthex-Bohrungen der Bodenplattenschrauben: ebener Grund 1 mm über der Taschendecke (Kegelspitze füllen)
    t["boden_ruthex"] = [cq.Solid.makeCylinder(INSERT_D / 2 + 0.3, BOT_Z0 - INSERT_L_STD - 1.0 - (MUT_Z1 - 0.5),
                                               V(px, py, MUT_Z1 - 0.5), V(0, 0, 1)) for px, py in leg_screw_pts(xl, s)]
    return t


def hinterbein_muttern(xl, s):
    leg, hoof = bein_huf(xl, s, flach=True)
    t = hinterbein_teile(xl, s)
    leg = leg.cut(t["unten"]).clean().fuse(*t["boden_ruthex"]).clean().cut(t["tasche"]).clean()
    for st in t["stifte_bein"]:
        leg = leg.fuse(st).clean()
    leg = cut_all(leg, t["ruthex"] + t["fase_ruthex"]).clean()
    hoof = cut_all(hoof.cut(t["tasche"]), t["fase_huf"]).clean()
    for st in t["stifte_huf"]:
        hoof = hoof.fuse(st).clean()
    hoof = cut_all(hoof, t["senkkopf"]).clean()
    return leg, hoof


def klaue(hoof, c0, yc, rad=KLAUE_R, breite=KLAUE_B, tiefe=KLAUE_T):
    """Spalt vorn mittig: waagrechte Kreise entlang der tatsächlichen Hufvorderkante (inkl. Sohlenrundung), unten
    breit/tief, zur Fuge schmal; Kanten gerundet."""
    from .util import loft_sections
    bb = hoof.BoundingBox()
    yc = 0.5 * (bb.ymin + bb.ymax)
    v, f = hoof.tessellate(0.01, 0.1)
    P = np.array([[p.x, p.y, p.z] for p in v])
    import trimesh
    tm = trimesh.Trimesh(P, f)

    def front(z):
        z = min(max(z, GROUND + 0.15), JOINT_Z - 0.15)
        q = tm.section(plane_origin=(0, 0, z), plane_normal=(0, 0, 1)).vertices
        return q[np.abs(q[:, 1] - yc) < 0.5][:, 0].max()

    zs = np.concatenate([[GROUND - 1.0], np.linspace(GROUND + 0.15, JOINT_Z - 0.15, 10), [JOINT_Z + 1.0]])
    secs = []
    for z in zs:
        u = np.clip((JOINT_Z - z) / (JOINT_Z - GROUND), 0.0, 1.0)
        w = np.interp(u, [0, 1], [breite[1], breite[0]])
        t = np.interp(u, [0, 1], [tiefe[1], tiefe[0]])
        secs.append(_hcircle((front(z) + w / 2 - t, yc, z), w / 2))
    cut = loft_sections(secs)
    h = hoof.cut(cut).clean()
    # Spaltkanten = Kanten, die sowohl auf dem Schneidkörper als auch auf der ursprünglichen Hufoberfläche liegen
    # (Lippen an der Front und an der Sohle; die Kante an der Fuge bleibt, dort liegt das Bein auf)
    eds = []
    for e in h.Edges():
        c = e.Center()
        if c.z > JOINT_Z - 0.3:
            continue
        vx = cq.Vertex.makeVertex(c.x, c.y, c.z)
        if vx.distance(cut) < 0.02 and vx.distance(hoof.Shells()[0]) < 0.02 if hoof.Shells() else False:
            eds.append(e)
    try:
        return cq.Workplane().add(h).newObject(eds).fillet(rad).val()
    except Exception as ex:
        print(f"   Klaue: Rundung R {rad} nicht möglich:", ex)
    return h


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
        if i in TILT:
            for s, nm in ((1, "links"), (-1, "rechts")):
                parts[f"ring_{i + 1}_{nm}"] = dict(mesh=ring_mesh(i, s), color="braun", step_tri=12000,
                                                   up=ring_half_up(i, s),
                                                   desc=f"Ring {i + 1} {nm}e Hälfte, Ø{2 * RING_R[i]:.0f}, "
                                                        f"{abs(TILT[i]):g}° schräg, außen Fell, flach gedruckt")
        else:
            parts[f"ring_{i + 1}"] = dict(mesh=ring_mesh(i), color="braun", up=DN_X, step_tri=24000,
                                          desc=f"Ring {i + 1}, Ø{2 * RING_R[i]:.0f}, außen Fell, flach gedruckt")
    parts["deckplatte"] = dict(shape=deckplatte(), color="braun", up=DN_Z,
                               desc="Deckplatte, halb in den Ringen versenkt; Lasche an den Kopf, Schwalbenschwanz hinten")
    parts["bodenplatte"] = dict(shape=bodenplatte(), color="braun", up=UP_Z,
                                desc="Bodenplatte, halb in den Ringen versenkt, mit 4 Hüften für die Beine, Lasche an den Kopf, Schwalbenschwanz hinten")
    parts["hinterteil"] = dict(shape=hinterteil(), color="braun", up=UP_X,
                               desc="Hinterteil, auf die Schwalbenschwänze gesteckt (Wolle einlegen)")
    k = 0
    for xl in LEG_X:
        for s in (1, -1):
            k += 1
            leg, hoof = bein_huf(xl, s)
            parts[f"bein_{k}"] = dict(shape=leg, color="braun", up=DN_Z, desc="Bein (Oberteil), Zapfen unten")
            if xl > -90:
                parts[f"huf_{k}"] = dict(shape=hoof, color="schwarz", up=DN_Z,
                                         desc="Vorderhuf mit Hufspitze nach vorn, auf den Zapfen gepresst")
                parts[f"bein_{k}"]["desc"] = "Vorderbein, unten weich nach vorn gezogen (Kippsicherheit), Zapfen unten"
            else:
                leg, hoof = hinterbein_muttern(xl, s)
                parts[f"bein_{k}"] = dict(shape=leg, color="braun", up=DN_Z,
                                          desc="Hinterbein mit Ballast: Wabentasche von unten für 9 Muttern M8 (DIN 934, je 3 in "
                                               "3 Lagen, der Beinachse folgend), Stift Ø4,6 im dritten Stapel als Montagehilfe, "
                                               "2 Ruthex M3x4 in der Taschendecke für die Hufschrauben")
                parts[f"huf_{k}"] = dict(shape=hoof, color="schwarz", up=DN_Z,
                                         desc="Hinterhuf mit Ballasttasche (unterste Mutternlage + halbe zweite), Stützstift, "
                                              "von unten mit 2 x M3x25 Senkkopf ans Bein geschraubt (verdrehsicher)")
    return parts
