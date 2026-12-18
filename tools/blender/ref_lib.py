"""Referenzabgleich in Blender: Masken aus Screenshots, Kameraschätzung über die Silhouette, Rückprojektion.
Läuft in Blenders Python (numpy/scipy aus dem System)."""
import bpy, numpy as np


def load_rgb(path):
    im = bpy.data.images.load(path); w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3] * 255.0   # Zeile 0 = oben
    return a


def save_rgb(a, path):
    h, w = a.shape[:2]; im = bpy.data.images.new("o", w, h)
    p = np.ones((h, w, 4), np.float32); p[:, :, :3] = np.clip(a, 0, 255) / 255.0
    im.pixels = p[::-1].ravel(); im.filepath_raw = path; im.file_format = "PNG"; im.save()


def masks(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    red = (r - g > 70)                                          # rote Markierung (auch transparent)
    green = (g - r > 15) & (g - b > 15)
    horn = (r - b > 22) & ~red & ~green & (r < 245)
    care = ~red & ~green
    return horn, care, red, green


def rot(rv):
    th = np.linalg.norm(rv)
    if th < 1e-12:
        return np.eye(3)
    k = rv / th; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def project(P, p):
    """p = [rx,ry,rz, tx,ty,tz, f, cx, cy]; Kamera blickt entlang +z, Bild-y nach unten."""
    Xc = P @ rot(p[:3]).T + p[3:6]
    z = np.maximum(Xc[:, 2], 1e-3)
    return np.c_[p[6] * Xc[:, 0] / z + p[7], p[6] * Xc[:, 1] / z + p[8]], Xc


def ray(p, x, y):
    """Sehstrahl (Ursprung, Richtung) in Weltkoordinaten zu Bildpunkt (x,y)."""
    R = rot(p[:3]); t = np.array(p[3:6])
    d_c = np.array([(x - p[7]) / p[6], (y - p[8]) / p[6], 1.0])
    o = -R.T @ t; d = R.T @ d_c
    return o, d / np.linalg.norm(d)


def surface_points(bm, step):
    """Gleichmäßig dichte Punkte auf allen Dreiecken (Abstand ≈ step mm)."""
    T = np.array([[v.co[:] for v in f.verts] for f in bm.faces])
    out = [T.reshape(-1, 3)]
    e = np.max(np.linalg.norm(T - np.roll(T, 1, 1), axis=2), axis=1)
    nsub = np.ceil(e / step).astype(int)
    for n in np.unique(nsub[nsub > 1]):
        idx = np.where(nsub == n)[0]
        ii, jj = np.meshgrid(np.arange(n + 1), np.arange(n + 1)); m = ii + jj <= n
        a = ii[m] / n; b = jj[m] / n; c = 1 - a - b
        B = np.stack([a, b, c], 1)                                   # (k,3)
        out.append(np.einsum("kj,tjd->tkd", B, T[idx]).reshape(-1, 3))
    return np.concatenate(out)
