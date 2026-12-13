"""Bandsträhnen (flache, gewellte Haarlocken mit Schnitzrillen) als Dreiecksnetz.

ribbon(P, N, W, T): Mittellinie P (Punkte), Flächennormalen N (Richtung der flachen Oberseite),
Breite W und Dicke T je Punkt.  Die Oberseite ist gewölbt und trägt Längsrillen, die Unterseite
ist flach (liegt auf dem Kern bzw. auf darunterliegenden Strähnen auf)."""
import math
import numpy as np
import trimesh
from scipy.interpolate import CubicSpline, PchipInterpolator


def _unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n < 1e-12, 1.0, n)


def resample(P, N, W, T, step=1.6):
    P = np.asarray(P, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    keep = np.concatenate([[True], np.diff(d) > 1e-6])
    P, d = P[keep], d[keep]
    N, W, T = np.asarray(N, float)[keep], np.asarray(W, float)[keep], np.asarray(T, float)[keep]
    n = max(int(d[-1] / step), 6)
    t = np.linspace(0, d[-1], n)
    if len(P) >= 3:
        cs = CubicSpline(d, P, bc_type="natural")
        Pn = cs(t)
    else:
        Pn = np.array([np.interp(t, d, P[:, i]) for i in range(3)]).T
    pch = lambda arr: PchipInterpolator(d, arr)(t) if len(d) >= 2 else np.repeat(arr[:1], n, 0)
    Nn = _unit(np.array([pch(N[:, i]) for i in range(3)]).T)
    return Pn, Nn, pch(W), pch(T)


def ribbon(P, N, W, T, grooves=2, gdepth=0.28, inner=0.30, k=20, step=1.6, resample_pts=True, expo=0.6, back=None,
           gspan=0.45, gwidth=0.13):
    if back is not None:
        Bk = np.asarray(back, float)
        if resample_pts:
            P0 = np.asarray(P, float)
            d0 = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P0, axis=0), axis=1))])
    if resample_pts:
        P, N, W, T = resample(P, N, W, T, step)
    if back is not None and resample_pts:
        dn = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        Bk = np.interp(dn / dn[-1], d0 / d0[-1], Bk)
    m = len(P)
    tan = np.gradient(P, axis=0)
    tan = _unit(tan)
    B = _unit(np.cross(tan, N))
    Nn = _unit(np.cross(B, tan))
    th = np.linspace(0, 2 * math.pi, k, endpoint=False)
    u = np.cos(th)
    s = np.sin(th)
    if grooves:
        ug = np.linspace(-gspan, gspan, grooves) if grooves > 1 else np.array([0.0])
        g = np.exp(-((u[:, None] - ug[None, :]) / gwidth) ** 2).sum(1)
    else:
        g = np.zeros_like(u)
    v = np.where(s >= 0, np.abs(s) ** expo * (1 - gdepth * g), -inner * np.abs(s) ** 0.6)
    vw = v[None, :] * T[:, None] / 2
    if back is not None:      # Rückseite bis zum Kern verlängert (Relief statt freistehender Strähne)
        deep = -np.abs(np.minimum(s, 0.0))[None, :] ** 0.25 * Bk[:, None]
        vw = np.where(s[None, :] < 0, np.minimum(vw, deep), vw)
    verts = (P[:, None, :] + B[:, None, :] * (u[None, :, None] * W[:, None, None] / 2)
             + Nn[:, None, :] * vw[:, :, None])
    V = verts.reshape(-1, 3)
    F = []
    for i in range(m - 1):
        for j in range(k):
            a = i * k + j
            b = i * k + (j + 1) % k
            c = (i + 1) * k + (j + 1) % k
            d = (i + 1) * k + j
            F += [(a, b, c), (a, c, d)]
    c0 = len(V)
    c1 = c0 + 1
    V = np.vstack([V, P[0], P[-1]])
    for j in range(k):
        F.append((c0, (j + 1) % k, j))
        F.append((c1, (m - 1) * k + j, (m - 1) * k + (j + 1) % k))
    tm = trimesh.Trimesh(V, np.array(F), process=True)
    if tm.volume < 0:
        tm.invert()
    return tm


def tube(P, R, k=18, step=1.5):
    """Runde Röhre (für Hörner u. ä.), R je Punkt."""
    P = np.asarray(P, float)
    N = np.tile([0, 0, 1.0], (len(P), 1))
    tan = _unit(np.gradient(P, axis=0))
    ref = np.where(np.abs(tan[:, 2:3]) > 0.9, np.array([[1.0, 0, 0]]), np.array([[0, 0, 1.0]]))
    N = _unit(ref - tan * np.sum(ref * tan, axis=1, keepdims=True))
    return ribbon(P, N, 2 * np.asarray(R), 2 * np.asarray(R), grooves=0, inner=1.0, k=k, step=step)
