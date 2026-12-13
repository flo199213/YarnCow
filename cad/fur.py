"""Fellsträhnen für den Kopf als Relief auf dem Kern.

Druckregeln (Kopf wird aufrecht gedruckt):
* Strähnen, die steil (< 45° zur Senkrechten) verlaufen, dürfen frei abstehen.
* Flach verlaufende Strähnen liegen mit der Mitte auf/unter der Oberfläche (halb eingebettet).
* Jede nach unten zeigende Spitze taucht langsam (Länge >= 1,5 x Dicke) in den Kern oder in
  eine darunterliegende Strähne ein - keine freien Spitzen in der Luft.
"""
import math
import numpy as np
from scipy.interpolate import PchipInterpolator

from .util import strand, unit


def _interp(wp, n):
    wp = np.array(wp, float)
    # Parameter: kumulierte Weglänge in (z, phi*0.8) als grobe Näherung
    d = np.sqrt(np.diff(wp[:, 0]) ** 2 + (np.diff(wp[:, 1]) * 0.8) ** 2) + 1e-3
    t = np.concatenate([[0], np.cumsum(d)])
    tt = np.linspace(0, t[-1], n)
    return np.stack([PchipInterpolator(t, wp[:, k])(tt) for k in range(wp.shape[1])], axis=1)


def make_strand(core_pt, core_normal, wp, n=10):
    """wp: Liste (z, phi, lift, breite, dicke). lift = Abstand Strähnenmitte über Kernoberfläche."""
    s = _interp(wp, n)
    pts, sides = [], []
    for z, phi, lift, w, th in s:
        nrm = core_normal(z, phi)
        pts.append(core_pt(z, phi) + nrm * lift)
    pts = np.array(pts)
    for i in range(n):
        z, phi = s[i, 0], s[i, 1]
        nrm = core_normal(z, phi)
        t = unit(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        sd = np.cross(nrm, t)
        sides.append(unit(sd))
    return strand(pts, s[:, 3], s[:, 4], sides)


def fur_waypoints(seed=7):
    rng = np.random.default_rng(seed)
    groups = {}

    # ---------------- Pony (Stirn) -------------------------------------------------
    fr = []
    ends = [-46, -35, -24, -13, -3, 7, 17, 28, 39, 48]
    for i, pe in enumerate(ends):
        u = abs(pe) / 48.0
        zt = 143.0 + 9.0 * u ** 1.4 + rng.uniform(-1.5, 1.5)
        curl = (9.0 if pe >= 0 else -9.0) * (0.35 + 0.65 * u) + rng.uniform(-3, 3)
        wav = rng.uniform(-5, 5)
        fr.append([
            (202.5, 0.20 * pe, -2.0, 10, 5),
            (198.0, 0.40 * pe + wav * 0.3, -0.5, 18, 8),
            (189.0, 0.70 * pe + wav, 1.0, 22, 10),
            (176.0, 0.92 * pe + wav * 0.5, 3.0, 23, 11),
            (zt + 15, pe + curl * 0.6, 3.6, 20, 10.5),
            (zt + 7, pe + curl * 0.95, 2.6, 13, 8),
            (zt + 1, pe + curl * 1.05, 0.0, 7, 5),
            (zt - 9, pe + curl * 1.1, -4.0, 2, 2),
        ])
    # zweite, kürzere Lage obenauf (Tiefe)
    for pe in (-40, -18, 4, 24, 44):
        curl = (7.0 if pe >= 0 else -7.0)
        zt = 160 + rng.uniform(-3, 3)
        fr.append([
            (201.0, 0.25 * pe, -1.0, 10, 5),
            (194.0, 0.55 * pe, 3.0, 17, 8),
            (182.0, 0.85 * pe + curl * 0.3, 6.0, 18, 9),
            (zt + 9, pe + curl * 0.7, 6.5, 14, 8),
            (zt + 2, pe + curl * 0.95, 4.0, 8, 5.5),
            (zt - 10, pe + curl * 1.05, -1.0, 2.5, 2.5),
        ])
    groups["pony"] = fr

    # ---------------- Scheitel / Seiten oben ------------------------------------------
    cr = []
    for side in (-1, 1):
        for pe in np.linspace(58, 176, 9):
            j = rng.uniform(-4, 4)
            pe2 = side * (pe + j)
            cr.append([
                (203.0, side * 8 + 0.15 * pe2, -1.5, 9, 4),
                (198.0, 0.45 * pe2, -0.8, 15, 7),
                (190.0, 0.75 * pe2, -0.2, 18, 8),
                (178.0, 0.95 * pe2, 0.6, 17, 8),
                (166.0, pe2 + side * 3, 0.4, 13, 7),
                (158.0, pe2 + side * 5, -1.2, 7, 4),
                (149.0, pe2 + side * 6, -3.5, 2, 2),
            ])
    groups["scheitel"] = cr

    # ---------------- Schläfen / Seiten -------------------------------------------------
    sd = []
    for side in (-1, 1):
        for pe in np.linspace(66, 160, 8):
            j = rng.uniform(-3, 3)
            p = side * (pe + j)
            z0 = 182 + rng.uniform(-3, 2)
            zt = 116 + rng.uniform(-4, 4)
            fl = side * rng.uniform(2, 7)
            sd.append([
                (z0, p, -2.0, 8, 4),
                (z0 - 8, p + fl * 0.2, 0.5, 15, 7.5),
                (z0 - 24, p + fl * 0.5, 2.0, 17, 8.5),
                ((z0 + zt) / 2 - 4, p + fl * 0.8, 2.6, 16, 8.5),
                (zt + 12, p + fl, 2.0, 12, 7),
                (zt + 4, p + fl * 1.1, 0.0, 7, 4.5),
                (zt - 8, p + fl * 1.15, -3.5, 2, 2),
            ])
    groups["seiten"] = sd

    # ---------------- Wangen (rund um das Maul) -----------------------------------------
    ck = []
    for side in (-1, 1):
        for pe in np.linspace(44, 92, 6):
            j = rng.uniform(-2, 2)
            p = side * (pe + j)
            z0 = 160 + rng.uniform(-3, 3)
            zt = 99 + rng.uniform(-3, 3)
            fl = side * rng.uniform(4, 9)
            ck.append([
                (z0, p, -2.0, 8, 4),
                (z0 - 8, p + fl * 0.1, 0.8, 14, 7),
                (z0 - 25, p + fl * 0.4, 2.6, 18, 9),
                (122, p + fl * 0.75, 3.4, 18, 9.5),
                (zt + 14, p + fl, 2.6, 13, 8),
                (zt + 5, p + fl * 1.05, 0.2, 7, 5),
                (zt - 9, p + fl * 1.1, -3.5, 2, 2),
            ])
    groups["wangen"] = ck

    # ---------------- Bart / untere Reihe (bis aufs Druckbett) ---------------------------
    # Zwei Strähnen flankieren den Fadenschlitz (y = slit_y), damit er in der Fuge liegt.
    bd = []
    from .head import phi_for_y, MOUTH_Y
    def bwp(p_of_z, z0, wv):
        return [
            (z0, p_of_z(z0), -1.5, 9, 4),
            (z0 - 8, p_of_z(z0 - 8) + wv * 0.3, 1.0, 15, 7),
            (78, p_of_z(78) + wv, 1.8, 15, 7.5),
            (62, p_of_z(62) + wv * 0.6, 1.6, 12, 6.5),
            (51, p_of_z(51) + wv * 0.4, 1.4, 9.5, 5.5),
            (46, p_of_z(46) + wv * 0.3, 1.4, 9, 5.2),
        ]
    for dy in (-8.2, 8.2):
        yy = MOUTH_Y + dy
        bd.append(bwp(lambda z, yy=yy: phi_for_y(z, yy), 100.0, 0.0))
    p_slit = phi_for_y(80, MOUTH_Y)
    for pe in list(np.arange(p_slit - 21.0, -125, -12.5)) + list(np.arange(p_slit + 21.0, 125, 12.5)):
        u = abs(pe) / 118.0
        z0 = 104 - 6 * u + rng.uniform(-3, 3)
        wv = rng.uniform(-4, 4)
        bd.append(bwp(lambda z, pe=pe: pe, z0, wv))
    groups["bart"] = bd

    return groups


def tuft_strands(core_pt, core_normal):
    """Kurze, nach oben zeigende Locken auf dem Scheitel (Spitzen oben = druckbar)."""
    out = []
    for pe, h, lean in ((-30, 10, -0.35), (-10, 13, -0.1), (11, 12, 0.15), (31, 9, 0.35)):
        z0 = 195.0
        p0 = core_pt(z0, pe)
        n = core_normal(z0, pe)
        d = unit(np.array([0.25, lean, 1.0]) + 0.3 * n)
        side = unit(np.cross(d, np.array([1.0, 0, 0])) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0]))
        pts = [p0 - n * 4.0, p0 + d * 3.0, p0 + d * (h * 0.55) + n * 1.5, p0 + d * h + n * 2.5,
               p0 + d * (h + 4) + n * 3.5]
        out.append(strand(pts, [10, 12, 9, 5, 1.0], [6, 7, 6, 3.5, 1.0], side))
    return out


def ear_strands(s):
    """Ohr (s=+1 links, -1 rechts): Blatt nach außen, darunter ein buschiger Haarschopf, der
    schräg (< 40°) in die Wange übergeht und das Ohr stützt."""
    out = []
    ear = np.array([(190, 60, 168), (191.5, 74, 168.5), (192.5, 87, 166.5), (192.0, 98, 162.0)], float)
    ear[:, 1] *= s
    w = [21, 24, 19, 6]
    t = [10, 9, 8, 4]
    out.append(strand(ear, w, t, (0, 0, 1)))
    from scipy.interpolate import CubicSpline
    tt = np.linspace(0, 1, len(ear))
    cs = CubicSpline(tt, ear)
    cw = CubicSpline(tt, w)
    # Fransen unter dem Ohr: beginnen im Ohrblatt (keine sichtbaren Enden), schlanker als das Blatt,
    # hängen mit <= 30° nach innen und tauchen in das Wangenfell (y ~ 77) ein.
    for k, u in enumerate((0.12, 0.33, 0.53, 0.72, 0.9)):
        p = cs(u)
        top = p - np.array([0, 0, 2.0])
        yend = s * (76.5 + 0.3 * k)
        zend = top[2] - 28 - 3.0 * k
        dx = 1.2 if k % 2 else -1.2
        end = np.array([p[0] + dx, yend, zend])
        d = end - top
        mid = top + 0.5 * d + np.array([dx * 0.5, 0, 0])
        pts = [top - 0.06 * d, top, mid, top + 0.85 * d, end]
        out.append(strand(pts, [6, 9.5, 9.5, 6, 2.0], [5, 8.5, 8, 5, 2.0], (1, 0, 0)))
    return out
