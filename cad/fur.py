"""Fell des Kopfes nach Referenzbild (große Kuh): geschnitzt wirkende Haarsträhnen.

Jede Strähne (hair) ist ein schmales Band mit mehreren feinen Rillen, S-förmigem Schwung,
Volumen in der Mitte und spitz auslaufendem, leicht abstehendem Ende.  Gruppen:
- Stirnschopf mit Mittelscheitel: drei Lagen, die vom Scheitel nach außen und unten fallen,
  die vorderen Spitzen hängen bis an die Augen (zwischen den Augen tiefer)
- kurzes Gesichtshaar zwischen Schopf und Maul, Scheitelwirbel
- Wangensträhnen neben dem Maul und lange Seitensträhnen, die das Gesicht einrahmen und unten
  nach außen ausschwingen
- welliger Bart unter dem Maul (Mitte frei für den Fadenschlitz)
Koordinaten: (z, phi) auf dem Kern (headcore), phi = 0 vorne, + = linke Kopfseite."""
import math
import numpy as np
from scipy.interpolate import PchipInterpolator

from .headcore import core_pt, core_normal, phi_for_y, CORE_Z1
from .ribbon import ribbon


def _sm(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def unit_(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def hair(ctrl, W, T, lift, rng, tip_lift=0.0, wave=0.0, n=18, sink=1.2, y_mode=False, pointed=0.9):
    """ctrl: [(z, phi)] (y_mode: [(z, y)]) Stützpunkte der Mittellinie auf dem Kern.
    W/T: Breite/Dicke in der Mitte, lift: Abstand der Strähne vom Kern (Volumen),
    tip_lift: Abheben der Spitze, wave: seitlicher S-Schwung (Grad bzw. mm)."""
    c = np.asarray(ctrl, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    d /= d[-1]
    t = np.linspace(0, 1, n)
    zs = PchipInterpolator(d, c[:, 0])(t)
    qs = PchipInterpolator(d, c[:, 1])(t)
    ph = rng.uniform(0, 2 * math.pi)
    qs = qs + wave * np.sin(2 * math.pi * 1.1 * t + ph) * np.sin(math.pi * t) ** 0.7
    lf = (-sink * (1 - _sm(t / 0.12)) + lift * _sm(t / 0.28) * (1 - 0.5 * _sm((t - 0.72) / 0.28))
          + tip_lift * _sm((t - 0.55) / 0.45))
    w = W * (0.6 + 0.4 * _sm(t / 0.2)) * (1 - pointed * _sm((t - 0.5) / 0.5) ** 1.2) + 0.7
    th = T * (0.75 + 0.25 * _sm(t / 0.2)) * (1 - 0.6 * _sm((t - 0.6) / 0.4)) + 0.9
    P, N, Bk = [], [], []
    for z, q, l in zip(zs, qs, lf):
        phi = phi_for_y(z, q) if y_mode else q
        nn = core_normal(z, phi)
        P.append(core_pt(z, phi) + nn * l)
        N.append(nn)
        Bk.append(max(l + 1.8, 0.6))
    g = 3 if W >= 12 else 2
    return ribbon(P, N, w, th, grooves=g, gdepth=0.45, gspan=0.52, gwidth=0.11, k=22, expo=0.7,
                  back=Bk, step=1.9)


# ------------------------------------------------------------------ Stirnschopf
PART = 3.0     # Scheitel leicht zur rechten Kopfseite versetzt (wie im Bild)

# (p0, z0, pe, ze, curl, lift, W): Start am Scheitel, Ende (Spitze) seitlich unten
FRINGE_BACK = [(4, 232, 74, 186, 10, 6, 16), (8, 231, 92, 190, 10, 5.5, 16), (12, 229, 108, 186, 8, 5, 15),
               (16, 227, 122, 190, 6, 4.5, 15)]
FRINGE_MID = [(2, 231, 40, 176, 12, 10, 15), (5, 230, 58, 179, 12, 9.5, 15), (8, 229, 74, 177, 10, 9, 14),
              (11, 228, 88, 174, 8, 8, 14)]
FRINGE_FRONT = [(0.5, 229, 20, 166, 10, 14, 14), (2, 228, 34, 171, 12, 13.5, 14), (4, 227, 50, 174, 12, 13, 14),
                (6, 226, 64, 176, 12, 12, 14)]

def fringe(rng):
    out = []
    for s in (1, -1):
        for lst, sink in ((FRINGE_BACK, 1.2), (FRINGE_MID, 0.6), (FRINGE_FRONT, 0.2)):
            for p0, z0, pe, ze, curl, lift, W in lst:
                dp = pe - p0
                p0s, j = PART + s * p0, rng.uniform(-2, 2)
                ze = ze + rng.uniform(-2, 2)
                ctrl = [(z0, p0s), (z0 - 4, PART + s * (p0 + 0.25 * dp)),
                        (0.5 * (z0 + ze) + 10, PART + s * (p0 + 0.75 * dp) + j),
                        (ze + 13, PART + s * (pe - 0.02 * dp)), (ze, PART + s * (pe + curl))]
                out.append(hair(ctrl, W, 8.0, lift, rng, tip_lift=2.5, wave=4.0, sink=sink))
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
        out.append(ribbon(P, N, [8, 11, 10, 6, 1.6], [4.5, 6.0, 5.5, 4.0, 1.4], grooves=2, gdepth=0.4,
                          gspan=0.5, gwidth=0.1, k=24, expo=0.7))
    return out


def face_hair(rng):
    """Kurzes Gesichtshaar: feine Rillen von der Stirn über die Augenpartie zum Maul."""
    out = []
    for p in np.arange(-30, 31, 5.0):
        if 33 <= abs(p) <= 60:
            continue
        z0 = 176 - 0.08 * abs(p) ** 1.3
        out.append(hair([(z0, p), (z0 - 12, p * 1.1), (150, p * 1.3)], 5.0, 1.6, 0.3, rng,
                        sink=0.6, pointed=0.6))
    for s in (1, -1):                         # Bogen unter und neben den Augen
        for a0, a1, z0, z1 in ((36, 52, 157, 153), (52, 62, 172, 152), (56, 66, 178, 150)):
            out.append(hair([(z0, s * a0), ((z0 + z1) / 2, s * (a0 + a1) / 2), (z1, s * a1)], 5.5, 1.8, 0.3,
                            rng, sink=0.6, pointed=0.6))
    return out


# ------------------------------------------------------------------ Wangen / Seiten
def cheek_locks(rng):
    out = []
    for s in (1, -1):
        for p0, z0, pe, ze, lift in ((47, 168, 58, 114, 5.5), (54, 172, 64, 108, 6.0), (61, 176, 70, 104, 6.5)):
            ze += rng.uniform(-3, 3)
            ctrl = [(z0, s * p0), (z0 - 18, s * (p0 + 2)), (0.5 * (z0 + ze), s * (0.5 * (p0 + pe) - 1)),
                    (ze + 14, s * (pe - 2)), (ze, s * (pe + 4))]
            out.append(hair(ctrl, 13, 7.0, lift, rng, tip_lift=3.5, wave=3.0))
    return out


SIDE_A = [(64, 206, 52), (74, 208, 46), (85, 208, 50), (97, 206, 46), (110, 204, 52), (124, 202, 48),
          (138, 200, 56)]
SIDE_B = [(68, 188, 96), (90, 190, 84), (114, 188, 92), (80, 140, 64), (102, 136, 58)]


def side_locks(rng):
    out = []
    for s in (1, -1):
        for lst, lift, tl in ((SIDE_A, 4.5, 7.0), (SIDE_B, 8.0, 5.0)):
            for ph, z0, ze in lst:
                ze = max(ze + rng.uniform(-3, 3), 45.0)
                ctrl = [(z0, s * ph), (z0 - 20, s * (ph + 1)), (0.5 * (z0 + ze), s * (ph + 3)),
                        (ze + 16, s * (ph + 8)), (ze, s * (ph + 18))]
                out.append(hair(ctrl, 16, 7.5, lift, rng, tip_lift=tl, wave=8.0))
    return out


# ------------------------------------------------------------------ Bart
BEARD_GAP = 2.0     # halbe Breite der Lücke in der Bartmitte (Fadenschlitz)
BEARD_A = [(9.5, 45, 2), (20, 47, -3), (31, 45, 4), (42, 48, -2), (53, 46, 5)]   # (y0, z_spitze, Schwung)
BEARD_B = [(15, 62, 3), (27, 68, -3), (39, 64, 3), (50, 72, -3)]


def beard(rng):
    out = []
    for s in (1, -1):
        for lst, lift, W in ((BEARD_A, 4.5, 14), (BEARD_B, 8.0, 13)):
            for y0, ze, sw in lst:
                ze += rng.uniform(0, 3)
                ym = y0 * 0.9
                ctrl = [(118, y0), (100, ym + 0.3 * sw), (0.5 * (100 + ze) - 4, ym - 0.4 * sw),
                        (ze + 12, ym + 0.6 * sw), (ze, ym + 1.2 * sw)]
                ymin = W / 2 + BEARD_GAP
                ctrl = [(z, s * max(y, ymin)) for z, y in ctrl]
                out.append(hair(ctrl, W, 7.0, lift, rng, tip_lift=1.5, wave=0.0, y_mode=True))
    return out


def all_fur(seed=11):
    rng = np.random.default_rng(seed)
    return (crown(rng) + fringe(rng) + face_hair(rng) + cheek_locks(rng) + side_locks(rng) + beard(rng))
