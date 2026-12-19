"""Maul-Details (Blender, bmesh + exakte Booleans).

1. Grübchen: das Grübchen am Mundwinkel links im Bild (Kuh-links, y > 0) wird als Hohlform abgenommen
   (Grubenfläche + Deckel) und am anderen Mundwinkel in Verlängerung der Mundfurche eingesetzt
   (gespiegelte Lage, Original-Form).
2. Nasenlöcher: Rand jedes Nasenlochs (Tiefenlinie NASE_RAND unter der geglätteten Haut) wird geglättet
   und als Prisma entlang der Achse a (Grube voll sichtbar, <= 40° zur Steckrichtung) durch das ganze Maul
   gebohrt. Der Einsatz ist das Maulvolumen im Prisma (Vorderseite = Original-Nasenloch), PRESS kleiner,
   EINSATZ_L hinter der tiefsten Stelle abgeschnitten; er wird von hinten eingepresst und bündig gedrückt.
Aufruf: blender -b -P maul_extras.py -- <maul.stl> <maul_koerper.json> <aus_maul.stl> <aus_prefix_einsatz>
Env NUR_DIAG=1: nur Gruben/Umrisse speichern (schnelle Bilder).
"""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from scipy import sparse
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib

NASE_RAND = 0.3      # mm unter der Haut = Nasenlochrand
PRESS = 0.15
EINSATZ_L = 4.0      # Einsatz reicht so weit hinter die tiefste Stelle
GRUBE_R, GRUBE_HUB = 2.1, 0.8
GLATT_IT = 6
# Lage in Frontansicht (u = rechts im Bild ~ +y, w = oben), gemessen am aktuellen Maul
NASEN = {"nasenloch_rechts": (-13.5, 121.0), "nasenloch_links": (18.0, 117.5)}
GRUBE_R_UW, SPITZE_R_UW = (19.35, 104.8), (18.0, 104.2)      # vorhandenes Grübchen + Furchenende
SPITZE_L_UW, FURCHE_L_UW = (-15.1, 107.4), (-13.0, 105.5)    # Furchenende ohne Grübchen + Punkt davor

a = sys.argv[sys.argv.index("--") + 1:]
J = json.load(open(a[1])); n = Vector(J["n"]).normalized()
up = Vector((0, 0, 1)); up = (up - up.dot(n) * n).normalized(); rgt = up.cross(n)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.wm.stl_import(filepath=a[0]); om = bpy.context.selected_objects[0]
bm = bmesh.new(); bm.from_mesh(om.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
bm.verts.index_update(); bm.faces.index_update(); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
V = np.array([v.co[:] for v in bm.verts]); NV = len(V)
E = np.array([[e.verts[0].index, e.verts[1].index] for e in bm.edges])
Ad = sparse.coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(NV, NV)).tocsr()
W = sparse.diags(1 / np.asarray(Ad.sum(1)).ravel()) @ Ad
S = V.copy()
for _ in range(800):
    S = 0.5 * S + 0.5 * (W @ S)
Nr = np.array([v.normal[:] for v in bm.verts])
D = ((V - S) * Nr).sum(1)
nn = np.array(n[:]); U = V @ np.array(rgt[:]); Wv = V @ np.array(up[:]); T = V @ nn
vorn = T > np.percentile(T, 40)


def punkt(uw, r=0.6):
    k = np.where(vorn & (np.hypot(U - uw[0], Wv - uw[1]) < r))[0]
    return k[np.argmax(T[k])]


def obj(b, name):
    me = bpy.data.meshes.new(name); b.to_mesh(me); o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o); return o


def boolean(o, cutter, op):
    m = o.modifiers.new("b", "BOOLEAN"); m.operation = op; m.object = cutter; m.solver = "EXACT"
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="b")
    cutter.hide_set(True)
    t = bmesh.new(); t.from_mesh(o.data); print("  Boolean", op, cutter.name, "-> Volumen %.1f mm³" % t.calc_volume(signed=True))


def ebene(idx):
    P = V[idx]; c = P.mean(0); _, _, vt = np.linalg.svd(P - c); e = vt[2] * np.sign(vt[2] @ nn); return c, e


# ---------------------------------------------------------------- 1. Grübchen
iR = punkt(GRUBE_R_UW); cR3 = V[iR]
ring = np.where(vorn & (np.linalg.norm(V - cR3, axis=1) > GRUBE_R + 0.1) & (np.linalg.norm(V - cR3, axis=1) < GRUBE_R + 1.0) & (D > -0.15))[0]
pc, eR = ebene(ring)
cR = cR3 + eR * ((pc - cR3) @ eR)                        # Grubenmitte auf Hautebene
def rahmen(c, e, tip, spiegel):
    e1 = c - tip; e1 -= e * (e1 @ e); l = np.linalg.norm(e1); e1 /= l
    e2 = np.cross(e, e1) * (-1 if spiegel else 1); return np.c_[e1, e2, e], l
tipR = V[punkt(SPITZE_R_UW)]
MR, lR = rahmen(cR, eR, tipR, False)
tipL = V[punkt(SPITZE_L_UW)]; furL = V[punkt(FURCHE_L_UW)]
dirL = tipL - furL
iL0 = np.where(vorn & (np.linalg.norm(V - tipL, axis=1) < 4) & (np.linalg.norm(V - tipL, axis=1) > 2.5) & (D > -0.15))[0]
pcL, eL = ebene(iL0)
dirL -= eL * (dirL @ eL); dirL /= np.linalg.norm(dirL)
cL = tipL + dirL * lR * float(os.environ.get("GRUBE_ABST", "0.75")); cL += eL * ((pcL - cL) @ eL)
ML, _ = rahmen(cL, eL, tipL, True)
print("Grübchen rechts", cR.round(2), "-> links", cL.round(2), "Abstand Furchenende %.2f" % lR)
# Hohlform: Höhenfeld des vorhandenen Grübchens (Strahlen entlang der Grubenachse, Polarraster), Rand angehoben,
# Wand + Deckel; gespiegelt in den Rahmen am anderen Mundwinkel
from mathutils.bvhtree import BVHTree
bvh = BVHTree.FromBMesh(bm)
NR, NA = 28, 96
Z = np.zeros((NR + 1, NA))
for i in range(NR + 1):
    r = GRUBE_R * i / NR
    for j in range(NA):
        ph = 2 * math.pi * j / NA; q = np.array([r * math.cos(ph), r * math.sin(ph), 3.0])
        hit = bvh.ray_cast(Vector(cR + MR @ q), Vector(-eR), 8.0)
        Z[i, j] = ((np.array(hit[0][:]) - cR) @ eR) if hit[0] else 0.0
for _ in range(GLATT_IT):                     # Treppen der Steilwand (Strahlen fast parallel) glätten
    Zn = Z.copy()
    Zn[1:-1] = (2 * Z[1:-1] + Z[:-2] + Z[2:] + np.roll(Z[1:-1], 1, 1) + np.roll(Z[1:-1], -1, 1)) / 6
    Zn[0] = Z[1].mean() * 0.5 + Z[0].mean() * 0.5
    Z = Zn
G = bmesh.new(); grid = []
for i in range(NR + 1):
    r = GRUBE_R * i / NR; row = []
    s_ = min(1, max(0, (r - 1.5) / (GRUBE_R - 1.5))); lift = GRUBE_HUB * s_ * s_ * (3 - 2 * s_)
    for j in range(NA if i else 1):
        ph = 2 * math.pi * j / NA
        row.append(G.verts.new(Vector(cL + ML @ np.array([r * math.cos(ph), r * math.sin(ph), Z[i, j] + lift]))))
    grid.append(row)
for j in range(NA):
    G.faces.new((grid[0][0], grid[1][j], grid[1][(j + 1) % NA]))
for i in range(1, NR):
    for j in range(NA):
        k = (j + 1) % NA; G.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][k], grid[i][k]))
loop = grid[NR]; loops = [loop]
top = [G.verts.new(v.co + Vector(eL) * 1.5) for v in loop]
for i in range(NA):
    j = (i + 1) % NA; G.faces.new((loop[i], top[i], top[j], loop[j]))
G.faces.new(top)
bmesh.ops.recalc_face_normals(G, faces=G.faces)
if G.calc_volume(signed=True) < 0:
    bmesh.ops.reverse_faces(G, faces=G.faces)
_bv = BVHTree.FromBMesh(G); _ov = _bv.overlap(_bv)
G.faces.ensure_lookup_table()
_ov = [(i, j) for i, j in _ov if i < j and not (set(G.faces[i].verts) & set(G.faces[j].verts))]
print("Grübchen-Hohlform Volumen %.2f mm³" % G.calc_volume(signed=True), "Selbstschnitte", len(_ov))
print("Grübchen-Hohlform Flächen", len(G.faces), "Randschleifen", len(loops), "offen", sum(1 for e in G.edges if not e.is_manifold))

# ---------------------------------------------------------------- 2. Nasenlöcher
FV = np.array([[v.index for v in f.verts] for f in bm.faces])
FN = np.array([f.normal[:] for f in bm.faces]); FA = np.array([f.calc_area() for f in bm.faces])
nasen = {}
for name, uw in NASEN.items():
    s0 = punkt(uw, 3.0); c0 = V[s0]
    tief = (D < -NASE_RAND) & (np.linalg.norm(V - c0, axis=1) < 12)
    tf = tief[FV].all(1)
    fi = np.where(tf)[0]
    # Flächen-Nachbarschaft über gemeinsame Kanten
    ed = {}
    for k in fi:
        for x, y in ((0, 1), (1, 2), (2, 0)):
            ed.setdefault(frozenset((FV[k, x], FV[k, y])), []).append(k)
    pr = [(l[0], l[1]) for l in ed.values() if len(l) == 2]
    pos = {k: i for i, k in enumerate(fi)}
    G2 = sparse.coo_matrix((np.ones(len(pr)), ([pos[p] for p, q in pr], [pos[q] for p, q in pr])), shape=(len(fi), len(fi)))
    _, lab = connected_components(G2, directed=False)
    kn = np.linalg.norm(V[FV[fi]].mean(1) - c0, axis=1)
    grube = fi[lab == lab[np.argmin(kn)]]
    # Achse: Grube möglichst voll sichtbar, höchstens 40° zur Steckrichtung
    best = None
    for th in np.radians(np.arange(0, 41, 4)):
        for ph in np.radians(np.arange(0, 360, 15 if th > 0 else 360)):
            e1 = np.cross(nn, [0, 0, 1]); e1 /= np.linalg.norm(e1); e2 = np.cross(nn, e1)
            ax = nn * math.cos(th) + math.sin(th) * (e1 * math.cos(ph) + e2 * math.sin(ph))
            sicht = FA[grube][FN[grube] @ ax > 0.05].sum() / FA[grube].sum()
            if best is None or sicht > best[0] + 1e-4:
                best = (sicht, ax)
    sicht, ax = best
    # Randschleife der Grube
    gset = set(grube.tolist()); ecount = {}
    for k in grube:
        for x, y in ((0, 1), (1, 2), (2, 0)):
            key = frozenset((FV[k, x], FV[k, y])); ecount[key] = ecount.get(key, 0) + 1
    redges = [bm.edges.get((bm.verts[i], bm.verts[j])) for i, j in (tuple(k) for k, c in ecount.items() if c == 1)]
    lp = max(blib.loops_from_edges([e for e in redges if e]), key=len)
    P = np.array([v.co[:] for v in lp])
    b1 = np.cross(ax, [0, 0, 1]); b1 /= np.linalg.norm(b1); b2 = np.cross(ax, b1)
    Q = np.c_[P @ b1, P @ b2]
    # gleichmäßig neu abtasten + glätten (geschlossen)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[Q, Q[:1]], axis=0), axis=1))]
    tt = np.linspace(0, seg[-1], 160, endpoint=False)
    Qr = np.c_[np.interp(tt, seg, np.r_[Q[:, 0], Q[0, 0]]), np.interp(tt, seg, np.r_[Q[:, 1], Q[0, 1]])]
    k = np.exp(-0.5 * (np.arange(-12, 13) / 4.0) ** 2); k /= k.sum()
    Qs = np.array([np.convolve(np.r_[Qr[-12:, i], Qr[:, i], Qr[:12, i]], k, "valid") for i in range(2)]).T
    if np.cross(np.r_[Qs[1:], Qs[:1]] - Qs, Qs).sum() > 0:      # gegen Uhrzeigersinn
        Qs = Qs[::-1]
    t_rand = (P @ ax).max(); t_tief = (V[FV[grube]].reshape(-1, 3) @ ax).min()
    nasen[name] = dict(ax=ax, b1=b1, b2=b2, Q=Qs, t_rand=t_rand, t_tief=t_tief, sicht=sicht, grube=grube)
    print(name, "Grube Flächen", len(grube), "Fläche %.1f mm²" % FA[grube].sum(), "Achse", ax.round(3),
          "Winkel zu n %.0f°" % math.degrees(math.acos(ax @ nn)), "sichtbar %.1f %%" % (100 * sicht),
          "Tiefe %.1f" % (t_rand - t_tief), "Umriss %.1f x %.1f" % tuple(np.ptp(Qs, 0)))


def versatz(Q, d):
    """2D-Umriss (gegen Uhrzeigersinn) um d nach außen (d<0 innen)."""
    tg = np.r_[Q[1:], Q[:1]] - np.r_[Q[-1:], Q[:-1]]; nr = np.c_[tg[:, 1], -tg[:, 0]]
    nr /= np.linalg.norm(nr, axis=1)[:, None]; return Q + d * nr


def prisma(N, Q, t0, t1):
    b = bmesh.new(); ax, b1, b2 = N["ax"], N["b1"], N["b2"]
    lo = [b.verts.new(Vector(q[0] * b1 + q[1] * b2 + t0 * ax)) for q in Q]
    hi = [b.verts.new(Vector(q[0] * b1 + q[1] * b2 + t1 * ax)) for q in Q]
    for i in range(len(Q)):
        j = (i + 1) % len(Q); b.faces.new((lo[i], lo[j], hi[j], hi[i]))
    b.faces.new(hi); b.faces.new(lo[::-1]); bmesh.ops.recalc_face_normals(b, faces=b.faces); return b


if os.environ.get("NUR_DIAG"):
    for name, N in nasen.items():
        g = bmesh.new(); m = {}
        for k in N["grube"]:
            g.faces.new([m.setdefault(i, g.verts.new(Vector(V[i]))) for i in FV[k]])
        blib.save_stl(g, f"{a[3]}_{name}_grube.stl")
        blib.save_stl(prisma(N, N["Q"], N["t_rand"] - 0.05, N["t_rand"] + 0.05), f"{a[3]}_{name}_umriss.stl")
    blib.save_stl(G, f"{a[3]}_grube_form.stl")
    sys.exit(0)

# ---------------------------------------------------------------- Booleans
om = obj(bm, "maul_neu")
for name, N in nasen.items():
    tl = (V @ N["ax"]).min() - 3
    cut = obj(prisma(N, N["Q"], tl, N["t_rand"] + 5), "bohr_" + name)
    boolean(om, cut, "DIFFERENCE")
cut = obj(G, "grube"); boolean(om, cut, "DIFFERENCE")
Mx = bmesh.new(); Mx.from_mesh(om.data)
print("Maul neu: Flächen", len(Mx.faces), "nicht-mannigfaltig", sum(1 for e in Mx.edges if not e.is_manifold),
      "Volumen %.2f cm³" % (Mx.calc_volume(signed=True) / 1000))
blib.save_stl(Mx, a[2])
out = {}
for name, N in nasen.items():
    eo = obj(bm, "e_" + name)
    cut = obj(prisma(N, versatz(N["Q"], -PRESS), N["t_tief"] - EINSATZ_L, N["t_rand"] + 5), "p_" + name)
    boolean(eo, cut, "INTERSECT")
    B = bmesh.new(); B.from_mesh(eo.data)
    print(name, "Einsatz: Flächen", len(B.faces), "nicht-mannigfaltig", sum(1 for e in B.edges if not e.is_manifold),
          "Volumen %.1f mm³" % B.calc_volume(signed=True), "Länge %.1f" % (N["t_rand"] - N["t_tief"] + EINSATZ_L))
    blib.save_stl(B, f"{a[3]}_{name}.stl")
    out[name] = dict(achse=list(N["ax"]), t_rand=N["t_rand"], t_tief=N["t_tief"], sichtbar=N["sicht"])
json.dump(dict(nasen=out, grube_links=list(cL), grube_rechts=list(cR)), open(a[3] + "_extras.json", "w"), indent=1)
