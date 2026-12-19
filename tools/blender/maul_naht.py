"""Maul/Kopf: Naht exakt entlang der geglätteten Farbgrenze der Original-3MF schneiden (Blender, bmesh).

1. Farben der Vorlage je Dreieck (h0_farbe.npy, aus cad/assets/kuh_vorlage.3mf): Maulbereich = größte zusammenhängende
   beige Fläche vorn (Farben 3, 4, 5), eingeschlossene Inseln gehören dazu.
2. Äußere Randschleife -> geschlossene Kurve, in 3D geglättet (Gauß, <sigma> mm) und auf die Oberfläche projiziert.
3. Schnitt: je Kurvenstück eine Ebene durch das Stück und die örtliche Flächennormale, nur auf die Dreiecke in der Nähe
   angewandt -> die Dreiecke werden genau entlang der Kurve geteilt (keine Treppen, keine Fetzen).
4. Maulfläche = von der beigen Fläche aus bis zur Schnittlinie; kleine abgetrennte Stücke gehen an die Umgebung.
Aufruf: blender -b -P maul_naht.py -- <vorlage_prefix> <farbe.npy> <sigma mm> <aus_maul_prefix> <aus_kopf_prefix> [kurve.json]
"""
import bpy, bmesh, sys, os, math, json
import numpy as np
from mathutils import Vector, kdtree
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib

a = sys.argv[sys.argv.index("--") + 1:]
R = blib.load_bin(a[0]); col = np.load(a[1]); sigma = float(a[2])
R.faces.ensure_lookup_table(); R.verts.ensure_lookup_table()
BEIGE = (3, 4, 5)
# 1. Maulbereich aus den Farben
FL = R.faces.layers.int.new("teil")
cand = set()
for f in R.faces:
    c = f.calc_center_median()
    if col[f.index] in BEIGE and c.x > 30 and abs(c.y) < 45 and 55 < c.z < 125:
        cand.add(f.index)
best = set(); seen = set()
for s in cand:
    if s in seen:
        continue
    comp = {s}; st = [s]; seen.add(s)
    while st:
        f = R.faces[st.pop()]
        for e in f.edges:
            for g in e.link_faces:
                if g.index in cand and g.index not in seen:
                    seen.add(g.index); comp.add(g.index); st.append(g.index)
    if len(comp) > len(best):
        best = comp
# Ausfransungen der Bemalung schließen: geodätisches Schließen (Dilatation + Erosion um <r> mm) auf den Flächen
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
r_sch = float(os.environ.get("SCHLIESSEN", "3.5"))
if r_sch > 0:
    bc = np.array([R.faces[i].calc_center_median()[:] for i in best]); lo = bc.min(0) - 3 * r_sch; hi = bc.max(0) + 3 * r_sch
    L = [f for f in R.faces if np.all((np.array(f.calc_center_median()[:]) > lo) & (np.array(f.calc_center_median()[:]) < hi))]
    li = {f.index: j for j, f in enumerate(L)}; cen = np.array([f.calc_center_median()[:] for f in L])
    ii = []; jj = []
    for f in L:
        for e in f.edges:
            for g in e.link_faces:
                if g is not f and g.index in li:
                    ii.append(li[f.index]); jj.append(li[g.index])
    ii = np.array(ii); jj = np.array(jj); ww = np.linalg.norm(cen[ii] - cen[jj], axis=1) + 1e-9
    G = coo_matrix((ww, (ii, jj)), shape=(len(L), len(L))).tocsr()
    src = [li[i] for i in best if i in li]
    d1 = dijkstra(G, indices=src, min_only=True, limit=r_sch)
    dil = np.isfinite(d1)
    d2 = dijkstra(G, indices=np.nonzero(~dil)[0], min_only=True, limit=r_sch)
    zu = ~np.isfinite(d2)
    neu = {L[j].index for j in np.nonzero(zu)[0]} | best
    # nur die Komponente, die das Maul enthält
    st = [next(iter(best))]; comp = set(st)
    while st:
        f = R.faces[st.pop()]
        for e in f.edges:
            for g in e.link_faces:
                if g.index in neu and g.index not in comp:
                    comp.add(g.index); st.append(g.index)
    print("Schließen", r_sch, "mm:", len(best), "->", len(comp), "Dreiecke")
    best = comp
# Unterseite: Naht in die Kante legen, an der das Maul ins Fell übergeht. Von der Farbfläche aus über glatte
# Fläche (Knick < KANTE_KNICK°) weiterwachsen, nur nach unten gewandte Dreiecke unterhalb der Maulmitte, max. KANTE_MAX mm.
k_knick = math.radians(float(os.environ.get("KANTE_KNICK", "15"))); k_max = float(os.environ.get("KANTE_MAX", "8"))
if k_max > 0:
    zm = sum((R.faces[i].calc_center_median() for i in best), Vector()) / len(best)
    def unten(f):
        return f.normal.z < -float(os.environ.get("KANTE_NZ", "0.65")) and f.calc_center_median().z < zm.z
    rand0 = [R.faces[i] for i in best]
    dist = {}; st = []
    for f in rand0:
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in best and g not in dist and unten(g) and f.normal.angle(g.normal, 0) < k_knick:
                    dist[g] = (g.calc_center_median() - f.calc_center_median()).length; st.append(g)
    while st:
        f = st.pop()
        for e in f.edges:
            if len(e.link_faces) != 2:
                continue
            for g in e.link_faces:
                if g is f or g.index in best or not unten(g) or f.normal.angle(g.normal, 0) >= k_knick:
                    continue
                d = dist[f] + (g.calc_center_median() - f.calc_center_median()).length
                if d < k_max and d < dist.get(g, 1e9):
                    dist[g] = d; st.append(g)
    print("Unterseite bis zur Kante:", len(dist), "Dreiecke dazu")
    best = best | {f.index for f in dist}
# dünne Ausläufer (bemalte Bartsträhnen) entfernen: geodätisches Öffnen (Erosion + Dilatation um <r> mm)
r_off = float(os.environ.get("OEFFNEN", "1.0"))
if r_off > 0 and r_sch > 0:
    inb = np.array([L[j].index in best for j in range(len(L))])
    d3 = dijkstra(G, indices=np.nonzero(~inb)[0], min_only=True, limit=r_off)
    kern = inb & ~np.isfinite(d3)
    sub = G[inb][:, inb]; ib = np.nonzero(inb)[0]; pos = {j: k for k, j in enumerate(ib)}
    d4 = dijkstra(sub, indices=[pos[j] for j in np.nonzero(kern)[0]], min_only=True, limit=r_off * 1.05)
    behalten = {L[ib[k]].index for k in np.nonzero(np.isfinite(d4))[0]}
    ausser = {i for i in best if i not in li}
    neu2 = behalten | ausser
    st = [max(neu2, key=lambda i: 0) ]
    st = [i for i in neu2 if R.faces[i].calc_center_median().x > zm.x][:1] or [next(iter(neu2))]
    comp = set(st)
    while st:
        f = R.faces[st.pop()]
        for e in f.edges:
            for g in e.link_faces:
                if g.index in neu2 and g.index not in comp:
                    comp.add(g.index); st.append(g.index)
    print("Öffnen", r_off, "mm:", len(best), "->", len(comp), "Dreiecke")
    best = comp
# eingeschlossene Inseln (Löcher in der Fläche) gehören dazu: nur die längste Randschleife zählt
edges = [e for i in best for e in R.faces[i].edges if sum(1 for g in e.link_faces if g.index in best) == 1]
loops = blib.loops_from_edges(edges)
outer = max(loops, key=lambda L: sum((L[i].co - L[i - 1].co).length for i in range(len(L))))
for i in best:
    R.faces[i][FL] = 1          # Farbfläche markieren (geteilte Dreiecke erben die Markierung)
if os.environ.get("NUR_FARBE"):
    b2 = R.copy(); b2.faces.ensure_lookup_table()
    bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.index not in best], context="FACES")
    blib.save_bin(b2, os.environ["NUR_FARBE"])
    b3 = R.copy(); b3.faces.ensure_lookup_table()
    bmesh.ops.delete(b3, geom=[f for f in b3.faces if f.index in best], context="FACES")
    blib.save_bin(b3, os.environ["NUR_FARBE"] + "_rest"); print("Farbfläche gespeichert"); sys.exit(0)
print("Maulfläche (Farbe)", len(best), "Dreiecke; Randschleifen", len(loops), "außen", len(outer), "Punkte")
# 2. Kurve glätten (gleichmäßig neu abtasten, Gauß), auf die Fläche projizieren
P = np.array([v.co[:] for v in outer]); Q = np.vstack([P, P[:1]])
s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
step = 0.1; t = np.arange(0, s[-1], step)
C = np.column_stack([np.interp(t, s, Q[:, k]) for k in range(3)])
k = int(4 * sigma / step); x = np.arange(-k, k + 1) * step; w = np.exp(-0.5 * (x / sigma) ** 2); w /= w.sum()
C = np.column_stack([np.convolve(np.r_[C[-k:, j], C[:, j], C[:k, j]], w, mode="valid") for j in range(3)])
bvh = BVHTree.FromBMesh(R)
C = [bvh.find_nearest(Vector(c))[0] for c in C[::3]]          # ~0.3 mm Abstand
N = [bvh.find_nearest(c)[1] for c in C]
print("Naht", len(C), "Punkte, Länge", round(sum((C[i] - C[i - 1]).length for i in range(len(C))), 1), "mm")
if len(a) > 5:
    json.dump([list(c) for c in C], open(a[5], "w"))
# 3. Schnitt entlang der Kurve (nur Dreiecke im Streifen um die Naht)
ck0 = kdtree.KDTree(len(C))
for i, c in enumerate(C):
    ck0.insert(c, i)
ck0.balance()
zone = {f for f in R.faces if ck0.find(f.calc_center_median())[2] < 3.0}
print("Streifen", len(zone), "Dreiecke")
cut_e = set()


def zbaum():
    zl = [f for f in zone if f.is_valid]
    t_ = kdtree.KDTree(len(zl))
    for j, f in enumerate(zl):
        t_.insert(f.calc_center_median(), j)
    t_.balance(); return t_, zl


zt, zl = zbaum(); frisch = []
for i in range(len(C)):
    if i % 25 == 0:
        zt, zl = zbaum(); frisch = []
    p0, p1 = C[i - 1], C[i]; m = (p0 + p1) / 2; rr = (p1 - p0).length / 2 + 1.2
    nrm = (N[i - 1] + N[i]).normalized(); pn = (p1 - p0).cross(nrm).normalized()
    near = {zl[j] for _, j, _ in zt.find_range(m, rr)} | {f for f in frisch if f.is_valid and (f.calc_center_median() - m).length < rr}
    near = [f for f in near if f.is_valid]
    if not near:
        continue
    vs = {v for f in near for v in f.verts}; es = {e for f in near for e in f.edges}
    r = bmesh.ops.bisect_plane(R, geom=list(vs) + list(es) + near, plane_co=m, plane_no=pn)
    nf = {f for x in r["geom"] if isinstance(x, bmesh.types.BMFace) for f in [x]}
    for e in r["geom_cut"]:
        if isinstance(e, bmesh.types.BMEdge):
            cut_e.add(e)
    zone |= nf; frisch += list(nf)
# Grenzkanten: Schnittkanten, die auf der geglätteten Kurve liegen
ck = kdtree.KDTree(len(C))
for i, c in enumerate(C):
    ck.insert(c, i)
ck.balance()


def dist_curve(p):
    _, i, _ = ck.find(p); best = 1e9
    for j in (i - 1, i):
        p0, p1 = C[j], C[(j + 1) % len(C)]; d = p1 - p0
        tt = max(0.0, min(1.0, (p - p0).dot(d) / max(d.length_squared, 1e-12)))
        best = min(best, (p - (p0 + d * tt)).length)
    return best


auf = {}
def an(v):
    if v not in auf:
        auf[v] = dist_curve(v.co) < 0.06
    return auf[v]
grenze = {e for f in zone if f.is_valid for e in f.edges if an(e.verts[0]) and an(e.verts[1])}
print("Schnittkanten", len(cut_e), "davon auf der Naht", len(grenze))
deg = {}
for e in grenze:
    for v in e.verts:
        deg[v] = deg.get(v, 0) + 1
ends = [v for v, d in deg.items() if d == 1]
print("Nahtlinie: offene Enden", len(ends), [tuple(round(c, 2) for c in v.co) for v in ends[:10]])
if os.environ.get("NUR_DIAG"):
    sys.exit(0)
# 4. Maulfläche: Dreiecke im Streifen nach der Seite der Naht (innen/außen), übrige von innen her gefüllt
def seite(p):
    _, i, _ = ck.find(p)
    j = min((i - 1, i), key=lambda j: (p - (C[j] + C[(j + 1) % len(C)]) / 2).length)
    p0, p1 = C[j], C[(j + 1) % len(C)]
    return (p - (p0 + p1) / 2).dot((p1 - p0).cross(N[j]))
mitte = sum((c for c in C), Vector()) / len(C)
ori = sum((mitte - C[j]).dot((C[(j + 1) % len(C)] - C[j]).cross(N[j])) for j in range(len(C)))
sg = 1 if ori > 0 else -1
R.faces.ensure_lookup_table()
zl = {f for f in zone if f.is_valid}
innen = {f for f in zl if sg * seite(f.calc_center_median()) > 0}
bvh2 = BVHTree.FromBMesh(R)
loc, nrm, idx, d = bvh2.find_nearest(mitte + Vector((20, 0, 0)))
start = R.faces[idx]
maul = {start}; st = [start]
while st:
    f = st.pop()
    for e in f.edges:
        if e in grenze:            # die Nahtlinie ist eine harte Grenze
            continue
        for g in e.link_faces:
            if g not in maul and ((g not in zl and g[FL] == 1) or g in innen):
                maul.add(g); st.append(g)
# kleine Inseln im Streifen der jeweils anderen Seite zuschlagen (Kopf-Flecken im Maul, Maul-Flecken am Kopf)
for _ in range(3):
    flip = 0
    for lab in (False, True):
        seen = set()
        for f0 in zl:
            if not f0.is_valid or (f0 in maul) != lab or f0 in seen:
                continue
            comp = {f0}; st = [f0]; seen.add(f0); frei = False
            while st and not frei:
                f = st.pop()
                for e in f.edges:
                    for g in e.link_faces:
                        if (g in maul) == lab and g not in comp:
                            if g not in zl:
                                frei = True
                            comp.add(g); seen.add(g); st.append(g)
            if not frei and sum(f.calc_area() for f in comp) < 25:
                flip += len(comp)
                if lab:
                    maul -= comp
                else:
                    maul |= comp
    print("Inseln umgeschlagen", flip)
    if not flip:
        break
# Maul-Dreiecke, die nahe der Naht klar außerhalb liegen (Fasern in Nachbarsträhnen), gehen an den Kopf
aus = {f for f in maul if ck.find(f.calc_center_median())[2] < 4.0 and sg * seite(f.calc_center_median()) < -0.15} if os.environ.get("AUSSEN_WEG") else set()
maul -= aus; print("außerhalb der Naht entfernt", len(aus))
# Abschluss: vom Maul nur das zusammenhängende Hauptstück (über die Naht hinweg nicht verbunden) ...
seen = set(); teile = []
for f0 in maul:
    if f0 in seen:
        continue
    comp = {f0}; st = [f0]; seen.add(f0)
    while st:
        f = st.pop()
        for e in f.edges:
            if e in grenze:
                continue
            for g in e.link_faces:
                if g in maul and g not in seen:
                    seen.add(g); comp.add(g); st.append(g)
    teile.append(comp)
haupt = max(teile, key=len); weg = len(maul) - len(haupt); maul = set(haupt)
# ... und kleine Kopfstücke am Maul (< 25 mm², ohne Verbindung zum übrigen Kopf) gehen ans Maul
dazu = 0; seen = set()
for f0 in [g for f in maul for e in f.edges for g in e.link_faces if g not in maul]:
    if f0 in seen:
        continue
    comp = {f0}; st = [f0]; seen.add(f0); A = f0.calc_area(); gross = False
    while st and not gross:
        f = st.pop()
        for e in f.edges:
            for g in e.link_faces:
                if g not in maul and g not in comp:
                    comp.add(g); seen.add(g); st.append(g); A += g.calc_area()
                    if A > 25 or len(comp) > 20000:
                        gross = True
    if not gross and not (comp & aus):
        maul |= comp; dazu += len(comp)
print("Abschluss: Maul-Splitter entfernt", weg, "Kopf-Splitter zum Maul", dazu)
print("Maul", len(maul), "Flächen", round(sum(f.calc_area() for f in maul), 1), "mm²; Kopf", len(R.faces) - len(maul))
for f in R.faces:
    f[FL] = int(f in maul)
for out, keep in ((a[3], 1), (a[4], 0)):
    b = R.copy(); L = b.faces.layers.int["teil"]
    bmesh.ops.delete(b, geom=[f for f in b.faces if f[L] != keep], context="FACES")
    bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS")
    blib.save_bin(b, out)
