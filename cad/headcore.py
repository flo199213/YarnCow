"""Analytischer Kopfkern (Grundform unter dem Fell) und Oberflächen-Koordinaten (z, phi).
phi = 0: vorne (+X), +90: linke Kopfseite (+Y), 180: hinten."""
import math
import numpy as np
import trimesh
from scipy.interpolate import PchipInterpolator

from .params import *

XC = 198.0           # senkrechte Kopfachse
C_BACK = 52.0        # Tiefe nach hinten (wird an der Frontplatte beschnitten)
HEAD_Z0 = 44.0       # Unterkante Kopf (Druckbett)
# z, halbe Breite w, Tiefe nach vorne a, Exponent n  (glockenförmig: unten nie schmaler -> druckbar)
_CORE = np.array([
    [HEAD_Z0 - 2, 39.0, 22.0, 2.4],
    [60.0, 45.0, 25.5, 2.4],
    [80.0, 48.0, 28.0, 2.5],
    [100.0, 49.0, 30.0, 2.5],
    [125.0, 51.0, 31.0, 2.6],
    [150.0, 52.2, 31.5, 2.7],
    [166.0, 51.3, 31.0, 2.6],
    [184.0, 48.3, 29.0, 2.5],
    [200.0, 43.5, 26.0, 2.4],
    [212.0, 37.4, 21.5, 2.3],
    [222.0, 29.6, 16.5, 2.2],
    [229.0, 20.0, 11.0, 2.1],
    [233.0, 7.8, 4.5, 2.0],
])
NECK_W = 58.0        # Breite hinten (nur hinter der Kopfachse, verdeckt/abgeschnitten)
NECK_Z = (60.0, 190.0)
BACK_A = 84.0        # Tiefe nach hinten (bei Kopfdrehung muss der Kopf die Platte überall decken)
_w = PchipInterpolator(_CORE[:, 0], _CORE[:, 1])
_a = PchipInterpolator(_CORE[:, 0], _CORE[:, 2])
_n = PchipInterpolator(_CORE[:, 0], _CORE[:, 3])
CORE_Z0, CORE_Z1 = float(_CORE[0, 0]), float(_CORE[-1, 0])


def _smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def neck_w(z, w):
    z0, z1 = NECK_Z
    f = _smooth((z - (z0 - 22)) / 22) * _smooth(((z1 + 22) - z) / 22)
    return w + max(0.0, NECK_W - w) * f


def core_r(z, phi):
    z = float(np.clip(z, CORE_Z0, CORE_Z1))
    w, a, n = float(_w(z)), float(_a(z)), float(_n(z))
    p = math.radians(phi)
    cp, sp = math.cos(p), math.sin(p)
    wb = neck_w(z, w)
    if cp >= 0:
        ww = w
        A, nn = a, n
    else:
        ww = w + (wb - w) * _smooth((abs(phi) - 90.0) / 30.0)
        A, nn = BACK_A * min(1.0, w / 42.0), 3.0
    return 1.0 / ((abs(cp) / A) ** nn + (abs(sp) / ww) ** nn) ** (1.0 / nn)


def core_pt(z, phi, off=0.0):
    p = math.radians(phi)
    n = core_normal(z, phi) if off else None
    r = core_r(z, phi)
    base = np.array([XC + r * math.cos(p), r * math.sin(p), z])
    return base if not off else base + n * off


def core_normal(z, phi, h=0.4):
    def P(zz, pp):
        r = core_r(zz, pp)
        q = math.radians(pp)
        return np.array([XC + r * math.cos(q), r * math.sin(q), zz])
    du = P(z, phi + h) - P(z, phi - h)
    dv = P(min(z + h, CORE_Z1), phi) - P(max(z - h, CORE_Z0), phi)
    n = np.cross(du, dv)
    n /= np.linalg.norm(n)
    if np.dot(n, P(z, phi) - np.array([XC, 0, z])) < 0:
        n = -n
    return n


def phi_for_y(z, y):
    """phi auf der Vorderseite (-90..90), bei dem der Kern in Höhe z die Breite y hat."""
    s = 1.0 if y >= 0 else -1.0
    lo, hi = 0.0, 90.0
    for _ in range(40):
        m = (lo + hi) / 2
        if core_pt(z, m)[1] < abs(y):
            lo = m
        else:
            hi = m
    return s * (lo + hi) / 2


def core_mesh(nz=60, nphi=96):
    zs = np.linspace(CORE_Z0, CORE_Z1, nz)
    phis = np.linspace(0, 360, nphi, endpoint=False)
    V = np.array([core_pt(z, p) for z in zs for p in phis])
    F = []
    for i in range(nz - 1):
        for j in range(nphi):
            a, b = i * nphi + j, i * nphi + (j + 1) % nphi
            c, d = (i + 1) * nphi + (j + 1) % nphi, (i + 1) * nphi + j
            F += [(a, b, c), (a, c, d)]
    c0, c1 = len(V), len(V) + 1
    V = np.vstack([V, [XC, 0, CORE_Z0], [XC, 0, CORE_Z1 + 0.6]])
    top = (nz - 1) * nphi
    for j in range(nphi):
        F.append((c0, (j + 1) % nphi, j))
        F.append((c1, top + j, top + (j + 1) % nphi))
    tm = trimesh.Trimesh(V, np.array(F), process=True)
    if tm.volume < 0:
        tm.invert()
    return tm
