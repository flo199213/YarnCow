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
if not os.environ.get("MUND_ALT"):       # Fadenöffnung Ø 8 mm: Vorlagen-Mund bleibt, alter Mund nicht mehr nötig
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


# Mitte der Fadenöffnung = Loch der Vorlage (dort sitzt in der Fläche ein Füll-Fächer, wird vom Ø 8 mm Loch entfernt)
if not os.environ.get("MUND_ALT"):
    fa = max((v for v in M.verts if (v.co - Hc).length < 12), key=lambda v: len(v.link_edges))
    dv = fa.co - Hc; Hc = Hc + (dv - n_old * dv.dot(n_old))
    q = Vector((0, 1, 0)); q = (q - n_old * q.dot(n_old)).normalized()
    Hc = Hc + q * float(os.environ.get("KANAL_DY", "1.4"))   # dünne Lamelle der Mundfurche rechts mit wegnehmen
    print("Fadenöffnung auf Vorlagen-Loch verschoben:", tuple(round(x, 2) for x in Hc), "Valenz", len(fa.link_edges))
om = obj(M, "maul")
L = (Hc.dot(n_old) + 1.0) - (t_bot - 1.0) / max(0.2, n.dot(n_old))
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=KANAL_R, depth=L, location=Hc + n_old * 1.0 - n_old * (L / 2))
cy = bpy.context.active_object
cy.rotation_mode = "QUATERNION"; cy.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(n_old)
mod = om.modifiers.new("kanal", "BOOLEAN"); mod.operation = "DIFFERENCE"; mod.object = cy; mod.solver = "EXACT"
bpy.context.view_layer.objects.active = om
bpy.ops.object.modifier_apply(modifier="kanal")
FASE = float(os.environ.get("KANAL_FASE", "0"))     # 45°-Trichter an der Öffnung (Faden läuft weich aus)
if FASE > 0:
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=KANAL_R - 0.01, radius2=KANAL_R + FASE + 4, depth=FASE + 4,
                                    location=Hc - n_old * FASE + n_old * ((FASE + 4) / 2))
    co = bpy.context.active_object
    co.rotation_mode = "QUATERNION"; co.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(n_old)
    mod = om.modifiers.new("fase", "BOOLEAN"); mod.operation = "DIFFERENCE"; mod.object = co; mod.solver = "EXACT"
    bpy.context.view_layer.objects.active = om
    bpy.ops.object.modifier_apply(modifier="fase")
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
blib.save_stl(KO, a[7])
