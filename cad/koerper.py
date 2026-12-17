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
LIFT = PLATE_T + 1.5                        # so viel höher ansetzen (Bodenzunge frei)
REAR_TOP = TOP_Z1 + 4.0                     # Decke über dem oberen Schlitz
REAR_R = 67.0

# Beine
GROUND = -10.0                               # Beinteil (Bein + Huf) 29 mm, sichtbares Bein wie bisher
LEG_Y = 52.0
LEG_SPLAY_Y, LEG_SPLAY_X = 12.0, 3.0        # Grad nach außen / nach vorn bzw. hinten
LEG_R_TOP, LEG_R_JOINT, LEG_R_SOLE = 17.0, 18.6, 19.6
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
    hw = PLATE_HW + NOTCH_TOL
    cuts = [_box(x0 - 40, x1 + 40, -hw, hw, TOP_MID - LAP_Z, 300), _box(x0 - 40, x1 + 40, -hw, hw, -300, BOT_MID + LAP_Z)]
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
    return [_box(xb, c + RING_W / 2, y0, y1, zb0, zb1), _box(xb - LUG_L, xb + 0.5, y0, y1, BOT_Z1, zb1),
            _box(xb, c + RING_W / 2, y0, y1, zt0, zt1), _box(xb - LUG_L, xb + 0.5, y0, y1, zt0, TOP_Z0)]


def _lug_holes(i, s):
    """Senkbohrungen in den Laschen (ungedreht), Schraube von innen zur Platte."""
    xh = RING_C[i] - RING_W / 2 - LUG_HX
    yh = s * 0.5 * (LUG_U0 + LUG_U1)
    return [csk_hole((xh, yh, BOT_Z1 + LUG_T), DN_Z, LUG_T + 1.0, tip_up=DN_X),
            csk_hole((xh, yh, TOP_Z0 - LUG_T), UP_Z, LUG_T + 1.0, tip_up=DN_X)]


def lug_screw_pts(i):
    """(x, y) der Ringschrauben in Montagelage (je Seite eine, oben und unten gleich)."""
    xh = RING_C[i] - RING_W / 2 - LUG_HX
    return [tuple(tilt_xy(i, s, xh, s * 0.5 * (LUG_U0 + LUG_U1))) for s in (-1, 1)]


def lug_clear(i):
    """Freiraum für die unteren Laschen in Montagelage (für die Hüften der Bodenplatte)."""
    out = []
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


def _lap_notch(i, top):
    """Kerbe für Ring i in der Platte (Überblattung): Ringband + Spiel, halbe Plattenstärke tief."""
    env = ring_envelope(i, LAP_TOL)
    if top:
        return [env.intersect(_box(-300, 300, -300, 300, -300, TOP_MID))]
    # unten: auch außerhalb der Platte alles im Hüllkörper frei (Hüften laufen unter die Ringe)
    keep = _box(-300, 300, -PLATE_HW, PLATE_HW, -300, BOT_MID)
    return [env.cut(keep)] + lug_clear(i)


def deckplatte():
    """Deckplatte: halb in den Ringen versenkt (Kerben unten), Lasche an den Kopf, oben ohne Schrauben."""
    p = _plate(TOP_Z0, TOP_Z1, TOP_FLANGE, ">Z", 1.2)
    holes = []
    for i in range(5):
        holes += _lap_notch(i, True)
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
    p = _plate(BOT_Z0, BOT_Z1, BOT_FLANGE, "<Z", 0.8)
    hips = [_hip(xl, s) for xl in LEG_X for s in (-1, 1)]
    p = fuse_all([p] + hips)
    cuts = []
    for i in range(5):
        cuts += _lap_notch(i, False)
        cuts += [_blind_hole((x, y, BOT_Z1), DN_Z, INSERT_D, INSERT_L_SHORT + 1.0) for x, y in lug_screw_pts(i)]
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


REAR_A, REAR_B, REAR_K = 58.0, 50.0, 16.0   # Hinterteil: Rundung (halbe Breite / halbe Höhe), Breite des S-Übergangs


def rear_outline(n=90):
    """Umriss des Hinterteils (y, z), geschlossen: oben und unten gerade in Plattenbreite,
    dazwischen mit S-Kurven in die Rundung (weiches Maximum aus Plattenstreifen und Kreis)."""
    rt, rb = 6.0, 2.5                                    # Eckenradien oben / unten
    zs = np.linspace(BOT_Z0 + rb, REAR_TOP - rt, n)
    circ = REAR_A * np.sqrt(np.clip(1 - ((zs - ZC) / REAR_B) ** 2, 0, None))
    w = -_smin(-np.full_like(zs, PLATE_HW), -circ, REAR_K)
    side = list(zip(w, zs))
    a = np.linspace(0, np.pi / 2, 6)[1:-1]
    top = [(PLATE_HW - rt + rt * math.cos(t), REAR_TOP - rt + rt * math.sin(t)) for t in a]
    bot = [(PLATE_HW - rb + rb * math.sin(t), BOT_Z0 + rb - rb * math.cos(t)) for t in a]
    right = [(0.0, BOT_Z0)] + bot + side + top + [(0.0, REAR_TOP)]
    left = [(-y, z) for y, z in right[1:-1][::-1]]
    P = np.array(right + left + right[:1], float)
    # gleichmäßig nach Bogenlänge abtasten (sonst schwingt der Spline auf langen Geraden)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, L[-1], int(L[-1] / 2.5), endpoint=False)
    return [(float(np.interp(u, L, P[:, 0])), float(np.interp(u, L, P[:, 1]))) for u in t]


def hinterteil():
    from .util import spline_face_yz, extrude_x
    pts = rear_outline()
    r = extrude_x(spline_face_yz(pts), X_REAR_B, X_REAR_F)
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
        if i in TILT:
            for s, nm in ((1, "links"), (-1, "rechts")):
                parts[f"ring_{i + 1}_{nm}"] = dict(mesh=ring_mesh(i, s), color="holz", step_tri=12000,
                                                   up=ring_half_up(i, s),
                                                   desc=f"Ring {i + 1} {nm}e Hälfte, Ø{2 * RING_R[i]:.0f}, "
                                                        f"{abs(TILT[i]):g}° schräg, außen Fell, flach gedruckt")
        else:
            parts[f"ring_{i + 1}"] = dict(mesh=ring_mesh(i), color="holz", up=DN_X, step_tri=24000,
                                          desc=f"Ring {i + 1}, Ø{2 * RING_R[i]:.0f}, außen Fell, flach gedruckt")
    parts["deckplatte"] = dict(shape=deckplatte(), color="holz", up=DN_Z,
                               desc="Deckplatte, halb in den Ringen versenkt; Lasche an den Kopf, Schwalbenschwanz hinten")
    parts["bodenplatte"] = dict(shape=bodenplatte(), color="holz", up=UP_Z,
                                desc="Bodenplatte, halb in den Ringen versenkt, mit 4 Hüften für die Beine, Lasche an den Kopf, Schwalbenschwanz hinten")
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
