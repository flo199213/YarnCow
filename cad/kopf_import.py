"""Kopf aus der Vorlage cad/assets/kuh_vorlage.3mf (MakerLab "Image to 3D", farbig).

Die Kopfform samt Fell, Maul, Hörnern und Ohren bleibt unverändert; nur skaliert und in
druckbare Einzelteile zerlegt:
  - kopf          Kopf mit Ohren und Fell, hinten glatt abgeschlossen (Ebene x = 0)
  - maul          an der natürlichen Kante Maul/Fell abgetrennt (Farbgrenze, glatte Kugelunterseite
                  gehört zum Maul), Zapfen in eine Tasche eingepresst, runde Fadenöffnung in der Mundmitte
  - horn_links/rechts  Wurzel aus Querschnitten sauber neu geformt (unten gleiche Rillen wie oben,
                       wo Ohr/Fell ansetzte), Zapfen = Hornquerschnitt 1,6 mm schlanker, seitlich in
                       Steckrichtung in die Tasche gesteckt (Steckspiel), Druck schräg auf dem Zapfenende
  - auge_links/rechts  runde Knöpfe zum Einpressen (Oberfläche = Augenoberfläche der Vorlage)

Koordinaten (Ergebnis): x nach vorn (Blickrichtung), y nach links, z nach oben, mm.
Die Rückseite des Kopfes liegt in der Ebene x = 0, der Boden der Vorlage bei z = 0.

Eingriffe in die Vorlage (sonst nichts):
  - ein verdrehtes Dreieck repariert (Netz danach geschlossen)
  - der aus dem Maul hängende Wollfaden der Vorlage entfernt, die Ansatzstelle glatt geschlossen
  - Span des Vorderbeins vor der Schnittebene entfernt
  - Ringrest der Vorlage auf der linken Kopfseite durch gespiegeltes Fell der rechten Seite ersetzt
    (exakte Abstandsfelder, 6 mm weicher Übergang, keine Kante)
  - Mundmitte: Fadenansatz der Vorlage entfernt, Mundfurche neu geformt, Fadenöffnung eingeformt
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
    if os.environ.get("YC_DEBUG"):
        o = np.sort(np.delete(vol, keep))[::-1]
        print(f"      largest: {n - 1} entfernt, Summe {o.sum():.1f} mm³, größte {np.round(o[:6], 1)}")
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
# Die Vorlage hat auf der linken Kopfseite (+y) hinten einen Rest des Körperrings (glattes Band,
# x 0..17, y 28..50, z 18..122).  Nur dieses Band wird durch das gespiegelte Fell der rechten Seite
# ersetzt: exakte vorzeichenbehaftete Abstandsfelder (libigl) beider Seiten, im Bandbereich auf die
# Spiegelseite überblendet (Übergang PATCH_BLEND breit, in der Übergangszone leicht geglättet).  Am Rand
# des ersetzten Bereichs gilt exakt das Original, daher keine Kante.  Rückseite x = 0 bleibt eben.
PATCH_H = 0.2
PATCH_BOX = (-2.0, 34.0, 16.0, 66.0, 10.0, 136.0)       # x0, x1, y0, y1, z0, z1 (Rechenbereich)
PATCH_LIM = dict(x=18.0, y=50.0, z0=18.0, z1=122.0)     # Ringband
PATCH_BLEND = 6.0        # mm Übergang Original -> Spiegelfell
PATCH_CACHE = "/tmp/yarncow_build/kopf_fellpatch2.npz"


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


def _mc(field, lvl, origin, h, pad=None):
    """Marching Cubes (innen: field < lvl) -> Manifold; origin = Lage der ersten Zelle."""
    from skimage.measure import marching_cubes
    G = np.pad(field, 1, constant_values=float(field.max()) if pad is None else pad)
    v, f, _, _ = marching_cubes(G, lvl, spacing=(h, h, h))
    v = v + np.asarray(origin, float) - h
    m = mk(v, f)
    return m if m.volume() > 0 else mk(v, f[:, ::-1])


def _sdf_exact(V, F, P):
    """Exakter vorzeichenbehafteter Abstand (libigl, Vorzeichen über Windungszahl)."""
    import igl
    S, _, _, _ = igl.signed_distance(np.asarray(P, float), np.asarray(V, float), np.asarray(F, np.int64),
                                     sign_type=igl.SIGNED_DISTANCE_TYPE_FAST_WINDING_NUMBER)
    return S


def _cache_ok(path):
    return os.path.exists(path) and os.path.getmtime(path) > os.path.getmtime(SRC) and \
        os.path.getmtime(path) > os.path.getmtime(__file__)


def _save_mans(path, **mans):
    out = {}
    for k, man in mans.items():
        mm = man.to_mesh()
        out[k + "_v"] = np.asarray(mm.vert_properties)[:, :3]
        out[k + "_f"] = np.asarray(mm.tri_verts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    np.savez(path, **out)


def _load_mans(path, *keys):
    d = np.load(path)
    return [mk(d[k + "_v"], d[k + "_f"]) for k in keys]


def ring_remnant_patch(head):
    """-> (Bereich, neues Fell im Bereich) für den Ringrest auf der +y-Seite."""
    if _cache_ok(PATCH_CACHE):
        return _load_mans(PATCH_CACHE, "om", "p")
    from scipy import ndimage
    box, h, L = PATCH_BOX, PATCH_H, PATCH_LIM
    mh = head.to_mesh()
    V, F = np.asarray(mh.vert_properties)[:, :3], np.asarray(mh.tri_verts)
    A = _occupancy(head, box, h)
    B = _occupancy(head.mirror((0, 1, 0)), box, h)
    xs, ys, zs = (box[2 * i] + (np.arange(A.shape[i]) + 0.5) * h for i in range(3))
    D = ndimage.binary_opening(A & ~B, iterations=2)
    D &= (xs[:, None, None] <= L["x"]) & (ys[None, :, None] <= L["y"]) & \
         (zs[None, None, :] >= L["z0"]) & (zs[None, None, :] <= L["z1"])
    lab, n = ndimage.label(D)
    D = lab == (np.argmax(ndimage.sum(D, lab, range(1, n + 1))) + 1)
    dist = ndimage.distance_transform_edt(~D) * h
    q = np.clip((dist - 1.0) / PATCH_BLEND, 0, 1)
    W = 1 - q * q * (3 - 2 * q)

    def vsdf(O):
        return np.where(O, -(ndimage.distance_transform_edt(O) - 0.5), ndimage.distance_transform_edt(~O) - 0.5) * h
    sA, sB = vsdf(A), vsdf(B)
    near = dist <= 1.0 + PATCH_BLEND + 2.0
    G = np.stack(np.meshgrid(xs, ys, zs, indexing="ij"), -1)
    for s, my in ((sA, 1.0), (sB, -1.0)):                 # nahe der Fläche exakt statt Voxel-Näherung
        m = near & (np.abs(s) < 0.8)
        if my < 0:
            m &= W > 0
        P = G[m].copy(); P[:, 1] *= my
        s[m] = _sdf_exact(V, F, P)
    Fd = (1 - W) * sA + W * sB
    g = np.clip(6.0 * W * (1 - W), 0, 1)                 # nur in der Übergangszone glätten
    Fd = Fd + g * (ndimage.gaussian_filter(Fd, 3.0) - Fd)
    i0 = int(np.ceil((0.1 - box[0]) / h - 0.5))
    Fd[:i0] = Fd[i0][None]                                # hinter x = 0 durchziehen, dann eben schneiden
    org = (box[0] + 0.5 * h, box[2] + 0.5 * h, box[4] + 0.5 * h)
    P = _mc(Fd, 0.0, org, h) ^ halfspace((0, 0, 0), (1, 0, 0))
    Om = _mc(ndimage.gaussian_filter(dist, 1.0), 1.0 + PATCH_BLEND + 1.0, org, h)
    P = P ^ Om
    _save_mans(PATCH_CACHE, om=Om, p=P)
    return Om, P


# Ringreste seitlich hinten (beidseits): Die Vorlage hatte direkt hinter dem Kopf einen Körperring; nach dem
# Schnitt bei x = 0 blieben an den Seiten dünne, flache Klingen (|y| 33..42, z 55..95, x 0..7) mit einem
# Schlitz zum Kopf.  Sie werden nicht weggeschnitten (die Rückfläche bleibt so groß), sondern in Fell
# eingebettet: Schlitz morphologisch geschlossen und gerundet, auf der neuen Fläche senkrechte Strähnen.
BLADE_H = 0.25
BLADE_BOX = (-2.0, 24.0, 18.0, 52.0, 38.0, 108.0)          # x0, x1, |y|0, |y|1, z0, z1
BLADE_REG = (13.0, 25.0, 47.0, 46.0, 100.0)                 # Änderungen bis x, |y| von..bis, z von..bis
BLADE_CLOSE = 5.5        # Schließradius (mm)
BLADE_RAMP = 4.0         # weicher Rand des Änderungsbereichs
BLADE_CACHE = "/tmp/yarncow_build/kopf_klingen.npz"


def _ramp(u, a, b, r):
    """1 innerhalb [a, b], außerhalb über r weich auf 0."""
    q = np.clip(np.minimum(u - a, b - u) / r + 1.0, 0, 1)
    return q * q * (3 - 2 * q)


def blade_patch(head):
    """-> [(Bereich, neues Fell)] für beide Seiten."""
    if _cache_ok(BLADE_CACHE):
        d = _load_mans(BLADE_CACHE, "om0", "p0", "om1", "p1")
        return [(d[0], d[1]), (d[2], d[3])]
    from scipy import ndimage
    h = BLADE_H
    mh = head.to_mesh()
    V, F = np.asarray(mh.vert_properties)[:, :3], np.asarray(mh.tri_verts)
    out = []
    for sg in (1.0, -1.0):
        x0, x1, ya, yb, z0, z1 = BLADE_BOX
        box = (x0, x1, ya, yb, z0, z1) if sg > 0 else (x0, x1, -yb, -ya, z0, z1)
        A = _occupancy(head, box, h)
        xs, ys, zs = (box[2 * i] + (np.arange(A.shape[i]) + 0.5) * h for i in range(3))
        X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
        ay = np.abs(Y)

        def vsdf(O):
            return np.where(O, -(ndimage.distance_transform_edt(O) - 0.5),
                            ndimage.distance_transform_edt(~O) - 0.5) * h
        sA = vsdf(A)
        near = np.abs(sA) < 0.8
        sA[near] = _sdf_exact(V, F, np.stack([X[near], Y[near], Z[near]], 1))
        # Schließen (Dilatation + Erosion über Abstandsfelder), dann glätten
        r = BLADE_CLOSE
        dil = sA <= r
        sC = -(ndimage.distance_transform_edt(dil) * h - r)          # > 0 innen
        sC = ndimage.gaussian_filter(sC, 1.0 / h)
        sC = np.minimum(sC, sA)
        rx, ry0, ry1, rz0, rz1 = BLADE_REG
        W = _ramp(X, -50, rx, BLADE_RAMP) * _ramp(ay, ry0, ry1, BLADE_RAMP) * _ramp(Z, rz0, rz1, BLADE_RAMP)
        Fd = (1 - W) * sA + W * sC
        # senkrechte Strähnen auf der neu entstandenen Fläche
        rng = np.random.default_rng(11 if sg > 0 else 12)
        ph = rng.uniform(0, 2 * np.pi, 8)
        q = X * 0.8 + (ay - 30.0) * 0.6 + 0.9 * np.sin(Z / 6.5 + ph[0]) + 0.5 * np.sin(Z / 2.9 + ph[1])
        wst = 3.6
        k = np.round(q / wst); t = q / wst - k
        mm = 0.55 + 0.45 * np.cos(Z / 9.0 + ph[(k.astype(int) % 6) + 2])
        g = 0.75 * mm * np.cos(np.pi * t) ** 1.6 + 0.08 * (1 - np.cos(2 * np.pi * q / 1.1))
        W2 = W * np.clip((sA - sC) / 1.5, 0, 1)
        Fd = Fd + W2 * g
        i0 = int(np.ceil((0.1 - box[0]) / h - 0.5))
        Fd[:i0] = Fd[i0][None]
        org = (box[0] + 0.5 * h, box[2] + 0.5 * h, box[4] + 0.5 * h)
        P = _mc(Fd, 0.0, org, h) ^ halfspace((0, 0, 0), (1, 0, 0))
        Om = _mc(-W, -0.002, org, h, pad=0.0)
        out.append((Om, P ^ Om))
    _save_mans(BLADE_CACHE, om0=out[0][0], p0=out[0][1], om1=out[1][0], p1=out[1][1])
    return out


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
# Trennebene je Horn: genau dort, wo das Kopffell endet -> kein Hornrest bleibt am Kopf
HORN_CUT_Y = {"horn_links": 48.5, "horn_rechts": 39.5}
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


# Saubere Hornwurzel: Querschnitte senkrecht zur Hornmittellinie.  Je Schnitt der Abstand r(θ) der
# Hornoberfläche von der Mittellinie (Strahlen in der Schnittebene).  Gültig sind nur Winkel, an denen
# die Vorlage Hornfarbe hat (oben); wo Ohr oder Fellsträhnen ansetzen (unten, Wurzel), wird r ergänzt:
# Profil eines sauberen Schnitts (mit seinen Rillen) + glatt angepasster Versatz/Lage.  Daraus ein Loft;
# ab dem ersten rundum sauberen Abschnitt gilt wieder die Vorlage.  Der Zapfen ist der Hornquerschnitt
# an der Trennebene, gerade in Steckrichtung in den Kopf verlängert (kein eigener Zapfenkörper mehr).
HORN_NT = 360            # Winkel je Querschnitt
HORN_DS = 0.5            # Schnittabstand entlang der Mittellinie
HORN_PLUG_L = 8.0        # Zapfen (Hornquerschnitt) in den Kopf
HORN_PLUG_IN = 1.6       # Zapfen gegenüber dem Hornquerschnitt nach innen versetzt (Schulter, Wand im Kopf)
HORN_INS_S = 8.0         # Steckrichtung = mittlere Tangente der ersten 8 mm außerhalb der Trennebene
HORN_CACHE = "/tmp/yarncow_build/hoerner_loft.npz"
HORN_SHAPE_TOL = 0.8     # Abweichung vom Hornprofil, bis zu der eine fellfarbige Stelle noch Horn ist
_TH = np.linspace(0, 2 * np.pi, HORN_NT, endpoint=False)


def _rays2d(cs):
    """Erster Austritt je Strahl aus dem Ursprung der Schnittebene."""
    polys = [np.array(q) for q in cs.to_polygons()]
    E0 = np.vstack(polys); e = np.vstack([np.roll(q, -1, 0) for q in polys]) - E0
    D = np.column_stack([np.cos(_TH), np.sin(_TH)])
    den = D[:, None, 0] * e[None, :, 1] - D[:, None, 1] * e[None, :, 0]
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (E0[None, :, 0] * e[None, :, 1] - E0[None, :, 1] * e[None, :, 0]) / den
        u = (E0[None, :, 0] * D[:, None, 1] - E0[None, :, 1] * D[:, None, 0]) / den
    return np.where((t > 1e-6) & (u >= 0) & (u < 1), t, np.inf).min(1)


def horn_centerline(name):
    """Mittellinie (Spline durch HORN_LINE), Bogenlänge, parallel transportierter Rahmen."""
    from scipy.interpolate import splprep, splev
    P = np.array(HORN_LINE[name])[:, :3]
    tck, _ = splprep(P.T, s=len(P) * 0.5, k=3)
    X = np.array(splev(np.linspace(0, 1, 2000), tck)).T
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
    sa = np.arange(0, L[-1], HORN_DS)
    Xs = np.column_stack([np.interp(sa, L, X[:, k]) for k in range(3)])
    T = np.gradient(Xs, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    E1, E2 = [], []
    e2 = np.array([0, 0, 1.0])
    for t in T:
        e2 = e2 - t * (e2 @ t); e2 /= np.linalg.norm(e2)
        E1.append(np.cross(e2, t)); E2.append(e2.copy())
    return sa, Xs, T, np.array(E1), np.array(E2)


def horn_loft(name, head, v, f, c):
    """-> (Ringe [n, NT, 3] der sauberen Hornoberfläche, Mittelpunkte, Tangenten, i_clean)."""
    from scipy import ndimage
    from scipy.spatial import cKDTree
    sg = 1.0 if name == "horn_links" else -1.0
    sa, Xs, T, E1, E2 = horn_centerline(name)
    box = m3.Manifold.cube((60, 55, 100)).translate((-5, 35 if sg > 0 else -90, 120))
    Mc = head ^ box
    ct = v[f].mean(1)
    sel = (ct[:, 1] * sg > 30) & (ct[:, 2] > 115) & (ct[:, 0] < 60)
    tree, col = cKDTree(ct[sel]), c[sel]
    keep, Rw, V = [], [], []
    for i in range(len(sa)):
        if sg * Xs[i, 1] < HORN_CUT_Y[name] - 1.5:
            continue
        Rm = np.column_stack([E1[i], E2[i], T[i]])
        cs = Mc.transform(np.hstack([Rm.T, (-Rm.T @ Xs[i])[:, None]])).slice(0.0)
        if cs.is_empty():
            break
        r = _rays2d(cs)
        rr = np.where(np.isfinite(r), r, 0.0)
        P = Xs[i] + np.outer(rr * np.cos(_TH), E1[i]) + np.outer(rr * np.sin(_TH), E2[i])
        d, j = tree.query(P)
        rl = np.interp(sa[i], sa, np.interp(np.arange(len(sa)), [0, len(sa) - 1], [12.5, 4.0]))
        keep.append(i); Rw.append(rr)
        V.append(np.isfinite(r) & (col[j] == C_MUZZLE) & (d < 1.0) & (r < 1.5 * 12.5) & (r > 0.4 * min(rl, 8.0)))
    keep, Rw, V = np.array(keep), np.array(Rw), np.array(V)
    # Gültigkeit säubern (kleine Inseln/Lücken) und Rand zur Ohr-/Fellkehle nicht übernehmen
    pad = lambda A: np.concatenate([A[:, -20:], A, A[:, :20]], 1)
    Vp = ndimage.binary_closing(pad(V), structure=np.ones((3, 7)))
    Vp = ndimage.binary_opening(Vp, structure=np.ones((5, 11)))
    V = Vp[:, 20:-20] & V
    V = ndimage.binary_erosion(pad(V), structure=np.ones((5, 25)), border_value=1)[:, 20:-20]
    inv = 1 - V.mean(1)
    i_clean = next(i for i in range(len(keep)) if inv[i:i + 8].max() == 0)
    ref = Rw[i_clean:i_clean + 3].mean(0)
    B = np.column_stack([np.ones(HORN_NT), np.cos(_TH), np.sin(_TH)])
    lam = np.diag([20.0, 60.0, 60.0])

    def fit(V):
        coef = np.zeros((len(keep), 3))
        for i in range(len(keep)):
            m = V[i]
            if m.sum() > 20:
                coef[i] = np.linalg.solve(B[m].T @ B[m] + lam, B[m].T @ (Rw[i] - ref)[m])
        return ndimage.gaussian_filter1d(coef, 4, axis=0, mode="nearest")
    coef = fit(V)
    # fellbraun bemalte, aber hornförmige Wurzel (keine erhabene Strähne) gehört zum Horn: sonst blieben
    # hauchdünne Fellhäute auf dem Horn am Kopf stehen
    for _ in range(2):
        dev = Rw - (ref[None] + coef @ B.T)
        Vg = V | (np.abs(dev) < HORN_SHAPE_TOL)
        Vg = ndimage.binary_opening(pad(Vg), structure=np.ones((5, 11)))[:, 20:-20] & (V | (np.abs(dev) < HORN_SHAPE_TOL))
        coef = fit(Vg)
    V = Vg
    W = np.array([np.clip((ndimage.gaussian_filter1d(V[i].astype(float), 8, mode="wrap") - 0.5) * 2, 0, 1) * V[i]
                  for i in range(len(keep))])
    Rf = W * Rw + (1 - W) * (ref[None] + coef @ B.T)
    sm = ndimage.gaussian_filter1d(Rf, 2, axis=0, mode="nearest")
    Rf = W * Rf + (1 - W) * sm
    Rf = ndimage.gaussian_filter(pad(Rf), (1.0, 1.5), mode="nearest")[:, 20:-20]
    n = min(len(keep), i_clean + 16)
    idx = keep[:n]
    # Ende des Lofts: an der Übergabe zur Vorlage minimal größer (deckt deren Schnittfläche), danach
    # taucht er unter die Vorlagenoberfläche -> keine Stufe, keine Linie
    Rf = Rf[:n] + np.interp(np.arange(n), [n - 9, n - 1], [0.05, -0.3])[:, None]
    rings = Xs[idx, None, :] + Rf[:, :, None] * (np.cos(_TH)[None, :, None] * E1[idx, None, :]
                                                 + np.sin(_TH)[None, :, None] * E2[idx, None, :])
    return rings, Xs[idx], T[idx], i_clean


def ring_loft(rings, ctr, dr=0.0):
    """Geschlossener Körper aus Ringen (gleiche Punktzahl), Ringe radial um dr versetzt."""
    if dr:
        rings = rings + dr * (rings - ctr[:, None, :]) / np.linalg.norm(rings - ctr[:, None, :], axis=2)[:, :, None]
    n, nt = rings.shape[:2]
    Vv = np.vstack([rings.reshape(-1, 3), ctr[0], ctr[-1]])
    j = np.arange(nt); j1 = (j + 1) % nt
    F = []
    for i in range(n - 1):
        a, b = i * nt, (i + 1) * nt
        F.append(np.column_stack([a + j, b + j, b + j1])); F.append(np.column_stack([a + j, b + j1, a + j1]))
    c0, c1 = n * nt, n * nt + 1
    F.append(np.column_stack([np.full(nt, c0), j, j1]))
    F.append(np.column_stack([np.full(nt, c1), (n - 1) * nt + j1, (n - 1) * nt + j]))
    F = np.vstack(F)
    man = mk(Vv, F)
    return man if man.volume() > 0 else mk(Vv, F[:, ::-1])


def _cut_frame(name):
    """Kopfsystem -> Trennebenen-System (x', y') in der Ebene y = ±HORN_CUT_Y, z' in den Kopf."""
    sg = 1.0 if name == "horn_links" else -1.0
    A = np.array([[sg, 0, 0, 0], [0, 0, 1, 0], [0, -sg, 0, HORN_CUT_Y[name]]], float)   # det = +1
    Ainv = np.linalg.inv(np.vstack([A, [0, 0, 0, 1]]))[:3]
    return A, Ainv


def horn_plug(name, horn_vis, ins, off=0.0, L=HORN_PLUG_L):
    """Hornquerschnitt an der Trennebene, um off versetzt, L tief in Steckrichtung ins in den Kopf."""
    A, Ainv = _cut_frame(name)
    cs = horn_vis.transform(A).slice(-0.02)
    if off:
        cs = cs.offset(off, m3.JoinType.Round)
    d = A[:, :3] @ ins                      # Steckrichtung im Ebenensystem (z' > 0)
    pr = m3.Manifold.extrude(cs, L + 0.05).translate((0, 0, -0.05))
    shear = np.array([[1, 0, d[0] / d[2], 0], [0, 1, d[1] / d[2], 0], [0, 0, 1, 0]], float)
    return pr.transform(shear).transform(Ainv)


HORN_FLAT = 0.6          # Horn unten so weit eben angeschnitten (Druckfläche, waagrecht)
# Kragen um den Hornansatz: alles Kopfmaterial (über dem Horn liegende Strähnenreste der Vorlage)
# bis HORN_COLLAR radial um den Hornquerschnitt und HORN_COLLAR_L nach außen wird entfernt, aber erst
# ab HORN_COLLAR_DZ über der Standfläche, damit die Ohren unter dem Horn unberührt bleiben
HORN_COLLAR = 10.0
HORN_COLLAR_L = 20.0
HORN_COLLAR_DZ = 2.5


def horn_plug_flat(name, horn_vis, ins, off, L, zg):
    """Zapfen wie horn_plug, aber unten bis zur ebenen Standfläche z = zg (Druck ohne Überhang)."""
    p = horn_plug(name, horn_vis, ins, off, L)
    return (p + p.translate((0, 0, off))) ^ halfspace((0, 0, zg), (0, 0, 1))


# ------------------------------------------------------------------ Maul
# Steckrichtung n: Normale der Ebene durch die Farbgrenze Maul/Fell (nach vorn).  Lokales System
# (u, w, t) = (quer, hoch, entlang n).  Trennung so, dass die sichtbare Naht genau auf der natürlichen
# Kante liegt und das Maul trotzdem gerade nach vorn herausgezogen werden kann:
#   - Jeder Innenpunkt bekommt die Farbe der nächstgelegenen Oberfläche (Nüstern-/Mundtaschen und die
#     glatte Kugelunterseite über dem Luftspalt zählen zum Maul, auch wo die Vorlage sie braun bemalt hat).
#   - Je Strahl entlang n gehört alles vor der hintersten "Fell"-Stelle zum Maul (Höhenfeld D(u, w)),
#     innerhalb der projizierten Farbgrenze höchstens bis zur Rückwand d_back.  So liegt nie Kopf vor dem
#     Maul -> steckbar; seitlich ist die Trennwand die Projektion der Farbgrenze (exakt, kein Konus).
#   - Hinter der Rückwand ein Zapfen (Farbgrenze um MUZZLE_PLUG_IN nach innen versetzt), eingepresst.
#   - Wand des Mauls ab 1,6 mm hinter der Naht MUZZLE_WALL_TOL zurückgesetzt (schleift nicht), an der
#     Naht selbst exakt (kein sichtbarer Spalt).
# Mund: Der Fadenansatz der Vorlage (ausgefranste Scheibe, außermittig) wird entfernt, indem die
# Mundfurche zwischen zwei sauberen Querschnitten links/rechts neu gelofted wird (Mittellinie als
# Hermite-Kurve, nur in der Höhe ausgerichtet); in der Maulmitte eine runde Öffnung mit weich
# gerundetem Rand (Fadenauslass), dahinter der Fadenkanal durch Maul und Zapfen.
MUZZLE_PLUG_L = 8.0      # Zapfenlänge
MUZZLE_PLUG_IN = 3.0     # Zapfen gegenüber der Farbgrenze nach innen
MUZZLE_WALL_TOL = 0.25   # Wandrücksprung hinter der Naht
MUZZLE_SKIN = 1.0        # Fellhaut, die vor einer Fell-Austrittsfläche am Kopf bleibt
MUZZLE_CONE_K = 1.2      # Rückseite: Anstieg vom Zapfenrand (1.2 = 40° Überhang beim Druck entlang n)
MUZZLE_CONE_SKIN = 1.2   # Mindestabstand der Rückseiten-Schräge zu jeder Fellfläche
MUZZLE_H = 0.2           # Raster der Trennwerkzeuge
MOUTH_LOFT = (-12.0, 3.5)  # u-Bereich der neu geformten Mundfurche
MOUTH_U = -1.0           # Mundmitte (zwischen Nüstern und Mundwinkeln)
THREAD_D = 3.2           # Fadenöffnung
MOUTH_FILLET = 1.0       # Rundung des Öffnungsrands
MUZZLE_CACHE = "/tmp/yarncow_build/maul_trennung3.npz"
BEIGE_SET = (C_MUZZLE, 4, C_STRAND)     # 4 = Nüstern/Mundfurche bemalt, 5 = Fadenansatz


def _resample(P, step):
    Q = np.vstack([P, P[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q[:, :2], axis=0), axis=1))]
    t = np.arange(0, s[-1], step)
    return np.column_stack([np.interp(t, s, Q[:, k]) for k in range(Q.shape[1])])


def muzzle_frame(v, f, c):
    """Farbgrenze Maul/Fell -> Mitte m, Steckrichtung n, Basis R (u, w, n) und Grenzlinie lokal."""
    from scipy.ndimage import gaussian_filter1d
    ct = v[f].mean(1)
    sel = np.where((c == C_MUZZLE) & (ct[:, 0] > 30) & (np.abs(ct[:, 1]) < 45) & (ct[:, 2] > 55) & (ct[:, 2] < 125))[0]
    lab = _face_components(f, sel)
    reg = sel[lab == np.bincount(lab).argmax()]
    outer = max(_boundary_loops(f[reg]), key=len)
    P = v[outer]
    m = P.mean(0)
    _, _, vt = np.linalg.svd(P - m)
    n = vt[2] if vt[2][0] > 0 else -vt[2]
    R = frame_from(n)
    CL = gaussian_filter1d(_resample((P - m) @ R, 0.05), 0.35 / 0.05, axis=0, mode="wrap")
    if np.sum(CL[:, 0] * np.roll(CL[:, 1], -1) - np.roll(CL[:, 0], -1) * CL[:, 1]) < 0:
        CL = CL[::-1]
    return dict(center=m, n=n, R=R, cl=CL, d_back=float(CL[:, 2].min() - 1.2))


def _to_world(mo, P):
    return mo["center"] + np.asarray(P) @ mo["R"].T


def muzzle_tools(v, f, c, mo, head=None):
    """Trennwerkzeuge (Höhenfelder entlang n): T = Maul (Wand hinter der Naht zurückgesetzt),
    H = Aussparung im Kopf."""
    if _cache_ok(MUZZLE_CACHE):
        return _load_mans(MUZZLE_CACHE, "T", "H")
    import trimesh
    from matplotlib.path import Path
    from scipy import ndimage
    from scipy.spatial import cKDTree
    R, m, h = mo["R"], mo["center"], MUZZLE_H
    uvs, tcs, d_back = mo["cl"][:, :2], mo["cl"][:, 2], mo["d_back"]
    L = (v - m) @ R
    (umin, wmin), (umax, wmax) = uvs.min(0) - 3, uvs.max(0) + 3
    gu, gw = np.arange(umin, umax, h), np.arange(wmin, wmax, h)
    GU, GW = np.meshgrid(gu, gw, indexing="ij"); nu, nw = GU.shape
    pts = np.column_stack([GU.ravel(), GW.ravel()])
    inC = Path(uvs).contains_points(pts).reshape(GU.shape)
    dd, ii = cKDTree(uvs).query(pts)
    sdC = np.where(inC.ravel(), -dd, dd).reshape(GU.shape)
    tcn = tcs[ii].reshape(GU.shape)
    ct = L[f].mean(1)
    sel = (ct[:, 0] > umin - 5) & (ct[:, 0] < umax + 5) & (ct[:, 1] > wmin - 5) & (ct[:, 1] < wmax + 5) & (ct[:, 2] > d_back - 40)
    selidx = np.where(sel)[0]
    cols = c[sel].copy()
    tm = trimesh.Trimesh(L, f[sel], process=False)
    O = np.column_stack([pts, np.full(len(pts), 300.0)])
    loc, ir, it = tm.ray.intersects_location(O, np.tile([0, 0, -1.0], (len(O), 1)), multiple_hits=True)

    def hitlists():
        H = {}
        for r, t, ff in zip(ir, loc[:, 2], it):
            H.setdefault(r, []).append((t, cols[ff]))
        out = {}
        for r, hs in H.items():
            q = []
            for a in sorted(hs, key=lambda a: -a[0]):
                if not q or abs(q[-1][0] - a[0]) > 1e-4:
                    q.append(a)
            out[r] = q
        return out
    # glatte Kugelunterseite über dem Luftspalt (in der Vorlage teils braun bemalt) -> Maul
    Hq = hitlists()
    sdf_ = sdC.ravel()
    LD = np.full((nu * nw, 2), np.nan)
    for r, q in Hq.items():
        if len(q) < 3 or sdf_[r] > 3.0 or q[2][1] in BEIGE_SET or q[1][0] - q[2][0] < 0.08:
            continue
        if q[0][1] in BEIGE_SET and q[1][1] not in BEIGE_SET:
            LD[r, 0] = q[1][0]
        elif q[0][1] not in BEIGE_SET and sdf_[r] > 0 and q[0][0] - q[1][0] > 2.0:
            LD[r] = (q[0][0], q[1][0])
    LD = LD.reshape(nu, nw, 2)
    cu = np.round((ct[selidx, 0] - gu[0]) / h).astype(int); cw = np.round((ct[selidx, 1] - gw[0]) / h).astype(int)
    okc = (cu >= 0) & (cu < nu) & (cw >= 0) & (cw < nw) & ~np.isin(cols, BEIGE_SET)
    hit = np.zeros(len(selidx), bool)
    for du in range(-3, 4):
        for dw in range(-3, 4):
            uu, ww = np.clip(cu + du, 0, nu - 1), np.clip(cw + dw, 0, nw - 1)
            for k in range(2):
                hit |= okc & (np.abs(LD[uu, ww, k] - ct[selidx, 2]) < 1.0)
    cols[hit] = C_MUZZLE
    cc = c.copy(); cc[selidx[hit]] = C_MUZZLE
    Hq = hitlists()
    # Farbe der nächstgelegenen Oberfläche; Taschen weit innerhalb der Grenze gehören zum Maul
    fs = sel & (ct[:, 2] > d_back - 15)
    dfc, _ = cKDTree(uvs).query(ct[fs][:, :2])
    deep = Path(uvs).contains_points(ct[fs][:, :2]) & (dfc > 4.0)
    tree = cKDTree(ct[fs]); beige = np.isin(cc[fs], BEIGE_SET) | deep
    cand = [(r, q) for r, q in Hq.items() if len(q) >= 2 and q[0][1] in BEIGE_SET]
    tz = np.arange(d_back, 60, 0.1)
    PR, PT = [], []
    for r, q in cand:
        qt = np.array([a[0] for a in q])
        tt = tz[tz < qt[0]]
        tt = tt[(np.searchsorted(-qt, -tt) % 2) == 1]
        PR.append(np.full(len(tt), r)); PT.append(tt)
    PR, PT = np.concatenate(PR), np.concatenate(PT)
    _, ix = tree.query(np.column_stack([pts[PR], PT]), workers=-1)
    fur = ~beige[ix]
    Dmax = np.full(nu * nw, -1e9); np.maximum.at(Dmax, PR[fur], PT[fur])
    Dm = np.full(nu * nw, np.nan)
    Ftop = np.full(nu * nw, np.nan)
    for r, q in cand:
        Ftop[r] = q[0][0]
        cin = inC.flat[r]
        D = Dmax[r] + 0.15 if Dmax[r] > -1e8 else (d_back if cin else q[1][0] - 1.0)
        if sdf_[r] <= 3.0 and len(q) >= 3 and q[1][0] > d_back and q[1][0] - q[2][0] >= 0.08 and q[2][1] not in BEIGE_SET:
            D = min(D, 0.5 * (q[1][0] + q[2][0]))          # Kugel über dem Luftspalt ganz zum Maul
        if cin:
            D = max(D, d_back)
        if D < q[0][0] - 0.6:
            Dm[r] = D
    Dm = Dm.reshape(GU.shape)
    dom = ndimage.binary_opening(~np.isnan(Dm) | inC, iterations=1) | inC
    Dm = Dm[tuple(ndimage.distance_transform_edt(np.isnan(Dm), return_distances=False, return_indices=True))]
    Ds = ndimage.gaussian_filter(Dm, 3.0)
    # Boden der Rückwand: ab dem Zapfenrand ansteigend statt flach (kein waagrechter Absatz)
    floor = np.minimum(d_back + MUZZLE_CONE_K * np.maximum(0.0, sdC + MUZZLE_PLUG_IN + TOL_PRESS + 0.8),
                       np.maximum(tcn - 1.5, d_back))
    Dm = np.where(inC, np.maximum(Ds, floor), Ds)
    # außerhalb der Grenze ebenso, aber mindestens 1,2 mm Wand hinter der sichtbaren Vorderfläche
    Ft = Ftop.reshape(GU.shape)
    cap = np.where(np.isnan(Ft), -1e9, Ft - 1.2)
    floor_o = np.minimum(d_back + MUZZLE_CONE_K * np.maximum(0.0, sdC + MUZZLE_PLUG_IN + TOL_PRESS + 0.8), cap)
    Dm = np.where(~inC & (sdC < 6.0), np.maximum(Dm, floor_o), Dm)
    # Rückseite ohne Stützen druckbar (Druckrichtung n): vom Zapfenrand 45°-Schräge bis zur Rückwand,
    # nur so tief, wie das Innere des Kopfes reicht (>= MUZZLE_CONE_SKIN unter jeder Außenfläche)
    Dcone = d_back + MUZZLE_CONE_K * np.maximum(0.0, sdC + MUZZLE_PLUG_IN + TOL_PRESS + 0.8)
    Dlim = Dm.copy()
    if head is not None:
        cand2 = np.flatnonzero(((Dcone < Dm - 0.05) & (sdC < 12.0)).ravel())
        ts = np.arange(0.0, 40.0, 0.2)
        TT = Dm.ravel()[cand2][:, None] - ts[None, :]
        live = TT >= np.maximum(Dcone.ravel()[cand2][:, None], d_back) - 0.2
        ri, ki = np.nonzero(live)
        P = np.column_stack([pts[cand2[ri]], TT[ri, ki]])
        hm = head.to_mesh()
        HV, HF = np.asarray(hm.vert_properties)[:, :3], np.asarray(hm.tri_verts)
        S = np.full(TT.shape, 1e3)
        S[ri, ki] = _sdf_exact((HV - m) @ R, HF, P)
        bad = (S > -MUZZLE_CONE_SKIN) & live
        first = np.where(bad.any(1), bad.argmax(1), live.sum(1))   # erste unzulässige Probe
        lim = Dm.ravel()[cand2] - np.maximum(first - 1, 0) * 0.2
        Dl = Dlim.ravel(); Dl[cand2] = lim; Dlim = Dl.reshape(GU.shape)
        Dlim = ndimage.maximum_filter(Dlim, size=5)
    Dm0 = Dm.copy()
    Dm = np.maximum(np.minimum(Dm, Dcone), np.minimum(Dm, Dlim))
    # über dem Zapfen (Tasche im Kopf, Versatz -MUZZLE_PLUG_IN) liegt die Rückwand bündig auf d_back,
    # sonst bliebe dort Kopfmaterial vor dem Zapfen stehen und das Maul ließe sich nicht einschieben
    Dm = np.where(sdC <= -MUZZLE_PLUG_IN, d_back, Dm)
    if os.environ.get("YC_DEBUG"):
        np.savez("/tmp/yarncow_build/cone_dbg.npz", Dm0=Dm0, Dm=Dm, Dlim=Dlim, Dcone=Dcone, sdC=sdC, d_back=d_back)
        print(f"      Rückseite: {np.sum(Dm < Dm0 - 0.05)} Spalten abgesenkt, Dlim<Dm0 in {np.sum(Dlim < Dm0 - 0.05)}")
    Rg = dom & ~inC
    sdRg = np.where(Rg, -ndimage.distance_transform_edt(Rg), ndimage.distance_transform_edt(~Rg)) * h - 0.5 * h
    sdD = np.minimum(sdC, sdRg)
    gt = np.arange(d_back - 1.0, d_back + 70, h)

    def tool(tol):
        Fd = np.empty(GU.shape + (len(gt),), np.float32)
        for k, t in enumerate(gt):
            g = np.where(inC, tol * np.clip((tcn - 0.6 - t) / 1.0, 0, 1), 0)
            Fd[:, :, k] = np.maximum(sdD + g, Dm - t) + 1e-4
        from skimage.measure import marching_cubes
        G = np.pad(Fd, 1, constant_values=1e3)
        vv, ff, _, _ = marching_cubes(G, 0.0, spacing=(h, h, h))
        W = _to_world(mo, vv + np.array([gu[0], gw[0], gt[0]]) - h)
        man = mk(W, ff)
        return man if man.volume() > 0 else mk(W, ff[:, ::-1])
    T, H = tool(MUZZLE_WALL_TOL), tool(0.0)
    _save_mans(MUZZLE_CACHE, T=T, H=H)
    return T, H


def muzzle_plug(mo, off, L):
    """Zapfen hinter der Rückwand: Farbgrenze um off versetzt, Länge L nach hinten."""
    cs = m3.CrossSection([mo["cl"][::4, :2].tolist()])
    cs = cs.offset(off, m3.JoinType.Round)
    pr = m3.Manifold.extrude(cs, L + 0.05).translate((0, 0, mo["d_back"] - L))
    return pr.transform(np.hstack([mo["R"], mo["center"][:, None]]))


def muzzle_mouth(muz, mo):
    """Mundfurche in der Mitte neu loften (Fadenansatz der Vorlage weg), runde Öffnung mit weich
    gerundetem Rand in der Maulmitte, Fadenkanal nach hinten.  -> (Maul, Öffnungsmitte)"""
    import trimesh
    from scipy import ndimage
    R, m, h = mo["R"], mo["center"], 0.08
    UA, UB = MOUTH_LOFT
    mm = muz.to_mesh()
    V, F = np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts).astype(np.int64)
    tl = trimesh.Trimesh((V - m) @ R, F, process=False)

    def groove_c(u):                       # tiefste Stelle der Furche im Querschnitt u
        ws = np.arange(-11.5, -4.5, 0.05)
        O = np.column_stack([np.full(len(ws), u), ws, np.full(len(ws), 100.0)])
        loc, ir, _ = tl.ray.intersects_location(O, np.tile([0, 0, -1.0], (len(O), 1)), multiple_hits=False)
        T = np.full(len(ws), np.inf); T[ir] = loc[:, 2]
        j = int(np.argmin(T)); return np.array([ws[j], T[j]])
    ca, cb = groove_c(UA), groove_c(UB)
    ma, mb = (ca - groove_c(UA - 0.8)) / 0.8, (groove_c(UB + 0.8) - cb) / 0.8

    def cline(u):
        s = (u - UA) / (UB - UA); Lr = UB - UA
        return (2 * s**3 - 3 * s**2 + 1) * ca + (s**3 - 2 * s**2 + s) * Lr * ma + \
            (-2 * s**3 + 3 * s**2) * cb + (s**3 - s**2) * Lr * mb
    W0, W1, T0, T1 = -14.0, -2.0, 3.0, 25.0
    gu, gw, gt = np.arange(UA, UB + h / 2, h), np.arange(W0, W1, h), np.arange(T0, T1, h)
    GG = np.stack(np.meshgrid(gu, gw, gt, indexing="ij"), -1)
    S = _sdf_exact(V, F, _to_world(mo, GG.reshape(-1, 3))).reshape(GG.shape[:3])
    Wg, Tg = np.meshgrid(gw, gt, indexing="ij")
    Fl = np.empty_like(S)
    for i, u in enumerate(gu):
        s = (u - UA) / (UB - UA); cu = cline(u)
        acc = 0
        for Sx, cx, wt in ((S[0], ca, 1 - s), (S[-1], cb, s)):
            dw = cu[0] - cx[0]                    # nur in der Höhe ausrichten, Vorderfläche bleibt
            acc = acc + wt * ndimage.map_coordinates(Sx, [(Wg - dw - W0) / h, (Tg - T0) / h], order=1, mode="nearest")
        Fl[i] = acc
    Fl = ndimage.gaussian_filter(Fl, 0.4 / h)
    ch = cline(MOUTH_U); ch[1] = np.interp(MOUTH_U, [UA, UB], [ca[1], cb[1]])
    Pl = GG - np.array([MOUTH_U, ch[0], ch[1]])
    rad = np.linalg.norm(Pl[..., :2], axis=-1)
    cyl = THREAD_D / 2 - rad
    k = MOUTH_FILLET
    hh = np.clip(0.5 + 0.5 * (cyl - Fl) / k, 0, 1)
    Fm = cyl * hh + Fl * (1 - hh) + k * hh * (1 - hh)          # weiche Subtraktion: gerundeter Rand
    cl = np.array([cline(u) for u in gu])
    dW = GG[..., 1] - cl[:, 0, None, None]
    dT = GG[..., 2] - cl[:, 1, None, None]
    AW, AT, FALL = 3.4, 16.0, 1.5
    dT = np.where(dT > 0, dT / AT * AW, dT)
    q = np.clip((np.sqrt(dW**2 + dT**2) - AW) / FALL, 0, 1); Wt = 1 - q * q * (3 - 2 * q)
    du = np.minimum(GG[..., 0] - UA, UB - GG[..., 0]); qq = np.clip(du / 3.0, 0, 1); Wt *= qq * qq * (3 - 2 * qq)
    Fb = (1 - Wt) * S + Wt * Fm
    from skimage.measure import marching_cubes
    org = np.array([UA, W0, T0])
    vv, ff, _, _ = marching_cubes(np.pad(Fb, 1, constant_values=1.0), 0.0, spacing=(h, h, h))
    Pm = mk(_to_world(mo, vv + org - h), ff); Pm = Pm if Pm.volume() > 0 else mk(_to_world(mo, vv + org - h), ff[:, ::-1])
    vo, fo, _, _ = marching_cubes(np.pad(-ndimage.gaussian_filter(Wt, 1.0), 1, constant_values=0.0), -0.002, spacing=(h, h, h))
    Om = mk(_to_world(mo, vo + org - h), fo); Om = Om if Om.volume() > 0 else mk(_to_world(mo, vo + org - h), fo[:, ::-1])
    muz = largest((muz - Om) + (Pm ^ Om))[0]
    Hc = _to_world(mo, np.array([MOUTH_U, ch[0], ch[1]]))
    n = mo["n"]
    t_end = (ch[1] - (mo["d_back"] - MUZZLE_PLUG_L)) + 2.0
    chan = m3.Manifold.cylinder(t_end, THREAD_D / 2, THREAD_D / 2, 48).transform(
        np.hstack([frame_from(-n), (Hc - n * 1.5)[:, None]]))
    return muz - chan, Hc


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
    for Om, P in blade_patch(head):
        head = largest((head - Om) + P)[0]
    if report:
        print("   kopf: Ringklingen seitlich hinten in Fell eingebettet")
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

    # Hörner: Wurzel sauber neu geformt (Loft), Zapfen = Hornquerschnitt in Steckrichtung verlängert
    regs, sweeps = {}, []
    ENDS = HORN_CACHE.replace(".npz", "_ende.npy")
    hl = _load_mans(HORN_CACHE, "horn_links", "horn_rechts", "tol_links", "tol_rechts") \
        if _cache_ok(HORN_CACHE) and os.path.exists(ENDS) else None
    if hl is None:
        lofts, ends = {}, []
        for name in ("horn_links", "horn_rechts"):
            rings, ctr, tng, ic = horn_loft(name, head, v, f, c)
            lofts[name] = (ring_loft(rings, ctr), ring_loft(rings, ctr, TOL_PLUG))
            ends.append(ctr[-1])
        np.save(ENDS, np.array(ends))
        _save_mans(HORN_CACHE, horn_links=lofts["horn_links"][0], horn_rechts=lofts["horn_rechts"][0],
                   tol_links=lofts["horn_links"][1], tol_rechts=lofts["horn_rechts"][1])
        hl = [lofts["horn_links"][0], lofts["horn_rechts"][0], lofts["horn_links"][1], lofts["horn_rechts"][1]]
    for k, name in enumerate(("horn_links", "horn_rechts")):
        sg = 1.0 if name == "horn_links" else -1.0
        lo, lot = hl[k], hl[k + 2]
        # Vorlage ab dem Ende des Lofts (dort rundum sauberes Horn)
        sa, Xs, T, _, _ = horn_centerline(name)
        ie = int(np.argmin(np.linalg.norm(Xs - np.load(ENDS)[k], axis=1))) - 8   # 4 mm vor dem Loftende
        tip_half = halfspace(Xs[ie], T[ie])
        reg = horn_region(name, head)
        tip = largest(head ^ reg ^ tip_half)[0]
        cutp = halfspace((0, sg * HORN_CUT_Y[name], 0), (0, sg, 0))
        vis0 = largest((lo + tip) ^ cutp)[0]
        ins = np.array([0.0, -sg, 0.0])                     # waagrecht in den Kopf
        zg = vis0.bounding_box()[2] + HORN_FLAT             # Standfläche: Horn unten leicht flach
        flat = halfspace((0, 0, zg), (0, 0, 1))
        vis = largest(vis0 ^ flat)[0]
        horn = vis + horn_plug_flat(name, vis, ins, -HORN_PLUG_IN, HORN_PLUG_L, zg)
        parts[name] = dict(man=horn, up=np.array([0.0, 0.0, 1.0]), color="beige", ins=ins,
                           desc="Horn gerade getrennt, unten flach (Druckfläche), waagrecht in den Kopf gesteckt")
        # Kopf: ganzer Hornraum weg (keine Hornreste), Zapfentasche, Fügeweg waagrecht,
        # Kragen um den Hornansatz (fellfremde Reste direkt am Horn)
        vt = (lot ^ cutp) + (tip ^ cutp)
        flat_t = halfspace((0, 0, zg - TOL_PLUG), (0, 0, 1))
        pocket = horn_plug_flat(name, vis, ins, -HORN_PLUG_IN + TOL_PLUG, HORN_PLUG_L + 0.5, zg - TOL_PLUG)
        A, Ainv = _cut_frame(name)
        cs0 = vis.transform(A).slice(-0.02)
        collar = m3.Manifold.batch_boolean([
            m3.Manifold.extrude(cs0.offset(o, m3.JoinType.Round), HORN_COLLAR_L).translate((0, 0, -HORN_COLLAR_L - 0.02))
            .transform(Ainv) ^ halfspace((0, 0, z_), (0, 0, 1))
            for o, z_ in ((0.6, zg - TOL_PLUG), (HORN_COLLAR, zg + HORN_COLLAR_DZ))], m3.OpType.Add)
        regs[name] = vt + (reg ^ tip_half) + collar
        vtf = vt ^ flat_t
        sweeps.append(m3.Manifold.batch_boolean([vtf.translate(-ins * k_) for k_ in np.arange(0.5, HORN_PLUG_L + 1.01, 0.5)]
                                                + [pocket], m3.OpType.Add))
        if report:
            print(f"   {name}: {horn.volume() / 1000:.1f} cm³, Trennebene |y|={HORN_CUT_Y[name]:.1f}, "
                  f"Standfläche z={zg:.1f} ({HORN_FLAT:.1f} mm über dem tiefsten Hornpunkt), "
                  f"Kragen {collar.volume():.0f} mm³")

    # Maul: an der natürlichen Kante getrennt (Höhenfeld-Werkzeuge entlang n), Zapfen eingepresst,
    # Mund neu geformt mit runder Fadenöffnung in der Maulmitte
    mo = muzzle_frame(v, f, c)
    T, H = muzzle_tools(v, f, c, mo, head)
    muz, mc = largest(head ^ T)
    muz = muz + muzzle_plug(mo, -MUZZLE_PLUG_IN - TOL_PRESS, MUZZLE_PLUG_L)
    muz, Hc = muzzle_mouth(muz, mo)
    parts["maul"] = dict(man=muz, up=mo["n"], color="beige",
                         desc="Maul an der natürlichen Kante getrennt, Zapfen in den Kopf eingepresst, "
                              f"Fadenöffnung Ø{THREAD_D:.1f} in der Mundmitte")
    cuts.append(H)
    cuts.append(muzzle_plug(mo, -MUZZLE_PLUG_IN, MUZZLE_PLUG_L + 0.5))
    if report:
        print(f"   maul: {muz.volume() / 1000:.1f} cm³, Steckrichtung n={np.round(mo['n'], 3)}, "
              f"Zapfen {MUZZLE_PLUG_L:.0f} mm, Fadenöffnung bei {np.round(Hc, 1)}")

    keep = m3.Manifold.batch_boolean(cuts, m3.OpType.Add)
    head = head - keep - m3.Manifold.batch_boolean(list(regs.values()), m3.OpType.Add) - leg_stub_box()
    if adds:
        head = head + m3.Manifold.batch_boolean(adds, m3.OpType.Add)
    head = head - m3.Manifold.batch_boolean(sweeps, m3.OpType.Add)
    head, hc = largest(head)
    parts["kopf"] = dict(man=head, up=np.array([1.0, 0, 0]), color="holz",
                         desc="Kopf mit Fell und Ohren, Rückseite eben (x = 0)")
    if report:
        print(f"   kopf: {head.volume() / 1000:.0f} cm³, {hc - 1} Splitter entfernt (Druck mit Stützen)")
    return parts, dict(J=J, muzzle=mo, mouth=Hc)
