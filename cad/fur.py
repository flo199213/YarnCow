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


def hair(ctrl, W, T, lift, rng, tip_lift=0.0, wave=0.0, n=18, sink=1.2, y_mode=False, pointed=0.9, fine=False):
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
    if fine:      # kurzes Gesichtshaar: feine Linien
        return ribbon(P, N, w, th, grooves=2, gdepth=0.45, gspan=0.5, gwidth=0.12, k=18, expo=0.7,
                      back=Bk, step=1.9)
    # geschnitzte Locke: kräftig gewölbt, zwei flache Linien (Maserung) statt vieler Rillen
    return ribbon(P, N, w, th, grooves=2, gdepth=0.2, gspan=0.34, gwidth=0.16, k=24, expo=1.0,
                  back=Bk, step=1.9)


# ------------------------------------------------------------------ Stirnschopf
PART = 3.0     # Scheitel leicht zur rechten Kopfseite versetzt (wie im Bild)

# (p0, z0, pe, ze, curl, lift, W): Start am Scheitel, Ende (Spitze) seitlich unten
FRINGE_BACK = [(4, 232, 74, 186, 10, 6, 22), (9, 231, 94, 190, 10, 5.5, 22), (15, 228, 116, 188, 8, 5, 21)]
FRINGE_MID = [(2, 231, 44, 181, 12, 10, 21), (6, 230, 62, 179, 12, 9.5, 21), (10, 228, 84, 175, 10, 8.5, 20)]
FRINGE_FRONT = [(0.5, 229, 20, 166, 6, 14, 20), (3, 228, 36, 182, 10, 12, 20), (6, 227, 58, 175, 12, 12.5, 19)]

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
                out.append(hair(ctrl, W, 10.0, lift, rng, tip_lift=3.0, wave=4.0, sink=sink))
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
    for p in (-22, -8, 8, 22):                # wenige breite, flache Striche (Holzmaserung)
        out.append(hair([(172, p), (162, p * 1.1), (150, p * 1.25)], 11.0, 1.4, 0.0, rng,
                        sink=0.4, pointed=0.7))
    return out


# ------------------------------------------------------------------ Wangen / Seiten
def cheek_locks(rng):
    out = []
    for s in (1, -1):
        for p0, z0, pe, ze, lift in ((60, 168, 64, 112, 5.5), (66, 174, 70, 106, 6.0), (72, 180, 76, 102, 6.5)):
            ze += rng.uniform(-3, 3)
            ctrl = [(z0, s * p0), (z0 - 18, s * (p0 + 2)), (0.5 * (z0 + ze), s * (0.5 * (p0 + pe) - 1)),
                    (ze + 14, s * (pe - 2)), (ze, s * (pe + 4))]
            out.append(hair(ctrl, 17, 9.0, lift, rng, tip_lift=3.5, wave=3.0))
    return out


SIDE_A = [(64, 206, 52), (78, 208, 46), (93, 206, 50), (108, 204, 46), (124, 202, 52), (140, 200, 56)]
SIDE_B = [(70, 188, 96), (96, 190, 84), (118, 188, 92), (84, 140, 64)]


def side_locks(rng):
    out = []
    for s in (1, -1):
        for lst, lift, tl in ((SIDE_A, 4.5, 7.0), (SIDE_B, 8.0, 5.0)):
            for ph, z0, ze in lst:
                ze = ze + rng.uniform(-3, 3) if ze > 50 else 44.5
                ctrl = [(z0, s * ph), (z0 - 20, s * (ph + 1)), (0.5 * (z0 + ze), s * (ph + 3)),
                        (ze + 16, s * (ph + 8)), (ze, s * (ph + 18))]
                out.append(hair(ctrl, 21, 9.5, lift, rng, tip_lift=tl, wave=8.0))
    return out


# ------------------------------------------------------------------ Bart
# Bart: dicke, wellige Locken mit Volumen nach vorn; Mitte überlappt (der Fadenschlitz liegt
# innen hinter dem Bart und öffnet sich nur an der Kopfunterseite)
# (y0, z_spitze, Spitzenschwung, lift, Breite): lange, sanft gewellte Locken vom Maul bis unten
BEARD = [
    (4, 44.5, 5, 6.5, 20), (18, 44.5, -5, 6.5, 20), (32, 44.5, 6, 6.0, 20), (46, 44.5, -5, 5.5, 19), (58, 44.5, 6, 5.0, 18),
    (11, 57, -6, 11, 19), (25, 61, 6, 10.5, 19), (39, 59, -6, 9.5, 18), (52, 66, 6, 8.5, 17),
]


def beard(rng):
    out = []
    z0 = 117.0
    for s in (1, -1):
        for k, (y0, ze, curl, lift, W) in enumerate(BEARD):
            ze += rng.uniform(0, 3) if ze > 50 else 0.0
            L = z0 - ze
            fan = 0.1 * L                                 # leicht nach außen auffächernd
            w = 2.2 * (1 if k % 2 else -1)
            ctrl = [(z0, y0), (z0 - 0.3 * L, y0 + 0.3 * fan + w), (z0 - 0.62 * L, y0 + 0.65 * fan - w),
                    (ze + 0.12 * L, y0 + fan + 0.3 * curl), (ze, y0 + fan + curl)]
            ctrl = [(z, s * max(y, 0.5)) for z, y in ctrl]
            out.append(hair(ctrl, W, 9.5, lift, rng, tip_lift=2.0, wave=0.0, y_mode=True))
    return out


def all_fur(seed=11):
    rng = np.random.default_rng(seed)
    return (crown(rng) + fringe(rng) + face_hair(rng) + cheek_locks(rng) + side_locks(rng) + beard(rng))
