"""Maul-Körper und Kopftasche hinter der sauberen Naht (Blender, bmesh).

Eingang: Maul- und Kopffläche aus maul_naht.py (exakt an der Naht geteilt), Nahtkurve, altes Maul (für
Mundfurche/Fadenöffnung), Achse des Fadenkanals, aktueller Kopf.
1. Mund: Dreiecke, in denen sich das alte Maul von der Vorlage unterscheidet (neu geformte Mundfurche,
   gerundete Fadenöffnung), werden 1:1 übernommen; ringsum sind beide Netze dreieckgleich -> nahtlos.
2. Wand hinter der Naht: Kegel KEGEL° nach innen geneigt gegen die Steckrichtung n (liegt im Material,
   entformbar). Maul: die ersten WAND_EXAKT mm exakt, dahinter WAND_TOL zurückgesetzt.
3. Zapfen: Nahtumriss um ZAPFEN_IN nach innen versetzt, ZAPFEN_L lang entlang -n; Tasche im Kopf
   TOL_PRESS größer, TASCHE_EXTRA tiefer.
4. Kopf: im Bereich bis R_TAUSCH um die Nahtmitte wird der aktuelle Kopf durch Vorlage-Fläche + Tasche
   ersetzt (dort dreieckgleich, außerhalb bleibt alles unverändert).
Aufruf: blender -b -P maul_koerper.py -- <maulF> <kopfF> <maulAlt> <kanal.npy> <naht.json> <kopf.stl>
        <aus_maul.stl> <aus_kopf.stl>
"""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, kdtree
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib

KEGEL = 45.0
WAND_EXAKT, WAND_TOL = 1.6, 0.25
ZAPFEN_IN, ZAPFEN_L = 4.0, 8.0
TOL_PRESS, TASCHE_EXTRA = 0.15, 0.5
KANAL_R = float(os.environ.get("KANAL_R", "4.0"))  # Fadenöffnung Ø 8 mm
R_TAUSCH = 35.0
MUND_R = 20.0

a = sys.argv[sys.argv.index("--") + 1:]
M = blib.load_bin(a[0]); K = blib.load_bin(a[1]); A = blib.load_bin(a[2])
kan = np.load(a[3]); ax_pt, n_old, t_lo, t_hi = Vector(kan[:3]), Vector(kan[3:6]).normalized(), kan[6], kan[7]
C = [Vector(c) for c in json.load(open(a[4]))]
Cn = np.array([c[:] for c in C]); mz = Cn.mean(0)
_, _, vt = np.linalg.svd(Cn - mz); n = Vector(vt[2] if vt[2][0] > 0 else -vt[2]); mz = Vector(mz)
Hc = ax_pt + n_old * t_hi
print("Steckrichtung n", tuple(round(x, 4) for x in n), "Fadenöffnung", tuple(round(x, 2) for x in Hc))


def tidx(bm):
    bm.verts.index_update(); bm.faces.index_update(); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()


# ---------------------------------------------------------------- 1. Mund aus dem alten Maul
tidx(M); tidx(A)
kdA = kdtree.KDTree(len(A.verts))
for v in A.verts:
    kdA.insert(v.co, v.index)
kdA.balance()
m2a = {}
for v in M.verts:
    if (v.co - Hc).length < MUND_R + 3:
        co, i, d = kdA.find(v.co)
        if d < 2e-4:
            m2a[v.index] = i
a2m = {i: M.verts[j] for j, i in m2a.items()}
keyA = {frozenset(v.index for v in f.verts) for f in A.faces if (f.calc_center_median() - Hc).length < MUND_R + 3}
keyM = set()


def zone(c):
    return (c - Hc).length < MUND_R and (c - Hc).dot(n_old) > -float(os.environ.get("MUND_TIEF", "20"))


def flut(faces, seeds):
    """zusammenhängender Teil von faces (über gemeinsame Kanten), der die Startflächen enthält"""
    fs = set(faces); out = set(f for f in seeds if f in fs); st = list(out)
    while st:
        f = st.pop()
        for e in f.edges:
            for g in e.link_faces:
                if g in fs and g not in out:
                    out.add(g); st.append(g)
    return out


candM = []
for f in M.faces:
    c = f.calc_center_median()
    if not zone(c):
        continue
    ids = [m2a.get(v.index) for v in f.verts]
    if None in ids or frozenset(ids) not in keyA:
        candM.append(f)
    else:
        keyM.add(frozenset(ids))


def kanalwand(f):
    c = f.calc_center_median(); d = c - ax_pt; t = d.dot(n_old); r = (d - n_old * t).length
    return abs(f.normal.dot(n_old)) < 0.05 and 1.45 < r < 1.75 and t < t_hi - 0.01


candA = [f for f in A.faces if zone(f.calc_center_median()) and frozenset(v.index for v in f.verts) not in keyM
         and not (os.environ.get("OHNE_KANAL") and kanalwand(f))]
sM = [f for f in candM if (f.calc_center_median() - Hc).length < 6]
sA = [f for f in candA if (f.calc_center_median() - Hc).length < 3]
weg = list(flut(candM, sM)); dazu = list(flut(candA, sA))
if os.environ.get("OHNE_MUND_ALT"):      # nur Vorlagen-Mund (Loch der Vorlage wird dann unten geschlossen)
    weg, dazu = [], []
if os.environ.get("MUND_DIAG"):
    for nm_, bm_, fl in (("dA", A, dazu), ("dM", M, weg)):
        b = bm_.copy(); b.faces.ensure_lookup_table(); keep = {f.index for f in fl}
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.index not in keep], context="FACES")
        blib.save_bin(b, "/tmp/claude-0/s/997612439399/" + nm_)
    sys.exit(0)
bmesh.ops.delete(M, geom=weg, context="FACES")
nv = {}
for f in dazu:
    vs = []
    for v in f.verts:
        if v.index in a2m and a2m[v.index].is_valid:
            vs.append(a2m[v.index])
        else:
            if v.index not in nv:
                nv[v.index] = M.verts.new(v.co)
            vs.append(nv[v.index])
    try:
        M.faces.new(vs)
    except ValueError:
        pass
bmesh.ops.delete(M, geom=[v for v in M.verts if not v.link_faces], context="VERTS")
bmesh.ops.remove_doubles(M, verts=[v for v in M.verts if (v.co - Hc).length < MUND_R + 1], dist=1e-5)
# Zacken am Rand des alten Mundbereichs (Faltdreiecke aus dem alten Netz) glätten
ZACKE = math.radians(float(os.environ.get("ZACKE_GRAD", "60")))
zv = {v for e in M.edges if len(e.link_faces) == 2 and e.calc_face_angle() > ZACKE
      and (e.verts[0].co - Hc).length < MUND_R + 2 and (e.verts[0].co - Hc).dot(n_old) > -8 for v in e.verts}
for _ in range(2):
    zv |= {e.other_vert(v) for v in list(zv) for e in v.link_edges}
zv = [v for v in zv if not v.is_boundary]
print("Zacken: Punkte", len(zv))
for _ in range(int(os.environ.get("ZACKE_IT", "12"))):
    pos = {v: v.co * 0.4 + 0.6 * sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) for v in zv}
    for v, p_ in pos.items():
        v.co = p_
tidx(M)
rand = [e for e in M.edges if len(e.link_faces) == 1]
loops = blib.loops_from_edges(rand)
loops.sort(key=lambda L: -len(L))
print("Mund: entfernt", len(weg), "übernommen", len(dazu), "Randschleifen", [len(L) for L in loops[:6]])
naht = loops[0]
for L in loops[1:]:
    ctr = sum((v.co for v in L), Vector()) / len(L)
    rs = [((v.co - ax_pt) - n_old * (v.co - ax_pt).dot(n_old)).length for v in L]
    if len(L) < 400 and max(rs) < 1.8:                   # Kanalende: vorläufig zu (Kanal wird durchgebohrt)
        es = [e for e in rand if e.verts[0] in L and e.verts[1] in L]
        bmesh.ops.holes_fill(M, edges=es, sides=0)
    else:
        ts = [(v.co - ax_pt).dot(n_old) - t_hi for v in L]; rs = [((v.co - ax_pt) - n_old * (v.co - ax_pt).dot(n_old)).length for v in L]
        print("WARNUNG: unerwartete Randschleife", len(L), tuple(round(x, 1) for x in ctr), "t %.2f..%.2f r %.2f..%.2f" % (min(ts), max(ts), min(rs), max(rs)))

# ---------------------------------------------------------------- 2./3. Wand, Zapfen
ckd = kdtree.KDTree(len(C))
for i, c in enumerate(C):
    ckd.insert(c, i)
ckd.balance()
# Richtungen aus stark geglätteter Kontur (sonst faltet sich der Versatz nach innen an hohlen Stellen auf)
sig = float(os.environ.get("RICHT_SIGMA", "6")) / max(1e-6, np.mean([(C[i] - C[i - 1]).length for i in range(len(C))]))
kk = int(4 * sig); xg = np.arange(-kk, kk + 1); wg = np.exp(-0.5 * (xg / sig) ** 2); wg /= wg.sum()
Cs = np.column_stack([np.convolve(np.r_[Cn[-kk:, j], Cn[:, j], Cn[:kk, j]], wg, mode="valid") for j in range(3)])
Tg = [Vector(Cs[(i + 1) % len(C)] - Cs[i - 1]).normalized() for i in range(len(C))]
proj = [(c - mz) - n * (c - mz).dot(n) for c in C]
area = sum(proj[i - 1].cross(proj[i]).dot(n) for i in range(len(C)))
sg = 1.0 if area > 0 else -1.0
rin = []
for t in Tg:
    r = n.cross(t) * sg; r = r - n * r.dot(n); rin.append(r.normalized())
ok_in = sum(1 for i in range(len(C)) if (mz - C[i]).dot(rin[i]) > 0)
print("Innenrichtung plausibel:", ok_in, "von", len(C))
ph = math.radians(KEGEL); sp, cp = math.sin(ph), math.cos(ph)
# Nahtschleife in Umlaufrichtung der Kurve ordnen
j0 = ckd.find(naht[0].co)[1]; j1 = ckd.find(naht[min(40, len(naht) - 1)].co)[1]
dj = (j1 - j0 + len(C) // 2) % len(C) - len(C) // 2
if dj < 0:
    naht = naht[::-1]
P0 = [v.co.copy() for v in naht]
B, Q, Rr = [], [], []
for p in P0:
    j = ckd.find(p)[1]
    r = rin[j]; B.append((-n * cp + r * sp).normalized()); Q.append((n * sp + r * cp).normalized()); Rr.append(r)


def offs(p, i):                 # Versatz nach innen gegenüber dem Nahtpunkt (in der Ebene senkrecht zu n)
    d = p - P0[i]; return (d - n * d.dot(n)).dot(Rr[i])


R1 = [P0[i] + B[i] * WAND_EXAKT for i in range(len(P0))]
R2 = [R1[i] + Q[i] * WAND_TOL for i in range(len(P0))]
Dm = ZAPFEN_IN + TOL_PRESS
R3 = [R2[i] + B[i] * max(0.0, (Dm - offs(R2[i], i)) / sp) for i in range(len(P0))]
H3 = [P0[i] + B[i] * (ZAPFEN_IN / sp) for i in range(len(P0))]


def glatt(ring, w=int(os.environ.get("RING_GLATT", "15"))):      # Kleinstzacken der Schnittpunkte glätten
    A_ = np.array([p[:] for p in ring]); k_ = np.ones(2 * w + 1) / (2 * w + 1)
    S_ = np.column_stack([np.convolve(np.r_[A_[-w:, j], A_[:, j], A_[:w, j]], k_, mode="valid") for j in range(3)])
    return [Vector(x) for x in S_]


R1 = glatt(R1); R2 = glatt(R2); R3 = glatt(R3); H3 = glatt(H3)
t_bot = min(p.dot(n) for p in R3) - ZAPFEN_L
e1_ = n.orthogonal().normalized(); e2_ = n.cross(e1_)
P2 = np.array([[p.dot(e1_), p.dot(e2_)] for p in R3]); Q2 = np.roll(P2, -1, axis=0)
def schnitte(P2, Q2):
    cnt = 0
    for i in range(0, len(P2)):
        a_, b_ = P2[i], Q2[i]
        d1 = np.cross(b_ - a_, P2 - a_); d2 = np.cross(b_ - a_, Q2 - a_)
        d3 = np.cross(Q2 - P2, a_ - P2); d4 = np.cross(Q2 - P2, b_ - P2)
        hit = (d1 * d2 < 0) & (d3 * d4 < 0); hit[[i - 1, i, (i + 1) % len(P2)]] = False
        cnt += int(hit.sum())
    return cnt // 2
print("Zapfenumriss Selbstschnitte:", schnitte(P2, Q2))
R4 = [p - n * (p.dot(n) - t_bot) for p in R3]
H4 = [p - n * (p.dot(n) - (t_bot - TASCHE_EXTRA)) for p in H3]
print("Zapfen: Länge min %.1f max %.1f mm" % (min(p.dot(n) for p in R3) - t_bot, max(p.dot(n) for p in R3) - t_bot))


def band(bm, ringA, ringB):
    for i in range(len(ringA)):
        j = (i + 1) % len(ringA)
        q = [ringA[i], ringA[j], ringB[j], ringB[i]]
        u = []
        for x in q:
            if x not in u:
                u.append(x)
        if len(u) < 3:
            continue
        try:
            bm.faces.new(u)
        except ValueError:
            pass


def kappe(bm, ring):
    es = []
    for i in range(len(ring)):
        try:
            es.append(bm.edges.new((ring[i], ring[(i + 1) % len(ring)])))
        except ValueError:
            es.append(bm.edges.get((ring[i], ring[(i + 1) % len(ring)])))
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=es)


rings = [list(naht)] + [[M.verts.new(p) for p in R] for R in (R1, R2, R3, R4)]
for k in range(4):
    band(M, rings[k], rings[k + 1])
kappe(M, rings[4])
bmesh.ops.recalc_face_normals(M, faces=M.faces)
nm = sum(1 for e in M.edges if not e.is_manifold)
import collections
ringof = {}
for k_, rg in enumerate(rings):
    for v in rg:
        ringof[v] = k_
dg = collections.Counter()
for e in M.edges:
    if not e.is_manifold:
        dg[(len(e.link_faces), tuple(sorted(ringof.get(v, -1) for v in e.verts)))] += 1
print("nicht-mannigfaltig nach (Flächen, Ringe):", dg.most_common(8))
print("Maul-Körper: Flächen", len(M.faces), "nicht-mannigfaltige Kanten", nm, "Volumen %.1f cm³" % (M.calc_volume(signed=True) / 1000))

# Kopf: Tasche an die Kopffläche
tidx(K)
kkd = kdtree.KDTree(len(K.verts))
for v in K.verts:
    kkd.insert(v.co, v.index)
kkd.balance()
k0 = []
for p in P0:
    co, i, d = kkd.find(p)
    k0.append(K.verts[i] if d < 1e-5 else K.verts.new(p))
print("Kopf: Nahtpunkte gefunden", sum(1 for p in P0 if kkd.find(p)[2] < 1e-5), "von", len(P0))
hr = [k0, [K.verts.new(p) for p in R1], [K.verts.new(p) for p in H3], [K.verts.new(p) for p in H4]]
band(K, hr[0], hr[1]); band(K, hr[1], hr[2]); band(K, hr[2], hr[3]); kappe(K, hr[3])
bmesh.ops.recalc_face_normals(K, faces=K.faces)
blib.save_bin(M, "/tmp/yarncow_build/blender/maulK0")
blib.save_bin(K, "/tmp/yarncow_build/blender/kopfK0")
json.dump(dict(n=n[:], mz=mz[:], t_bot=t_bot, Hc=Hc[:], n_old=n_old[:]), open("/tmp/yarncow_build/blender/maul_koerper.json", "w"))
if os.environ.get("NUR_FLAECHEN"):
    sys.exit(0)

# ---------------------------------------------------------------- Fadenkanal im Maul (Boolean, exakt)
def obj(bm, name):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o); return o


# Loch der Vorlage (5,6 mm neben der Mundmitte, mit Füll-Fächer und Röhrenstummel) schließen:
# Flächen im Umkreis löschen, Loch füllen, verfeinern und als Membran glätten (Rand fest)
FAECHER_R = float(os.environ.get("FAECHER_R", "4.0"))
def doppelt_weg(bm):
    seen = {}; dup = []
    for f in bm.faces:
        k = frozenset(v.index for v in f.verts)
        if k in seen: dup.append(f)
        else: seen[k] = f
    bm.verts.index_update()
    if dup and not os.environ.get("NUR_ZAEHLEN"): bmesh.ops.delete(bm, geom=dup, context="FACES_ONLY")
    return len(dup)
if os.environ.get("OHNE_MUND_ALT"):
    print("doppelt vorher", doppelt_weg(M))
    fa = max((v for v in M.verts if (v.co - Hc).length < 12), key=lambda v: len(v.link_edges))
    fc = fa.co.copy()
    print("Vorlagen-Loch (Fächer) bei", tuple(round(x, 2) for x in fc), "Valenz", len(fa.link_edges), "Abstand zur Mitte %.2f" % (fc - Hc).length)
    weg = [f for f in M.faces if any((v.co - fc).length < FAECHER_R for v in f.verts)]
    bmesh.ops.delete(M, geom=weg, context="FACES")
    bmesh.ops.delete(M, geom=[v for v in M.verts if not v.link_faces], context="VERTS")
    rand = [e for e in M.edges if len(e.link_faces) == 1]
    print("Fächer: gelöscht", len(weg), "Randschleifen", [len(L) for L in blib.loops_from_edges(rand)])
    FL = M.faces.layers.int.get("neu") or M.faces.layers.int.new("neu")
    RINGE = 14
    neu = []
    for lp in blib.loops_from_edges(rand):                  # jede Randschleife mit konzentrischen Ringen füllen
        ctr = sum((v.co for v in lp), Vector()) / len(lp)
        rg = max(2, min(RINGE, len(lp) // 8))
        ringe = [lp] + [[M.verts.new(v.co.lerp(ctr, k / rg)) for v in lp] for k in range(1, rg)]
        mv = M.verts.new(ctr)
        for k in range(rg - 1):
            A_, B_ = ringe[k], ringe[k + 1]
            for i in range(len(lp)):
                j = (i + 1) % len(lp)
                neu.append(M.faces.new((A_[i], A_[j], B_[j]))); neu.append(M.faces.new((A_[i], B_[j], B_[i])))
        for i in range(len(lp)):
            neu.append(M.faces.new((ringe[-1][i], ringe[-1][(i + 1) % len(lp)], mv)))
    for f in neu:
        f[FL] = 1
    M.verts.index_update(); print("doppelte Flächen entfernt", doppelt_weg(M))
    fs = [f for f in M.faces if f[FL] == 1]
    rv = {v for e in M.edges if any(g[FL] != 1 for g in e.link_faces) for v in e.verts}
    innen = [v for v in {v for f in fs for v in f.verts} if v not in rv]
    # biharmonische Füllung: Innenpunkte lösen L²x = 0, Rand + 2 Ringe außen fest (Steigung der Mundfurche läuft weiter)
    from scipy import sparse
    from scipy.sparse.linalg import spsolve
    fest = set(rv)
    for _ in range(2):
        fest |= {e.other_vert(v) for v in list(fest) for e in v.link_edges}
    fest -= set(innen)
    alle = list(innen) + list(fest); ix = {v: i for i, v in enumerate(alle)}; ni = len(innen)
    nb = {v: [e.other_vert(v) for e in v.link_edges] for v in alle}
    rows, cols, vals = [], [], []
    for v in alle:                                       # uniforme Laplace-Matrix, nur für Punkte mit allen Nachbarn bekannt
        i = ix[v]; rows.append(i); cols.append(i); vals.append(-1.0)
        w = 1.0 / len(nb[v])
        for u in nb[v]:
            if u in ix:
                rows.append(i); cols.append(ix[u]); vals.append(w)
    Lm = sparse.csr_matrix((vals, (rows, cols)), shape=(len(alle), len(alle)))
    L2 = (Lm @ Lm)[:ni]
    X = np.array([v.co[:] for v in alle])
    Xi = np.column_stack([spsolve(L2[:, :ni].tocsc(), -(L2[:, ni:] @ X[ni:, k])) for k in range(3)])
    for v, x in zip(innen, Xi):
        v.co = Vector(x)
    bmesh.ops.beautify_fill(M, faces=fs, edges=list({e for f in fs for e in f.edges if all(g[FL] == 1 for g in e.link_faces)}))
    bmesh.ops.triangulate(M, faces=[f for f in M.faces if len(f.verts) > 3])
    fs = [f for f in M.faces if f[FL] == 1]
    print("Fächer geschlossen: Flächen", len(fs), "Membranpunkte", len(innen), "Randkanten", sum(1 for e in M.edges if len(e.link_faces) == 1),
          "nicht-mannigfaltig", sum(1 for e in M.edges if not e.is_manifold))
if os.environ.get("NUR_FAECHER"):
    blib.save_bin(M, "/tmp/yarncow_build/blender/maulFa"); sys.exit(0)

# Fadenöffnung Ø 8 mm in der Mundmitte (alte Stelle): die alte, gerundete Ø 3,2-Öffnung wird radial aufgeweitet
# (wie Proportional-Skalieren in Blender): bis AUF_R0 um den vollen Betrag, weich auslaufend bis AUF_R1;
# die Rundung des Randes bleibt erhalten. Dahinter schneidet der Zylinder Ø 8 mm durch.
AUF_R0, AUF_R1 = float(os.environ.get("AUF_R0", "2.4")), float(os.environ.get("AUF_R1", "8.4"))
R_ALT = 1.609; DR = KANAL_R + 0.05 - R_ALT
AUF_T = -float(os.environ.get("AUF_T", "6.5"))
t_h = Hc.dot(n_old)
anz = 0
if not os.environ.get("OHNE_MUND_ALT"):
    for v in M.verts:
        d = v.co - Hc; t = d.dot(n_old); rv_ = d - n_old * t; r = rv_.length
        if r < 1e-6 or r > AUF_R1 or t < AUF_T or t > 3:
            continue
        x = min(1, max(0, (AUF_R1 - r) / (AUF_R1 - AUF_R0))); wr = x * x * (3 - 2 * x)
        y = min(1, max(0, (t - AUF_T) / 1.0)); wt = y * y * (3 - 2 * y)
        v.co = v.co + rv_ / r * (DR * wr * wt); anz += 1
    print("Öffnung aufgeweitet: Punkte", anz, "um %.2f mm" % DR)
om = obj(M, "maul")
L = (Hc.dot(n_old) + 1.0) - (t_bot - 1.0) / max(0.2, n.dot(n_old))
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=KANAL_R, depth=L, location=Hc + n_old * 1.0 - n_old * (L / 2))
cy = bpy.context.active_object
cy.rotation_mode = "QUATERNION"; cy.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(n_old)
mod = om.modifiers.new("kanal", "BOOLEAN"); mod.operation = "DIFFERENCE"; mod.object = cy; mod.solver = "EXACT"
bpy.context.view_layer.objects.active = om
bpy.ops.object.modifier_apply(modifier="kanal")
cy.hide_set(True)
# Rand runden (Blender-Bevel auf der Schnittkante Lochwand/Maulvorderseite)
RUND = float(os.environ.get("KANAL_RUND", "0"))
if RUND > 0:
    B = bmesh.new(); B.from_mesh(om.data)
    t_h = Hc.dot(n_old)
    def an_wand(v):
        d = v.co - Hc; t = d.dot(n_old); return abs((d - n_old * t).length - KANAL_R) < 0.01 and t > -9
    kanten = [e for e in B.edges if len(e.link_faces) == 2 and all(an_wand(v) for v in e.verts)
              and e.calc_face_angle() > math.radians(25)
              and any(abs(f.normal.dot(n_old)) > 0.08 or not all(an_wand(v) for v in f.verts) for f in e.link_faces)]
    print("Rundung: Kanten am Lochrand", len(kanten))
    bmesh.ops.bevel(B, geom=list(set(v for e in kanten for v in e.verts)) + kanten, offset=RUND, offset_type="OFFSET",
                    segments=5, profile=0.5, affect="EDGES", clamp_overlap=True)
    bmesh.ops.triangulate(B, faces=[f for f in B.faces if len(f.verts) > 3])
    B.to_mesh(om.data)
M2 = bmesh.new(); M2.from_mesh(om.data)
nm = sum(1 for e in M2.edges if not e.is_manifold)
print("Maul mit Kanal: Flächen", len(M2.faces), "nicht-mannigfaltig", nm, "Volumen %.1f cm³" % (M2.calc_volume(signed=True) / 1000))
blib.save_stl(M2, a[6])

# ---------------------------------------------------------------- Kopf austauschen
bpy.ops.wm.stl_import(filepath=a[5]); ko = bpy.context.selected_objects[0]
KO = bmesh.new(); KO.from_mesh(ko.data); KO.transform(ko.matrix_world)
bmesh.ops.delete(KO, geom=[f for f in KO.faces if (f.calc_center_median() - mz).length < R_TAUSCH], context="FACES")
bmesh.ops.delete(K, geom=[f for f in K.faces if (f.calc_center_median() - mz).length >= R_TAUSCH], context="FACES")
me = bpy.data.meshes.new("k"); K.to_mesh(me); KO.from_mesh(me)
bmesh.ops.delete(KO, geom=[v for v in KO.verts if not v.link_faces], context="VERTS")
grenz = [v for v in KO.verts if any(len(e.link_faces) == 1 for e in v.link_edges)]
bmesh.ops.remove_doubles(KO, verts=grenz, dist=2e-4)
rand = sum(1 for e in KO.edges if len(e.link_faces) == 1); nm = sum(1 for e in KO.edges if not e.is_manifold)
print("Kopf neu: Flächen", len(KO.faces), "Randkanten", rand, "nicht-mannigfaltig", nm)
# Fadenkanal Ø 8 mm durch den Kopf: Verlängerung der Maulöffnung von der Taschenwand bis durch die Rückseite (x = 0),
# dort 45°-Fase (Druckbettseite). Steht beim Druck (Rückseite unten) fast senkrecht.
if not os.environ.get("OHNE_KOPFKANAL"):
    ok_ = obj(KO, "kopf")
    t0 = 6.0                                           # Start im Maulbereich (Tasche), dort nur Luft
    t_ex = Hc.x / n_old.x                              # Abstand Hc -> Rückseite x = 0 entlang -n_old
    L2 = t_ex + 4 - t0
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=KANAL_R, depth=L2, location=Hc - n_old * (t0 + L2 / 2))
    c2 = bpy.context.active_object; c2.rotation_mode = "QUATERNION"; c2.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(n_old)
    FK = float(os.environ.get("KOPF_FASE", "1.0"))
    pe = Hc - n_old * t_ex                             # Austritt Rückseite
    bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=KANAL_R + FK + 2, radius2=KANAL_R - 0.01, depth=FK + 2,
                                    location=pe - n_old * 2 + n_old * ((FK + 2) / 2))
    c3 = bpy.context.active_object; c3.rotation_mode = "QUATERNION"; c3.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(n_old)
    v0 = KO.calc_volume(signed=True)
    for cu in (c2, c3):
        md = ok_.modifiers.new("k", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = cu; md.solver = "EXACT"
        bpy.context.view_layer.objects.active = ok_; bpy.ops.object.modifier_apply(modifier="k"); cu.hide_set(True)
    KO = bmesh.new(); KO.from_mesh(ok_.data)
    print("Kopf mit Fadenkanal: Austritt", tuple(round(x, 1) for x in pe), "Volumen -%.2f cm³" % ((v0 - KO.calc_volume(signed=True)) / 1000),
          "Randkanten", sum(1 for e in KO.edges if len(e.link_faces) == 1), "nicht-mannigfaltig", sum(1 for e in KO.edges if not e.is_manifold))
blib.save_stl(KO, a[7])
