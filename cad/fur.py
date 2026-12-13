"""Fell des Kopfes nach Referenzbild (große Kuh): dicke, S-förmig gewellte Bandsträhnen.
Gruppen: Stirnschopf in 3 Lagen (vom Scheitel nach vorne über die Stirn, Spitzen knapp über den
Augen), kurzes Gesichtshaar (flache Rillen zwischen Schopf und Maul), Wangensträhnen neben dem Maul,
Seitensträhnen (unten ausgestellt), Bart unter dem Maul (Mitte frei für den Fadenschlitz),
Scheitelwirbel.  Wegpunkte: (z, phi, lift, breite, dicke) auf dem Kern (headcore)."""
import math
import numpy as np

from .headcore import core_pt, core_normal, phi_for_y, XC, CORE_Z1, HEAD_Z0
from .ribbon import ribbon


def lock_from_wps(wps, grooves=None):
    P, N, W, T, Bk = [], [], [], [], []
    for z, phi, lift, w, t in wps:
        Bk.append(max(lift + 1.8, 0.6))
        n = core_normal(z, phi)
        P.append(core_pt(z, phi) + n * lift)
        N.append(n)
        W.append(w)
        T.append(t)
    if grooves is None:
        grooves = 2 if max(W) >= 14 else 1
    return ribbon(P, N, W, T, grooves=grooves, gdepth=0.36, expo=0.8, back=Bk)


def _wave(rng, n, amp):
    ph = rng.uniform(0, 2 * math.pi)
    return [amp * math.sin(ph + i * 1.25) for i in range(n)]


def fringe_lock(s, p0, pt, zt, curl, L, rng, wide=1.0):
    w = _wave(rng, 4, 9.0)
    j = rng.uniform(-1.5, 1.5)
    return lock_from_wps([
        (CORE_Z1 - 1.5, s * p0 * 0.5, -1.0, 8 * wide, 3.5),
        (226, s * (p0 + 1), 0.45 * L, 15 * wide, 6.0),
        (214, s * (p0 + 0.2 * (pt - p0)) + w[0], 0.85 * L, 20 * wide, 8.0),
        (200, s * (p0 + 0.5 * (pt - p0)) + w[1], L, 21 * wide, 8.5),
        (zt + 15, s * (p0 + 0.8 * (pt - p0)) + w[2] + j, 0.95 * L, 19 * wide, 8.0),
        (zt + 6, s * (pt + 0.4 * curl) + j, 0.85 * L, 12 * wide, 6.0),
        (zt, s * (pt + 1.6 * curl) + j, 0.25 * L, 2.6, 2.0),
    ])


def fringe(rng):
    out = []
    lay_a = [(48, 78, 188, 6, 5.0), (60, 92, 192, 5, 4.5), (74, 108, 194, 5, 4.0), (90, 124, 196, 4, 3.5),
             (108, 140, 198, 4, 3.0)]
    lay_b = [(8, 14, 184, 3, 7.5), (17, 30, 182, 5, 7.0), (28, 45, 184, 5, 4.5), (40, 64, 174, 6, 4.5)]
    lay_c = [(3, 7, 176, -5, 11.0), (12, 22, 175, 4, 10.0), (22, 36, 183, 5, 5.0), (33, 62, 168, 6, 5.5)]
    for s in (1, -1):
        for lst in (lay_a, lay_b, lay_c):
            for p0, pt, zt, c, L in lst:
                out.append(fringe_lock(s, p0, pt, zt + rng.uniform(-1.5, 1.5), c, L, rng))
    return out


def crown(rng):
    """Kleine aufstehende Locken oben auf dem Kopf (wie im Bild), steigend -> druckbar."""
    out = []
    for k, (phi, z0, dirn) in enumerate(((-20, 226, -1), (8, 229, 1), (35, 224, 1), (-48, 220, -1),
                                         (60, 217, 1), (150, 224, 1), (-150, 224, -1))):
        p0 = core_pt(z0, phi)
        n0 = core_normal(z0, phi)
        side = np.array([-math.sin(math.radians(phi)), math.cos(math.radians(phi)), 0.0]) * dirn
        P = [p0 - n0 * 2.0, p0 + n0 * 3.0 + [0, 0, 3.5], p0 + n0 * 6.5 + [0, 0, 7.5] + side * 2.5,
             p0 + n0 * 8.0 + [0, 0, 9.5] + side * 6.0, p0 + n0 * 7.5 + [0, 0, 9.0] + side * 9.0]
        N = [n0, n0, unit_(n0 + [0, 0, 0.5]), unit_(side + [0, 0, 1.0]), side]
        out.append(ribbon(P, N, [8, 12, 11, 7, 2.2], [4.5, 6.0, 5.5, 4.0, 1.6], grooves=1, gdepth=0.3, expo=0.8))
    return out


def unit_(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def face_hair(rng):
    """Kurzes Gesichtshaar: flache Rillen von der Stirn über die Augenpartie zum Maul."""
    out = []
    for p in np.arange(-30, 31, 6.0):
        if 33 <= abs(p) <= 60:
            continue
        z0 = 178 - 0.08 * abs(p) ** 1.3
        out.append(lock_from_wps([(z0, p, -0.6, 3, 1.4), (z0 - 8, p * 1.08, 0.2, 6.5, 1.8),
                                  (z0 - 18, p * 1.18, 0.2, 6.5, 1.8), (150, p * 1.3, -0.6, 2.5, 1.2)], grooves=1))
    for s in (1, -1):                         # Bogen unter und neben den Augen
        for k, (a0, a1, z0, z1) in enumerate(((36, 52, 157, 154), (52, 62, 172, 152), (56, 66, 178, 150))):
            out.append(lock_from_wps([(z0, s * a0, -0.6, 3, 1.4), ((z0 + z1) / 2, s * (a0 + a1) / 2, 0.3, 6.5, 2.0),
                                      (z1, s * a1, -0.6, 2.5, 1.2)], grooves=1))
    return out


def cheek_locks(rng):
    out = []
    lst = [(46, 50, 120, -6, 5.5), (56, 56, 114, -6, 6.0), (66, 60, 108, -4, 6.5), (76, 66, 104, -2, 6.5)]
    for s in (1, -1):
        for k, (p0, pt, zt, c, L) in enumerate(lst):
            w = _wave(rng, 4, 2.5)
            zt += rng.uniform(-3, 3)
            out.append(lock_from_wps([
                (186, s * (p0 - 4), -1.0, 9, 4),
                (174, s * (p0 - 1) + w[0], 0.6 * L, 17, 6.5),
                (156, s * (p0 + 0.3 * (pt - p0)) + w[1], L, 20, 7.5),
                (138, s * (p0 + 0.7 * (pt - p0)) + w[2], L, 20, 7.5),
                (zt + 10, s * pt + w[3], L * 0.95, 13, 5.5),
                (zt, s * (pt + c), L * 0.3, 2.6, 2.0),
            ]))
    return out


def side_locks(rng):
    out = []
    for s in (1, -1):
        for k, ph in enumerate((86, 97, 108, 120, 133)):
            zt = 98 + 7 * (k % 3) + rng.uniform(-3, 3)
            w = _wave(rng, 6, 5.0)
            out.append(lock_from_wps([
                (216, s * ph, -1.0, 10, 4),
                (204, s * (ph + 2) + w[0], 3.0, 18, 6.5),
                (184, s * (ph + 3) + w[1], 4.5, 22, 7.5),
                (160, s * (ph + 2) + w[2], 5.0, 22, 7.5),
                (136, s * (ph + 4) + w[3], 7.0, 22, 8.0),
                (zt + 12, s * (ph + 6) + w[4], 9.0, 14, 6.0),
                (zt, s * (ph + 9), 3.0, 2.6, 2.0),
            ]))
    return out


BEARD_GAP = 2.0     # halbe Breite der Lücke in der Bartmitte (Fadenschlitz)


def beard(rng):
    out = []
    for s in (1, -1):
        for layer, ys, lift in ((1, (12.5, 27, 41, 55), 5.0), (2, (20, 34, 48), 2.6)):
            for i, y0 in enumerate(ys):
                w = _wave(rng, 6, 2.2)
                zt = 46 + 0.32 * y0 + (i % 2) * 4 + rng.uniform(0, 3) + (5 if layer == 2 else 0)
                pts = []
                prof = ((116, 0, -1.0, 10, 4), (104, w[0], lift * 0.7, 18, 6.5), (88, w[1], lift, 21, 7.5),
                        (72, w[2], lift * 1.15, 20, 7.5), (zt + 11, w[3], lift * 1.25, 13, 5.5),
                        (zt, w[4], lift * 0.45, 2.6, 2.0))
                for z, dy, lf, wd, th in prof:
                    conv = 1.0 - 0.18 * (116 - z) / 70.0          # nach unten zur Mitte zusammenlaufend
                    yy = y0 * conv + dy
                    if layer == 1 and i == 0:
                        yy = max(yy, 9.0 + BEARD_GAP)
                    pts.append((z, phi_for_y(z, s * yy), lf, wd, th))
                out.append(lock_from_wps(pts))
    return out


def all_fur(seed=11):
    rng = np.random.default_rng(seed)
    return (crown(rng) + fringe(rng) + face_hair(rng) + cheek_locks(rng) + side_locks(rng) + beard(rng))
