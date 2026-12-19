"""Hinterkopf: gerade Extrusionen (Band unten am Rücken, Ausläufe seitlich) zu Fell mit Strähnenspitzen umformen.

Aufruf: blender -b --python-exit-code 1 -P hinterkopf_fell.py -- <ein.stl> <aus.stl>

Vorgehen (rein abtragend, exakte Boolesche Schnittmenge in Blender):
  1. Außenradius des Originals r(θ, z) über Umlaufwinkel θ (um eine senkrechte Achse vor der Schnittebene) und Höhe.
  2. Strähnen aus den Rillen des Profils am Bandansatz (Z_TOP). Jede Strähne läuft mit eigener Länge in eine
     Spitze aus und rollt nach innen ein; darunter eine zweite, versetzte Fellschicht mit eigenen Spitzen.
  3. Schneidkörper = Höhenfeld r(θ, z) + Verschiebung; oberhalb Z_TOP unbegrenzt. Original ∩ Schneidkörper.
Fest bleiben: Ebene x = 0 mit Umriss (Verschiebung läuft zur Ebene hin auf null aus), Decke und Wände des
Ausschnitts (werden nur aus dem Original übernommen), Bohrungen (oberhalb des Arbeitsbereichs)."""
import bpy, bmesh, sys, math, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib

a = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = a[0], a[1]
Z_TOP = 147.5          # Oberkante der geraden Extrusion
Z_DECKE = 142.0        # Decke des Ausschnitts (fest)
Y_WAND = 32.3          # Wände des Ausschnitts (fest)
CX, CY = 3.0, 4.6      # Achse für den Umlaufwinkel (vor der Schnittebene x = 0)
DT, DZ = 0.15, 0.25    # Rasterweite Winkel (°) / Höhe (mm)
U_TIEF = 1.4           # Tiefe der unteren Fellschicht
CURL = 1.2             # Einrollen der Spitzen
KRONE = 0.4            # Wölbung je Strähne (Rille zwischen den Strähnen)
HAAR, HAAR_ABST = 0.3, 1.1   # feine Haarrillen: Tiefe / Abstand (mm)
MAXT = 0.8             # größte Abtragtiefe (nur Oberflächenstruktur)
TOL = 0.12             # Zugabe, damit unveränderte Bereiche nicht angeschnitten werden
SEED = int(os.environ.get("SEED", "7"))

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.wm.stl_import(filepath=SRC)
ob = bpy.context.selected_objects[0]
bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
# Splitter (Null-Volumen-Körper aus der STEP) entfernen: alles außer der größten zusammenhängenden Komponente
seen = set(); comps = []
for f in bm.faces:
    if f in seen:
        continue
    st = [f]; seen.add(f); c = []
    while st:
        g = st.pop(); c.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h not in seen:
                    seen.add(h); st.append(h)
    comps.append(c)
comps.sort(key=lambda c: -sum(f.calc_area() for f in c))
for c in comps[1:]:
    bmesh.ops.delete(bm, geom=c, context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
print("Splitter entfernt:", len(comps) - 1, "| nicht-manifold:", sum(1 for e in bm.edges if not e.is_manifold))
bvh = BVHTree.FromBMesh(bm)

def glatt(x, w):
    k = np.exp(-0.5 * (np.arange(-3 * w, 3 * w + 1) / w) ** 2); k /= k.sum()
    return np.convolve(np.pad(x, 3 * w, mode="edge"), k, mode="valid")


def sst(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def feld(cx, cy, sg, t0, t1, z0, z1, z_ansatz, seed, name, ausblenden=None, dt=DT, dz=DZ, haar=None, relief=1.0):
    """Außenradius r(θ, z) um die Achse (cx, cy) (Richtung (-cos θ, sg·sin θ)), Strähnen-Verschiebung D ≤ 0.
    Liefert T, Z, Richtungen, RF (Radius, unten aufgefüllt), D."""
    T = np.radians(np.arange(t0, t1 + 1e-9, dt))
    Z = np.arange(z0, z1 + 1e-9, dz)
    C, S = np.cos(T), sg * np.sin(T)
    R = np.zeros((len(Z), len(T)))
    for j, z in enumerate(Z):
        o = Vector((cx, cy, z))
        for i in range(len(T)):
            d = Vector((-C[i], S[i], 0)); p = o; best = 0.0
            for _ in range(8):
                hit = bvh.ray_cast(p + d * 1e-4, d)
                if hit[0] is None:
                    break
                if hit[1].dot(d) > 0:
                    best = (hit[0] - o).length
                p = hit[0]
            R[j, i] = best
    # Strähnen aus den Rillen des Profils am Ansatz
    jp = np.argmin(np.abs(Z - (z_ansatz - 0.5)))
    prof = R[jp].copy()
    if (prof < 0.5).any():
        prof = np.interp(T, T[prof > 0.5], prof[prof > 0.5])
    rs = glatt(prof, 20)
    det = prof - glatt(prof, 5)
    mins = [i for i in range(2, len(T) - 2) if det[i] < det[i - 1] and det[i] <= det[i + 1] and det[i] < -0.03]
    gr = [0]
    for i in mins:
        if (T[i] - T[gr[-1]]) * rs[i] > 1.8:
            gr.append(i)
    if (T[-1] - T[gr[-1]]) * rs[-1] < 1.8 and len(gr) > 1:
        gr.pop()
    gr.append(len(T) - 1)
    rng = np.random.default_rng(seed)
    # unteres Ende je Winkel (zwischen den Rasterebenen interpoliert), Zellen ohne Material von oben auffüllen
    has = R > 0.5
    zbot = np.full(len(T), z_ansatz)
    for i in range(len(T)):
        if has[:, i].any():
            j = int(np.argmax(has[:, i]))
            zbot[i] = Z[j] - (dz * 0.5 if j > 0 else 0.0)
    zbot = np.minimum(zbot, np.array([np.min(zbot[max(0, i - 6):i + 7]) for i in range(len(T))]))
    zbot = glatt(zbot, 4)
    RF = R.copy()
    for j in range(len(Z) - 2, -1, -1):
        RF[j] = np.where(RF[j] > 0.5, RF[j], RF[j + 1])
    # Strahl-Ausreißer an überlappenden Flächen (Radius springt zwischen zwei Schichten) per Median beruhigen;
    # an der Ebene x = 0 bleibt der exakte Radius
    from scipy.ndimage import median_filter
    RM = median_filter(RF, size=(5, 5), mode="nearest")
    xo0 = cx - RF * np.cos(T)[None, :]
    RF = np.where(-xo0 < 1.5, RF, RM)
    aussen, innen = [], []
    for a0, a1 in zip(gr[:-1], gr[1:]):
        c = 0.5 * (T[a0] + T[a1]); Rm = rs[(a0 + a1) // 2]; b = 0.5 * (T[a1] - T[a0]) * Rm
        laenge = float(z_ansatz - np.interp(c, T, zbot))
        off = rng.uniform(1.5, min(9.0, 0.45 * laenge)) if laenge > 8 else rng.uniform(0.8, 4.2)
        aussen.append(dict(c=c, R=Rm, b=b + 0.25, off=off, Tl=rng.uniform(2.8, 4.2), drift=rng.uniform(-0.12, 0.12)))
    for k in range(len(aussen) + 1):                     # innere Schicht: auf Lücke versetzt, bis ganz unten
        if k == 0:
            c = aussen[0]["c"] - aussen[0]["b"] / aussen[0]["R"]
        elif k == len(aussen):
            c = aussen[-1]["c"] + aussen[-1]["b"] / aussen[-1]["R"]
        else:
            c = 0.5 * (aussen[k - 1]["c"] + aussen[k]["c"])
        Rm = float(np.interp(c, T, rs))
        bb = 0.5 * (aussen[min(k, len(aussen) - 1)]["b"] + aussen[max(k - 1, 0)]["b"])
        innen.append(dict(c=c, R=Rm, b=bb * rng.uniform(0.75, 0.95), off=rng.uniform(0.0, 0.7),
                          Tl=rng.uniform(2.4, 3.4), drift=rng.uniform(-0.1, 0.1)))
    print(name, "Strähnen außen/innen:", len(aussen), len(innen))
    TT, ZZ = np.meshgrid(T, Z)
    E = ZZ - zbot[None, :]
    H = z_ansatz - ZZ

    def schicht(st, basis, tief, krone):
        D = np.full(TT.shape, -1e9)
        for s in st:
            u = (TT - s["c"]) * s["R"] - s["drift"] * H
            tau = np.clip((s["off"] + s["Tl"] - E) / s["Tl"], 0, 1)
            wk = s["b"] * np.sqrt(np.clip(1 - tau ** 2, 0, 1))
            Dk = basis - CURL * tau ** 2 - krone * np.clip(np.abs(u) / np.maximum(wk, 0.3), 0, 1) ** 2 \
                - tief * sst(wk - 0.45, wk + 0.25, np.abs(u))
            Dk[E < s["off"]] = -1e9
            Dk[np.abs(u) > s["b"] + 1.0] = -1e9
            D = np.maximum(D, Dk)
        return D

    # Nur flache Fellstruktur, kein Einfallen: leichte Wölbung je Strähne (Rille an den Strähnengrenzen)
    D = np.full(TT.shape, -KRONE)
    for s in aussen:
        u = (TT - s["c"]) * s["R"] - s["drift"] * H
        D = np.maximum(D, -KRONE * np.clip(np.abs(u) / s["b"], 0, 1) ** 2)
    # feine Haarrillen, leicht wellig, folgen den Strähnen von oben
    bogen = TT * rs[None, :]
    nfl = np.random.default_rng(seed + 2)
    pf = glatt(nfl.uniform(0, 6.28, len(T)), 40)[None, :]
    v = bogen + 0.45 * np.sin(0.22 * H + pf) + 0.06 * H * np.sin(pf)
    ht, ha, hp = haar or (HAAR, HAAR_ABST, 6)
    D = D - ht * (0.5 + 0.5 * np.cos(2 * np.pi * v / ha)) ** hp
    # Strähnen laufen leicht schräg/wellig: Relief seitlich versetzt, alte gerade Grate abgetragen
    nrow = np.random.default_rng(seed + 1)
    amp = glatt(nrow.uniform(-1, 1, len(T)), 60); amp /= np.abs(amp).max()
    pha = glatt(nrow.uniform(0, 6.28, len(T)), 80)
    for j, z in enumerate(Z):
        row = RF[j]; det_r = row - glatt(row, 5)
        h = max(z_ansatz - z, 0.0)
        sh = 2.2 * np.tanh(0.25 * amp * h / 2.2) + 0.5 * np.sin(0.35 * h + pha) * sst(0, 3, h)
        det_s = np.interp(T - sh / np.maximum(rs, 5), T, det_r)
        jump = np.abs(np.gradient(row)) > 0.6
        jump = np.convolve(jump.astype(float), np.ones(25), mode="same") > 0
        wj = 1 - np.clip(np.convolve(jump.astype(float), np.ones(15) / 15, mode="same"), 0, 1)
        drel = np.clip(det_s - det_r, -0.4, 0.0) * wj * relief
        D[j] = D[j] + drel
    D = np.clip(D, -MAXT, 0.0) * sst(0.0, 1.5, H)
    if ausblenden is not None:
        D = D * ausblenden(ZZ, zbot[None, :])
    D = np.minimum(0.0, D + 0.3) * (MAXT + 2.5) / (MAXT + 2.2)   # keine flachen Streifschnitte
    xo = cx - RF * np.cos(TT)                                        # x des Außenpunkts
    D = np.maximum(D, -0.7 * np.maximum(-xo - 0.3, 0.0))          # zur Ebene x = 0: Abtrag ≤ 0,7 × Abstand (≈ 35°)
    k = np.exp(-0.5 * (np.arange(-4, 5) / 1.6) ** 2); k /= k.sum()
    D = np.apply_along_axis(lambda r: np.convolve(np.pad(r, 4, mode="edge"), k, mode="valid"), 1, D)
    D = np.apply_along_axis(lambda r: np.convolve(np.pad(r, 4, mode="edge"), k, mode="valid"), 0, D)
    # wo abgetragen wird, zügig tiefer (kurzer Streifschnitt-Bereich über scharfen Originalkanten), stetig
    D = D - 0.15 * sst(0.0, 0.2, -D)
    D = np.maximum(D, -0.7 * np.maximum(-xo - 0.3, 0.0))
    print(name, "Abtrag max %.2f mm" % -D.min())
    return T, Z, C, S, RF, D, zbot


def netz_faecher(cx, cy, C, S, Z, RI, RA=None, z_extra=None):
    """Geschlossenes Netz: Fächer von der Achse bis RI (RA=None) oder Schale zwischen RI und RA."""
    cb = bmesh.new()
    gi = [[cb.verts.new((cx - r * c, cy + r * s, z)) for r, c, s in zip(RI[j], C, S)] for j, z in enumerate(Z)]
    if RA is None:
        ga = [[cb.verts.new((cx, cy, z))] * len(C) for z in Z]
    else:
        ga = [[cb.verts.new((cx - r * c, cy + r * s, z)) for r, c, s in zip(RA[j], C, S)] for j, z in enumerate(Z)]
    n, m = len(Z), len(C)
    for j in range(n - 1):
        for i in range(m - 1):
            cb.faces.new((gi[j][i], gi[j][i + 1], gi[j + 1][i + 1], gi[j + 1][i]))
            if RA is not None:
                cb.faces.new((ga[j][i + 1], ga[j][i], ga[j + 1][i], ga[j + 1][i + 1]))
        for i, w in ((0, 1), (m - 1, -1)):
            q = (ga[j][i], gi[j][i], gi[j + 1][i], ga[j + 1][i])
            cb.faces.new(q if w > 0 else q[::-1]) if RA is not None else \
                cb.faces.new((ga[j][0], gi[j][i], gi[j + 1][i], ga[j + 1][0]) if w > 0 else (ga[j + 1][0], gi[j + 1][i], gi[j][i], ga[j][0]))
    for j, w in ((0, 1), (n - 1, -1)):
        for i in range(m - 1):
            if RA is None:
                q = (ga[j][0], gi[j][i + 1], gi[j][i])
            else:
                q = (ga[j][i], ga[j][i + 1], gi[j][i + 1], gi[j][i])
            cb.faces.new(q if w > 0 else q[::-1])
    bmesh.ops.recalc_face_normals(cb, faces=cb.faces)
    bmesh.ops.triangulate(cb, faces=cb.faces)
    return cb


def obj(b, name):
    me = bpy.data.meshes.new(name); b.to_mesh(me)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o



# ---- Band (Rücken): Fächer um eine Achse vor der Schnittebene, Schnittmenge
T, Z, C, S, RF, D, zb = feld(CX, CY, 1, -90, 90, 140.0, Z_TOP + 0.3, Z_TOP, SEED, "Band",
                             ausblenden=lambda zz, zb_: np.where(zb_ < 141.0, sst(142.0, 144.0, zz), 1.0))
RC = np.where(RF > 0.5, RF + TOL + D, 400.0)   # ohne Material: nicht schneiden (sonst Sehne über Ecken)
RC[Z > Z_TOP + 0.2] = 400.0
RC[Z < Z_DECKE - 0.25] = 400.0                          # unterhalb der Decke: Ausläufe eigene Felder
Zx = np.concatenate([[100.0], Z, [300.0]]); RC = np.vstack([np.full(len(T), 400.0), RC, np.full(len(T), 400.0)])
schnitt_band = netz_faecher(CX, CY, C, S, Zx, RC)

# ---- Ausläufe: eigene Achse an der Innenkante, Abtragschale (Differenz)
schalen = []
for name, sg, z0 in (("Auslauf rechts (+y)", 1, 116.0), ("Auslauf links (-y)", -1, 129.0)):
    cy = sg * (Y_WAND - 1.3)
    T2, Z2, C2, S2, RF2, D2, zb2 = feld(1.0, cy, sg, -10, 90, z0, Z_DECKE + 0.5, Z_DECKE, SEED + (3 if sg > 0 else 5), name,
                                         dt=0.1, dz=0.15, haar=(0.22, 1.6, 3), relief=0.0)
    RI = np.where((RF2 > 0.5) & (D2 < -1e-3), RF2 + TOL + D2, 40.0)
    RI[Z2 > Z_DECKE] = 40.0
    RI = np.minimum(RI, 40.0)
    schalen.append(netz_faecher(1.0, cy, C2, S2, Z2, RI, np.full_like(RI, 45.0)))
    if os.environ.get('DBG'):
        blib.save_stl(schalen[-1], f'/tmp/claude-0/s/997612439399/scratchpad/hk/schale{sg}.stl')
        blib.save_stl(schnitt_band, '/tmp/claude-0/s/997612439399/scratchpad/hk/band.stl')

bpy.data.objects.remove(ob)
oa = obj(bm, "orig")
bpy.context.view_layer.objects.active = oa
for k, (b, op) in enumerate([(schnitt_band, "INTERSECT")] + [(s_, "DIFFERENCE") for s_ in schalen]):
    oc = obj(b, f"s{k}")
    md = oa.modifiers.new("b", "BOOLEAN"); md.operation = op; md.solver = "EXACT"; md.object = oc
    bpy.ops.object.modifier_apply(modifier="b")
res = bmesh.new(); res.from_mesh(oa.data)
bmesh.ops.remove_doubles(res, verts=res.verts, dist=1e-5)
bmesh.ops.dissolve_degenerate(res, dist=1e-5, edges=res.edges)
bmesh.ops.triangulate(res, faces=[f for f in res.faces if len(f.verts) > 3])
# Nachbearbeitung: lose Kleinteile löschen, gezackte Kanten (Streifschnitte an Überlappungen) lokal glätten
seen = set(); comps = []
for f in res.faces:
    if f in seen:
        continue
    st = [f]; seen.add(f); c = []
    while st:
        g = st.pop(); c.append(g)
        for e in g.edges:
            if len(e.link_faces) != 2:
                continue
            for h in e.link_faces:
                if h not in seen:
                    seen.add(h); st.append(h)
    comps.append(c)
for c in comps:
    if len(c) < 200 or all(abs(f.normal.x + 1) < 1e-3 and abs(f.calc_center_median().x) < 1e-3 for f in c):
        bmesh.ops.delete(res, geom=c, context="FACES")
bmesh.ops.delete(res, geom=[v for v in res.verts if not v.link_faces], context="VERTS")


def fest_v(v):
    x, y, z = v.co
    return x > -0.02 or (abs(abs(y) - Y_WAND) < 0.02 and z < Z_DECKE + 0.02) or (abs(z - Z_DECKE) < 0.02 and abs(y) < Y_WAND + 0.02)


sel = set()
for e in res.edges:
    if e.is_manifold and e.calc_face_angle(0) > math.radians(105) and min(v.co.z for v in e.verts) < Z_TOP:
        sel.update(e.verts)
for _ in range(2):
    sel |= {w for v in sel for e in v.link_edges for w in e.verts}
sel = [v for v in sel if not fest_v(v) and v.co.z < Z_TOP + 0.5]
for _ in range(8):
    bmesh.ops.smooth_vert(res, verts=sel, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
print("geglättet:", len(sel), "Ecken")
print("Ergebnis: Flächen", len(res.faces), "| nicht-manifold:", sum(1 for e in res.edges if not e.is_manifold),
      "| Volumen %.1f cm³" % (res.calc_volume() / 1000))
blib.save_stl(res, DST)
print("geschrieben", DST)
