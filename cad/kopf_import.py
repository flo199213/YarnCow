"""Kopf aus der Vorlage cad/assets/kuh_vorlage.3mf (MakerLab "Image to 3D", farbig).

Die Kopfform samt Fell, Maul, Hörnern und Ohren bleibt unverändert; nur skaliert und in
druckbare Einzelteile zerlegt:
  - kopf          Kopf mit Ohren und Fell, hinten glatt abgeschlossen (Ebene x = 0)
  - maul          entlang der Farbgrenze Maul/Fell abgetrennt, steckt in einer Tasche
  - horn_links/rechts  über Hornquerschnitte der Vorlage abgetrennt, Rautenzapfen in den Kopf,
                       Druck schräg (~45°) auf dem abgeflachten Zapfenende
  - auge_links/rechts  runde Knöpfe zum Einpressen (Oberfläche = Augenoberfläche der Vorlage)

Koordinaten (Ergebnis): x nach vorn (Blickrichtung), y nach links, z nach oben, mm.
Die Rückseite des Kopfes liegt in der Ebene x = 0, der Boden der Vorlage bei z = 0.

Eingriffe in die Vorlage (sonst nichts):
  - ein verdrehtes Dreieck repariert (Netz danach geschlossen)
  - der aus dem Maul hängende Wollfaden der Vorlage entfernt, die Ansatzstelle glatt geschlossen
  - Span des Vorderbeins vor der Schnittebene entfernt
  - Ringrest der Vorlage auf der linken Kopfseite durch gespiegeltes Fell der rechten Seite ersetzt
  - keine angeformten Stützkeile: der Kopf wird mit Slicer-Stützen gedruckt (Vorgabe 16.12.2026)
  - Fügeweg der Hörner unter der Hornwurzel freigeräumt
"""
import math
import os
import re
import zipfile

import numpy as np
import manifold3d as m3
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "cad", "assets", "kuh_vorlage.3mf")
CACHE = "/tmp/yarncow_build/kopf_vorlage_cache.npz"

SCALE = 2.2              # Vorlage ist ~100 mm lang; 2,2 -> Fass außen ~128 mm (Wolle Ø110 innen)
Y_BACK = 126.5           # Vorlage: Schnittebene hinter Ohren/Hörnern (Kopf-Rückseite)
X_MID = 128.0            # Vorlage: Kopfmitte quer

TOL_PRESS = 0.15         # pro Seite
TOL_PLUG = 0.20          # Steckpassung Maul/Horn pro Seite

# Farben der Vorlage (Bambu paint_color -> Filament 1..6)
PAINT = {b"": 0, b"4": 1, b"8": 2, b"0C": 3, b"1C": 4, b"2C": 5, b"3C": 6}
C_MUZZLE, C_STRAND, C_EYE = 3, 5, 6


# ------------------------------------------------------------------ Laden und Reparieren


def _mat(s):
    a = [float(x) for x in s.split()]
    M = np.eye(4)
    M[:3, :3] = np.array(a[:9]).reshape(3, 3).T      # 3MF: Zeilenvektor-Konvention
    M[:3, 3] = a[9:12]
    return M


def load_3mf(path=SRC):
    z = zipfile.ZipFile(path)
    main = z.read("3D/3dmodel.model").decode()
    comp = re.search(r'<component[^>]*p:path="([^"]+)"[^>]*transform="([^"]+)"', main)
    item = re.search(r'<item[^>]*transform="([^"]+)"', main)
    data = z.read(comp.group(1).lstrip("/"))
    v = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', data), dtype=np.float64)
    tri = re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"(?: paint_color="([^"]*)")?', data)
    f = np.array([(int(a), int(b), int(c)) for a, b, c, _ in tri], dtype=np.int64)
    c = np.array([PAINT.get(p, 0) for *_, p in tri], dtype=np.int8)
    M = _mat(item.group(1)) @ _mat(comp.group(2))
    v = v @ M[:3, :3].T + M[:3, 3]
    return v, f, c


def _directed_edges(f):
    return np.stack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1).reshape(-1, 2)


def _ndup(f, n):
    e = _directed_edges(f)
    k = e[:, 0] * (n + 1) + e[:, 1]
    return len(k) - len(np.unique(k)), k


def _valid(v, f):
    try:
        mk(v, f)
        return True
    except Exception:
        return False


def repair(v, f):
    """Verdrehte Dreiecke umdrehen, bis das Netz geschlossen ist (Vorlage: 1 Dreieck)."""
    if _valid(v, f):
        return f
    nd, key = _ndup(f, len(v))
    u, cnt = np.unique(key, return_counts=True)
    bad = np.unique(np.where(np.isin(key, u[cnt > 1]))[0] // 3)
    cands = []
    for i in bad:
        g = f.copy(); g[i] = g[i][::-1]
        cands.append((_ndup(g, len(v))[0], i, g))
    for _, i, g in sorted(cands, key=lambda t: t[0]):
        if _valid(v, g):
            return g
    raise RuntimeError("Vorlage nicht reparierbar")


def _face_components(f, sel):
    fs = f[sel]
    e = np.sort(_directed_edges(fs), 1)
    fid = np.repeat(np.arange(len(sel)), 3)
    key = e[:, 0] * (int(f.max()) + 1) + e[:, 1]
    o = np.argsort(key); ks = key[o]
    same = np.where(ks[1:] == ks[:-1])[0]
    g = sp.coo_matrix((np.ones(len(same)), (fid[o][same], fid[o][same + 1])), shape=(len(sel), len(sel)))
    return connected_components(g, directed=False)[1]


def _boundary_loops(f):
    """Randschleifen (gerichtete Kanten ohne Gegenkante); verträgt Randpunkte mit mehreren Kanten."""
    e = _directed_edges(f)
    es = set(map(tuple, e.tolist()))
    out = {}
    for a, b in e.tolist():
        if (b, a) not in es:
            out.setdefault(a, []).append(b)
    loops = []
    while out:
        a = next(iter(out))
        loop = [a]
        x = out[a].pop()
        if not out[a]:
            del out[a]
        while x != a and x in out:
            loop.append(x)
            y = out[x].pop()
            if not out[x]:
                del out[x]
            x = y
        loops.append(loop)
    return loops


def _membrane(v, loop, K=12, iters=800):
    """Loch mit glatter Membran schließen (Ringe zur Mitte, Laplace-geglättet, Rand fest)."""
    L = v[loop]; n = len(L); ctr = L.mean(0)
    V = np.vstack([ctr + (L - ctr) * (1 - k / K) for k in range(K)] + [ctr[None]])
    idx = lambda k, i: k * n + (i % n)
    F = []
    for k in range(K - 1):
        for i in range(n):
            a, b, c, d = idx(k, i), idx(k, i + 1), idx(k + 1, i + 1), idx(k + 1, i)
            F += [(b, a, d), (b, d, c)]
    for i in range(n):
        F.append((idx(K - 1, i + 1), idx(K - 1, i), K * n))
    F = np.array(F)
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = np.vstack([E, E[:, ::-1]])
    A = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(V), len(V))).tocsr()
    A.data[:] = 1
    deg = np.asarray(A.sum(1)).ravel()
    free = np.arange(n, len(V))
    for _ in range(iters):
        V[free] = (A[free] @ V) / deg[free, None]
    return V, F


def remove_strand(v, f, c, r_clean=1.9):
    """Wollfaden der Vorlage (beige, hängt bis zum Boden) entfernen, Ansatz glatt schließen.
    Liefert auch die Ansatzstelle (dort tritt später der echte Faden aus)."""
    b = np.where(c == C_STRAND)[0]
    lab = _face_components(f, b)
    cent = v[f[b]].mean(1)
    comps = [k for k in np.unique(lab) if (lab == k).sum() > 50 and cent[lab == k][:, 2].min() < 3.0]
    strand = b[np.isin(lab, comps)]
    vb = np.zeros(len(v), bool); vb[f[strand].ravel()] = True
    vo = np.ones(len(f), bool); vo[strand] = False
    vn = np.zeros(len(v), bool); vn[f[vo].ravel()] = True
    J = v[vb & vn].mean(0)                                   # Ansatz am Maul
    keep = np.ones(len(f), bool); keep[strand] = False
    keep &= ~(np.linalg.norm(v[f] - J, axis=2) < r_clean).any(1)
    f2, c2 = f[keep], c[keep]
    Vs, Fs, Cs = [v], [f2], [c2]
    off = len(v)
    for loop in _boundary_loops(f2):
        PV, PF = _membrane(v, loop)
        n = len(loop)
        gmap = np.concatenate([np.array(loop), off + np.arange(len(PV) - n)])
        Vs.append(PV[n:]); off += len(PV) - n
        Fs.append(gmap[PF]); Cs.append(np.full(len(PF), C_MUZZLE, np.int8))
    return np.vstack(Vs), np.vstack(Fs), np.concatenate(Cs), J


def to_frame(p):
    """Vorlage -> Kopfsystem (x vorn, y links, z oben, mm)."""
    p = np.asarray(p, float)
    q = np.stack([-(p[..., 1] - Y_BACK), p[..., 0] - X_MID, p[..., 2]], -1)
    return q * SCALE


def load_template():
    """Vorlage geladen, repariert, ohne Faden, im Kopfsystem.  -> v, f, c, J (Fadenansatz)"""
    if os.path.exists(CACHE) and os.path.getmtime(CACHE) > os.path.getmtime(SRC) and \
            os.path.getmtime(CACHE) > os.path.getmtime(__file__):
        d = np.load(CACHE)
        return d["v"], d["f"], d["c"], d["J"]
    v, f, c = load_3mf()
    f = repair(v, f)
    v, f, c, J = remove_strand(v, f, c)
    v, J = to_frame(v), to_frame(J)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    np.savez(CACHE, v=v, f=f, c=c, J=J)
    return v, f, c, J


def mk(v, f):
    m = m3.Manifold(m3.Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32)))
    assert m.status() == m3.Error.NoError, m.status()
    return m


def largest(man):
    """Größte zusammenhängende Komponente (speicherschonend statt Manifold.decompose).
    -> (Körper, Anzahl Komponenten)"""
    mesh = man.to_mesh()
    V = np.asarray(mesh.vert_properties)[:, :3]
    F = np.asarray(mesh.tri_verts)
    nv = len(V)
    rows = np.concatenate([F[:, 0], F[:, 1]])
    cols = np.concatenate([F[:, 1], F[:, 2]])
    g = sp.coo_matrix((np.ones(len(rows), np.int8), (rows, cols)), shape=(nv, nv))
    n, lab = connected_components(g, directed=False)
    if n <= 1:
        return man, 1
    fl = lab[F[:, 0]]
    vol = np.zeros(n)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    np.add.at(vol, fl, np.einsum("ij,ij->i", a, np.cross(b, c)) / 6.0)
    keep = int(np.argmax(vol))
    Fk = F[fl == keep]
    used, inv = np.unique(Fk, return_inverse=True)
    return mk(V[used], inv.reshape(-1, 3)), n


def unit(a):
    a = np.asarray(a, float)
    return a / np.linalg.norm(a)


def frame_from(n):
    """Orthonormalbasis mit dritter Achse n."""
    n = unit(n)
    a = np.array([0, 0, 1.0]) if abs(n[2]) < 0.9 else np.array([1.0, 0, 0])
    e1 = unit(np.cross(a, n)); e2 = np.cross(n, e1)
    return np.column_stack([e1, e2, n])


def place(man, origin, n):
    """Körper aus lokalem System (z = n) an origin."""
    R = frame_from(n)
    return man.transform(np.hstack([R, np.asarray(origin, float)[:, None]]))


def halfspace(p0, n, size=600.0):
    """Halbraum n·(p-p0) >= 0 als großer Quader."""
    box = m3.Manifold.cube([size, size, size]).translate([-size / 2, -size / 2, 0])
    return place(box, p0, n)


def capsule_chain(pts):
    """Röhre aus Kugel-Hüllen entlang [(x, y, z, r)]."""
    sph = [m3.Manifold.sphere(r, 48).translate((x, y, z)) for x, y, z, r in pts]
    return m3.Manifold.batch_boolean([m3.Manifold.batch_hull([a, b]) for a, b in zip(sph[:-1], sph[1:])],
                                     m3.OpType.Add)


def diamond_prism(r, length):
    """Rautenprisma entlang +z (Spitzen in ±x, ±y), Querschnitt-Diagonale 2r."""
    cs = m3.CrossSection([[(r, 0), (0, r), (-r, 0), (0, -r)]])
    return m3.Manifold.extrude(cs, length)


# ------------------------------------------------------------------ Ringrest links (+y) durch Fell ersetzen
# Die Vorlage hat auf der linken Kopfseite (+y) zwischen Ohr und Unterkante einen Rest des Körperrings
# (glattes Band, x 0..16, |y| 28..48, z 22..120).  Er wird durch das gespiegelte Fell der rechten Seite
# ersetzt: vorzeichenbehaftete Abstandsfelder beider Seiten, im Bereich des Rings auf die Spiegelseite
# überblendet (weicher Übergang 4 mm), geglättet, Rückseite x = 0 bleibt eben und wird nicht durchstoßen.
PATCH_H = 0.2
PATCH_BOX = (-2.0, 30.0, 16.0, 66.0, 10.0, 140.0)       # x0, x1, y0, y1, z0, z1
PATCH_LIM = dict(y=50.0, z=120.0)                        # Ringrest: |y| <= 50 (Ohr bleibt), z <= 120
PATCH_CACHE = "/tmp/yarncow_build/kopf_fellpatch.npz"


def _occupancy(man, box, h):
    from skimage.draw import polygon as dpoly
    x0, x1, y0, y1, z0, z1 = box
    nx, ny, nz = (int(round((b - a) / h)) for a, b in ((x0, x1), (y0, y1), (z0, z1)))
    man = man ^ m3.Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
    O = np.zeros((nx, ny, nz), bool)
    for k in range(nz):
        cs = man.slice(float(z0 + (k + 0.5) * h))
        if cs.is_empty():
            continue
        m = np.zeros((nx, ny), bool)
        for poly in cs.to_polygons():
            P = np.asarray(poly)
            rr, cc = dpoly((P[:, 0] - x0) / h - 0.5, (P[:, 1] - y0) / h - 0.5, shape=(nx, ny))
            t = np.zeros((nx, ny), bool); t[rr, cc] = True
            m ^= t
        O[:, :, k] = m
    return O


def _mc(field, lvl, box, h):
    from skimage.measure import marching_cubes
    G = np.pad(field, 1, constant_values=float(field.max()))
    v, f, _, _ = marching_cubes(G, lvl, spacing=(h, h, h))
    v = v + np.array(box[::2]) - 0.5 * h
    m = mk(v, f)
    return m if m.volume() > 0 else mk(v, f[:, ::-1])


def ring_remnant_patch(head):
    """-> (Bereich, neues Fell im Bereich) für den Ringrest auf der +y-Seite."""
    if os.path.exists(PATCH_CACHE) and os.path.getmtime(PATCH_CACHE) > os.path.getmtime(SRC) and \
            os.path.getmtime(PATCH_CACHE) > os.path.getmtime(__file__):
        d = np.load(PATCH_CACHE)
        return mk(d["ov"], d["of"]), mk(d["pv"], d["pf"])
    from scipy import ndimage
    box, h = PATCH_BOX, PATCH_H
    A = _occupancy(head, box, h)
    B = _occupancy(head.mirror((0, 1, 0)), box, h)
    nx, ny, nz = A.shape
    ys = box[2] + (np.arange(ny) + 0.5) * h
    zs = box[4] + (np.arange(nz) + 0.5) * h
    D = ndimage.binary_opening(A & ~B, iterations=2)
    D &= ((ys[:, None] <= PATCH_LIM["y"]) & (zs[None, :] <= PATCH_LIM["z"]))[None]
    lab, n = ndimage.label(D)
    D = lab == (np.argmax(ndimage.sum(D, lab, range(1, n + 1))) + 1)
    dist = ndimage.distance_transform_edt(~D) * h
    q = np.clip((dist - 1.5) / 4.0, 0, 1)
    W = 1 - q * q * (3 - 2 * q)

    def sdf(O):
        return np.where(O, -(ndimage.distance_transform_edt(O) - 0.5),
                        ndimage.distance_transform_edt(~O) - 0.5) * h
    F = ndimage.gaussian_filter((1 - W) * sdf(A) + W * sdf(B), 1.5)
    i0 = int(np.ceil((0.1 - box[0]) / h - 0.5))
    F[:i0] = F[i0][None]                                  # Rückseite: hinter x = 0 durchziehen, dann eben schneiden
    P = _mc(F, 0.0, box, h) ^ halfspace((0, 0, 0), (1, 0, 0))
    Om = _mc(-ndimage.gaussian_filter(W, 1.0), -0.02, box, h)
    P = P ^ Om
    mo, mp = Om.to_mesh(), P.to_mesh()
    os.makedirs(os.path.dirname(PATCH_CACHE), exist_ok=True)
    np.savez(PATCH_CACHE, ov=np.asarray(mo.vert_properties)[:, :3], of=np.asarray(mo.tri_verts),
             pv=np.asarray(mp.vert_properties)[:, :3], pf=np.asarray(mp.tri_verts))
    return Om, P


# ------------------------------------------------------------------ Augen
EYE_R = 4.3              # größter Radius ohne Lidfell im Knopf (Vorlage gemessen: 4,4 / 4,8)
EYE_GRIP = 2.5           # zylindrische Presslänge unter der Augenoberfläche


def eye_axes(v, f, c):
    T = v[f]; ct = T.mean(1)
    cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = np.linalg.norm(cr, axis=1) / 2
    out = {}
    for s, name in ((1, "auge_links"), (-1, "auge_rechts")):
        sel = np.where((c == C_EYE) & (np.sign(ct[:, 1]) == s) & (ct[:, 0] > 0))[0]
        a = unit(cr[sel].sum(0))
        P0 = (ct[sel] * ar[sel, None]).sum(0) / ar[sel].sum()
        # Achse so verschieben, dass im Radius EYE_R kein Fell liegt (bestes Raster ±1,5 mm)
        R = frame_from(a)
        best = None
        for d1 in np.linspace(-1.5, 1.5, 13):
            for d2 in np.linspace(-1.5, 1.5, 13):
                Q = P0 + R[:, 0] * d1 + R[:, 1] * d2
                rel = ct - Q; t = rel @ a
                r = np.linalg.norm(rel - np.outer(t, a), axis=1)
                m = (t > -4) & (t < 8) & (c != C_EYE)
                clr = r[m].min()
                if best is None or clr > best[0]:
                    best = (clr, Q)
        Q = best[1]
        rel = ct - Q; t = rel @ a; r = np.linalg.norm(rel - np.outer(t, a), axis=1)
        tmin = t[(c == C_EYE) & (r < EYE_R)].min()
        out[name] = dict(axis=a, point=Q, clear=best[0], t_base=tmin - EYE_GRIP, t_top=t[(c == C_EYE) & (r < EYE_R)].max())
    return out


def cyl(p0, a, r, t0, t1, n=64):
    return place(m3.Manifold.cylinder(t1 - t0, r, r, n), np.asarray(p0) + a * t0, a)


# ------------------------------------------------------------------ Hörner
HORN_ROOT_Y = 47.0       # Wurzel: Horn tritt hier aus dem Fell
# Trennebene je Horn: links liegt bis y≈57 eine Stirnsträhne vorne auf dem Horn (und die Vorlage
# ist dort ohnehin fellfarbig bemalt) -> Hornansatz bis dorthin bleibt am Kopf
HORN_CUT_Y = {"horn_links": 56.0, "horn_rechts": 47.0}
# Mittellinie und Radius (x, y, z, r) aus Schnitten der Vorlage (Kopfsystem, mm), r mit Rand
HORN_LINE = {
    "horn_links": [(17.5, 40, 153.5, 12.5), (17.2, 56, 152.5, 12.5), (17.5, 66, 153.5, 12.0),
                   (18.3, 74, 157, 11.5), (19.0, 80, 165, 10.0), (18.1, 81, 174, 8.5),
                   (17.1, 81.3, 180, 7.5), (14.5, 80.8, 186, 6.5), (13.5, 80.5, 190, 5.0),
                   (12.5, 80.3, 194, 3.0)],
    "horn_rechts": [(19.0, -40, 156.5, 12.5), (19.6, -56, 157.6, 12.5), (19.3, -64, 160, 12.5),
                    (19.2, -70, 166, 11.5), (19.6, -75, 174, 10.0), (19.4, -77, 180, 9.0),
                    (18.8, -77, 186, 8.0), (17.8, -75.6, 192, 7.2), (15.5, -74.4, 198, 6.2),
                    (14.0, -73, 204, 4.5), (13.0, -72, 208, 3.5), (12.0, -71.5, 212, 2.0)],
}
HORN_PEG_R = 5.5         # Rautenzapfen am Horn (Diagonale 11 mm), steckt im Kopf
HORN_PEG_L = 11.0
HORN_PEG_XZ = {"horn_links": (17.0, 148.3), "horn_rechts": (18.8, 155.5)}   # Mitte des gefitteten Hornkreises an der Trennebene


HORN_DISC_Y = 62.0       # bis hier Querschnitt = gefitteter Hornkreis
HORN_NECK_Y = 69.0       # bis hier hängt unten Ohr/Fell am Horn (Bereich für Kreisfit und Halsschnitt)


def _line_at(name, y):
    P = np.array(HORN_LINE[name])
    i = np.argsort(P[:, 1]); P = P[i]
    return np.array([np.interp(y, P[:, 1], P[:, k]) for k in range(4)])


def _circle_fit(P):
    A = np.column_stack([2 * P, np.ones(len(P))]); b = (P ** 2).sum(1)
    cx, cz, k = np.linalg.lstsq(A, b, rcond=None)[0]
    return np.array([cx, cz, np.sqrt(k + cx * cx + cz * cz)])


def horn_root_circles(name, MR, s):
    """Kreis (cx, cz, r) des Hornquerschnitts im wurzelnahen Bereich, aus Schnitten mit sauberem
    Horn (Hals zum Ohr unten ausgeblendet) gefittet und linear über y gemittelt."""
    rows = []
    for ay in np.arange(52.0, HORN_NECK_Y + 0.1, 1.0):
        q = _line_at(name, s * ay)
        c = np.array([q[0], q[2], q[3] - 1.0])
        cs = MR.slice(-s * ay) ^ m3.CrossSection.circle(q[3] + 3.0, 96).translate((q[0], q[2]))
        P = np.vstack([np.array(p) for p in cs.to_polygons()])
        for _ in range(4):
            d = np.linalg.norm(P - c[:2], axis=1)
            m = (P[:, 1] > c[1] - 0.55 * c[2]) & (np.abs(d - c[2]) < 2.5)
            c = _circle_fit(P[m])
        rows.append((ay, *c))
    R = np.array(rows)
    return [np.polyfit(R[:, 0], R[:, k], 1) for k in (1, 2, 3)]


def _pinch_z(cs, cx, cz, r):
    """Höhe der engsten Stelle (Hals zum Ohr) unter dem Hornquerschnitt."""
    best = (1e9, cz - r)
    for z in np.arange(cz - 0.4 * r, cz - 1.7 * r, -0.25):
        band = cs ^ m3.CrossSection.square((2 * r + 8, 0.25)).translate((cx - r - 4, z))
        w = band.area() / 0.25
        if w < best[0] - 0.05:
            best = (w, z)
        if w < 0.05:
            break
    return best[1]


def horn_region(name, M, step=1.0, grow=0.6):
    """Hornraum aus y-Schnitten der Vorlage: je Schnitt das Hornprofil, wurzelnah oben auf den
    gefitteten Hornkreis (ohne aufliegende Fellsträhnen) und unten an der engsten Stelle zum
    Ohr-/Fellhals begrenzt; Hülle je zweier Nachbarschnitte."""
    s = 1.0 if name == "horn_links" else -1.0
    R = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]], float)     # (x,y,z) -> (x,z,-y)
    MR = M.transform(R)
    ymax = abs(_line_at(name, s * 999)[1]) + 12
    fit = horn_root_circles(name, MR, s)
    ays = np.arange(HORN_CUT_Y[name], ymax, step)
    secs, pz = [], []
    for ay in ays:
        cs = MR.slice(-s * ay)
        if cs.is_empty():
            break
        cx, cz, r = (np.polyval(k, min(max(ay, 52.0), HORN_NECK_Y)) for k in fit)
        win = m3.CrossSection.square((2 * r + 10, 3 * r)).translate((cx - r - 5, cz - 1.8 * r))
        if ay <= HORN_NECK_Y + 6:
            pz.append(_pinch_z(cs ^ win, cx, cz, r))
        secs.append((ay, cs, cx, cz, r))
    pz = np.array(pz)
    pz_s = np.array([np.median(pz[max(0, i - 2):i + 3]) for i in range(len(pz))])
    slabs, prev = [], None
    for i, (ay, cs, cx, cz, r) in enumerate(secs):
        zc = pz_s[i] if i < len(pz_s) else pz_s[-1] - 6.0
        if ay <= HORN_DISC_Y:   # Wurzel: Hornkreis (oben aufliegende Strähnen, unten Ohrhals weg)
            keep = m3.CrossSection.circle(r + 0.5, 96).translate((cx, cz))
        else:                   # Biegung: unten an der engsten Stelle zum Ohrhals trennen
            keep = m3.CrossSection.square((2 * r + 10, 400)).translate((cx - r - 5, zc))
        cs = cs ^ keep
        comps = cs.decompose()
        if not comps:
            break
        ref = np.array([cx, cz]) if prev is None or ay <= HORN_NECK_Y else prev
        best = min(comps, key=lambda c_: np.linalg.norm(np.array(c_.bounds()[:2]) / 2 + np.array(c_.bounds()[2:]) / 2 - ref))
        best = best.offset(grow, m3.JoinType.Round)
        b = best.bounds(); prev = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2])
        pts = np.vstack([np.array(p) for p in best.to_polygons()])
        slabs.append(np.column_stack([pts[:, 0], np.full(len(pts), s * ay), pts[:, 1]]))
    hulls = [m3.Manifold.hull_points(np.vstack([a, b])) for a, b in zip(slabs[:-1], slabs[1:])]
    reg = m3.Manifold.batch_boolean(hulls, m3.OpType.Add)
    return reg ^ halfspace((0, s * HORN_CUT_Y[name], 0), (0, s, 0))


# Druckrichtung je Horn (Suche um die Winkelhalbierende Wurzel/Spitze nach kleinster Überhangfläche)
HORN_UP = {"horn_links": (0.136, 0.729, 0.671), "horn_rechts": (-0.337, -0.683, 0.648)}
HORN_BASE = 4.5          # Zapfenende so weit eben abgeschnitten: Standfläche auf dem Druckbett


def horn_up(name):
    return unit(np.array(HORN_UP[name], float))


def horn_peg(name, tol=0.0):
    """Rautenzapfen vom Wurzelkreis in den Kopf (-y außen), unten eben für das Druckbett."""
    s = 1.0 if name == "horn_links" else -1.0
    x0, z0 = HORN_PEG_XZ[name]
    c0 = np.array([x0, s * HORN_CUT_Y[name], z0])
    # Raute: Spitzen in ±x und ±z (im Kopf-Druck: Dach 45°), entlang -s*y in den Kopf
    R = np.column_stack([[1, 0, 0], [0, 0, 1], [0, -s, 0]])   # lokal x->x, y->z, z->-s*y
    if np.linalg.det(R) < 0:
        R[:, 0] = -R[:, 0]
    r = HORN_PEG_R + tol
    peg = diamond_prism(r, HORN_PEG_L + tol + 1.0).translate((0, 0, -1.0))
    return peg.transform(np.hstack([R, c0[:, None]]))


# ------------------------------------------------------------------ Maul
# Sichtbare Oberfläche = Maul der Vorlage, unverändert.  Trennung entlang der (geglätteten) Farbgrenze
# mit einer leicht konischen Wand (MUZZLE_DRAFT): Maul und Kopf schließen an der Oberfläche bündig ohne
# Spalt (keine sichtbare Wand), beim Einstecken schleift nichts.  Hinten am Maul ein Zapfen, der in eine
# Tasche im Kopf eingepresst wird (TOL_PRESS pro Seite).
MUZZLE_DRAFT = 2.0       # Grad
MUZZLE_SMOOTH = 1.0      # mm, Glättung der Farbgrenze (Treppen der Dreieckskanten)
MUZZLE_PLUG_L = 8.0      # Zapfenlänge
THREAD_D = 3.0


def _smooth_loop(uv, step=0.25, sigma=MUZZLE_SMOOTH):
    from scipy.ndimage import gaussian_filter1d
    P = np.vstack([uv, uv[:1]])
    sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.arange(0, sl[-1], step)
    Q = np.column_stack([np.interp(t, sl, P[:, 0]), np.interp(t, sl, P[:, 1])])
    return gaussian_filter1d(Q, sigma / step, axis=0, mode="wrap")


MUZZLE_CACHE = "/tmp/yarncow_build/maul_umriss.npz"
MUZZLE_OFF = 0.5         # Trennwand so weit außerhalb der beigen Silhouette


def _front_silhouette(v, f, c, m, R, d_back, lo, hi, h=0.25):
    """Raster entlang -n: Zellen, deren vorderste Fläche beige ist -> Außenumriss (u, w)."""
    import trimesh
    from scipy import ndimage
    from skimage.measure import find_contours
    L = (v - m) @ R
    ct = L[f].mean(1)
    sel = (ct[:, 0] > lo[0] - 5) & (ct[:, 0] < hi[0] + 5) & (ct[:, 1] > lo[1] - 5) & (ct[:, 1] < hi[1] + 5) & \
          (ct[:, 2] > d_back - 15)
    tm = trimesh.Trimesh(L, f[sel], process=False)
    cols = c[sel]
    us, ws = np.arange(lo[0], hi[0], h), np.arange(lo[1], hi[1], h)
    U, W = np.meshgrid(us, ws, indexing="ij")
    O = np.column_stack([U.ravel(), W.ravel(), np.full(U.size, 300.0)])
    loc, ir, it = tm.ray.intersects_location(O, np.tile([0, 0, -1.0], (len(O), 1)), multiple_hits=True)
    o = np.lexsort((-loc[:, 2], ir))
    ir, it = ir[o], it[o]
    first = np.r_[True, ir[1:] != ir[:-1]]
    FC = np.full(len(O), -1)
    FC[ir[first]] = cols[it[first]]
    mask = ndimage.binary_fill_holes((FC == C_MUZZLE).reshape(U.shape))
    lab, n = ndimage.label(mask)
    mask = lab == (np.argmax(ndimage.sum(mask, lab, range(1, n + 1))) + 1)
    cont = max(find_contours(np.pad(mask, 1).astype(float), 0.5), key=len) - 1
    return np.column_stack([lo[0] + cont[:, 0] * h, lo[1] + cont[:, 1] * h])


def muzzle_outline(v, f, c):
    """Trennebene/-richtung aus der Farbgrenze Maul/Fell, Umriss = Silhouette der beigen
    Maul-Oberfläche in Steckrichtung (auch über die Grenze hinausgewölbte Teile gehören zum Maul)."""
    if os.path.exists(MUZZLE_CACHE) and os.path.getmtime(MUZZLE_CACHE) > os.path.getmtime(SRC) and \
            os.path.getmtime(MUZZLE_CACHE) > os.path.getmtime(__file__):
        d = np.load(MUZZLE_CACHE)
        return dict(center=d["center"], n=d["n"], R=d["R"], uv=d["uv"], d_back=float(d["d_back"]),
                    d_ref=float(d["d_ref"]), d_top=float(d["d_top"]))
    ct = v[f].mean(1)
    sel = np.where((c == C_MUZZLE) & (ct[:, 0] > 30) & (np.abs(ct[:, 1]) < 45) & (ct[:, 2] > 55) & (ct[:, 2] < 125))[0]
    lab = _face_components(f, sel)
    reg = sel[lab == np.bincount(lab).argmax()]
    loops = _boundary_loops(f[reg])
    outer = max(loops, key=len)
    P = v[outer]
    m = P.mean(0)
    _, _, vt = np.linalg.svd(P - m)
    n = vt[2] if vt[2][0] > 0 else -vt[2]          # Normale nach vorn
    R = frame_from(n)
    uv0 = (P - m) @ R[:, :2]
    d = (P - m) @ n
    sil = _front_silhouette(v, f, c, m, R, d.min() - 1.0, uv0.min(0) - 8, uv0.max(0) + 8)
    uv = _smooth_loop(sil)
    if np.sum(uv[:, 0] * np.roll(uv[:, 1], -1) - np.roll(uv[:, 0], -1) * uv[:, 1]) < 0:
        uv = uv[::-1]                                 # gegen den Uhrzeigersinn
    cs = m3.CrossSection([uv.tolist()]).offset(MUZZLE_OFF, m3.JoinType.Round)
    uv = np.asarray(max(cs.to_polygons(), key=len))
    out = dict(center=m, n=n, R=R, uv=uv, d_back=d.min() - 1.0, d_ref=float(np.median(d)), d_top=d.max())
    os.makedirs(os.path.dirname(MUZZLE_CACHE), exist_ok=True)
    np.savez(MUZZLE_CACHE, **out)
    return out


def _muzzle_cs(mo, t, off=0.0):
    """Umriss in der Tiefe t (konisch um d_ref), optional versetzt."""
    k = math.tan(math.radians(MUZZLE_DRAFT)) * (t - mo["d_ref"])
    uv = mo["uv"]
    half = (uv.max(0) - uv.min(0)) / 2
    cs = m3.CrossSection([(uv * (1 + k / half)).tolist()])
    return cs.offset(off, m3.JoinType.Round) if off else cs


def _to_world(man, mo, t0):
    return man.translate((0, 0, t0)).transform(np.hstack([mo["R"], mo["center"][:, None]]))


def muzzle_taper(mo, top_extra=40.0):
    """Konischer Trennkörper von d_back bis weit vor das Maul."""
    t0, t1 = mo["d_back"], mo["d_top"] + top_extra
    uv = mo["uv"]; half = (uv.max(0) - uv.min(0)) / 2
    tn = math.tan(math.radians(MUZZLE_DRAFT))
    s0 = 1 + tn * (t0 - mo["d_ref"]) / half
    s1 = 1 + tn * (t1 - mo["d_ref"]) / half
    pr = m3.Manifold.extrude(_muzzle_cs(mo, t0), t1 - t0, scale_top=tuple((s1 / s0).tolist()))
    return _to_world(pr, mo, t0)


def muzzle_plug(mo, tol=0.0, extra=0.0):
    """Zapfen hinter dem Maul (Umriss wie die Trennwand am Grund), mit Toleranz für die Tasche."""
    L = MUZZLE_PLUG_L + extra
    pr = m3.Manifold.extrude(_muzzle_cs(mo, mo["d_back"], tol), L + 0.02)
    return _to_world(pr, mo, mo["d_back"] - L)


def muzzle_point(mo, u, w, d=0.0):
    return mo["center"] + mo["R"][:, 0] * u + mo["R"][:, 1] * w + mo["n"] * (mo["d_back"] + d)


# ------------------------------------------------------------------ Aufbau
def leg_stub_box():
    """Vorderbein-Rest vor der Schnittebene (dünner Span unten links) entfernen."""
    return m3.Manifold.cube([4.0, 21.5, 26.0]).translate((-0.5, 26.5, -1.0))


def build_parts(report=True):
    v, f, c, J = load_template()
    M = mk(v, f)
    head, comps = largest(M ^ halfspace((0, 0, 0), (1, 0, 0)))
    del M
    Om, P = ring_remnant_patch(head)
    head = largest((head - Om) + P)[0]
    if report:
        print(f"   kopf: Ringrest links durch gespiegeltes Fell ersetzt (Bereich {Om.volume() / 1000:.0f} cm³)")
    if report:
        print(f"   Kopf aus Vorlage: {head.volume() / 1000:.0f} cm³, {head.num_tri()} Dreiecke, "
              f"{comps - 1} lose Teile hinter/neben dem Schnitt verworfen")
    parts = {}
    cuts, adds = [], []

    # Augen: runde Knöpfe, Oberfläche = Augenoberfläche der Vorlage
    for name, e in eye_axes(v, f, c).items():
        a, Q = e["axis"], e["point"]
        btn = head ^ cyl(Q, a, EYE_R, e["t_base"], e["t_top"] + 3.0)
        btn, _ = largest(btn)
        parts[name] = dict(man=btn, up=a, color="schwarz", desc=f"Augenknopf Ø{2 * EYE_R:.1f} zum Einpressen")
        cuts.append(cyl(Q, a, EYE_R + TOL_PRESS, e["t_base"] - 0.3, e["t_top"] + 3.0))
        if report:
            print(f"   {name}: Ø{2 * EYE_R:.1f} mm, frei bis r={e['clear']:.2f}, Knopfhöhe {e['t_top'] - e['t_base']:.1f} mm")

    # Hörner
    regs = {}
    for name in ("horn_links", "horn_rechts"):
        reg = horn_region(name, head)
        horn, hc = largest(head ^ reg)
        horn = horn + horn_peg(name)
        up = horn_up(name)
        hv = np.asarray(horn.to_mesh().vert_properties)[:, :3] @ up
        horn = horn ^ halfspace(up * (hv.min() + HORN_BASE), up)
        parts[name] = dict(man=horn, up=up, color="beige", desc="Horn, Rautenzapfen in den Kopf gesteckt")
        regs[name] = reg
        cuts.append(horn_peg(name, TOL_PLUG))
        if report:
            print(f"   {name}: {horn.volume() / 1000:.1f} cm³ ({hc} Teile im Bereich)")

    # Maul: Vorlagenoberfläche + Zapfen nach hinten; Kopf: gleiche Trennwand + Tasche mit Presspassung
    mo = muzzle_outline(v, f, c)
    tp = muzzle_taper(mo)
    muz, mc = largest(head ^ tp)
    muz = muz + muzzle_plug(mo, -TOL_PRESS)
    t_end = float((J - muzzle_point(mo, 0, 0, 0)) @ mo["n"]) + 1.0
    muz = muz - cyl(J, -mo["n"], THREAD_D / 2, -3.0, t_end + MUZZLE_PLUG_L + 1.0, 24)
    parts["maul"] = dict(man=muz, up=mo["n"], color="beige",
                         desc="Maul (Oberfläche wie Vorlage), Zapfen in den Kopf eingepresst")
    cuts.append(tp)
    cuts.append(muzzle_plug(mo, 0.0, 0.5))
    if report:
        print(f"   maul: {muz.volume() / 1000:.1f} cm³, Ebene n={np.round(mo['n'], 3)}, "
              f"Zapfen {MUZZLE_PLUG_L:.0f} mm, Konus {MUZZLE_DRAFT:.0f}°")

    keep = m3.Manifold.batch_boolean(cuts, m3.OpType.Add)
    head = head - keep - m3.Manifold.batch_boolean(list(regs.values()), m3.OpType.Add) - leg_stub_box()
    if adds:
        head = head + m3.Manifold.batch_boolean(adds, m3.OpType.Add)
    head, hc = largest(head)
    # Fügeweg der Hörner (seitlich entlang ±y) freiräumen: der Ohr-/Fellhals unter der Hornwurzel
    # umgreift das nach außen dünner werdende Horn und würde das Einschieben sperren
    for name in regs:
        sy = 1.0 if name == "horn_links" else -1.0
        hm = parts[name]["man"]
        path = m3.Manifold.batch_boolean([hm.translate((0, sy * k, 0)) for k in np.arange(0.5, HORN_PEG_L + 4.0, 0.5)],
                                         m3.OpType.Add)
        before = head.volume()
        head = largest(head - path)[0]
        if report:
            print(f"   {name}: Fügeweg freigeräumt {before - head.volume():.0f} mm³")
    parts["kopf"] = dict(man=head, up=np.array([1.0, 0, 0]), color="holz",
                         desc="Kopf mit Fell und Ohren, Rückseite eben (x = 0)")
    if report:
        print(f"   kopf: {head.volume() / 1000:.0f} cm³, {hc - 1} Splitter entfernt (Druck mit Stützen)")
    return parts, dict(J=J, muzzle=mo)
