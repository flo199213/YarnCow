"""Zweiteilige Augen nach dem Foto (Blender, bmesh + exakte Booleans).

Je Auge (Maße aus dem Nahfoto, Größe an den Augenstellen der Vorlage):
- weißes Auge: ovale Wölbung mit flacher Rückseite in der Kopftasche (Presspassung), vorn eine ovale Mulde
  für die Pupille (zur Nase hin und leicht nach unten versetzt) und ein ovaler Zapfen oben in der Pupille;
- schwarze Pupille: ovale Kappe mit flacher Rückseite, folgt vorn der Augenwölbung (etwas erhaben), mit Loch,
  durch das der weiße Zapfen bündig als Glanzpunkt kommt.
Beide Teile liegen flach (Rückseite aufs Bett). Kopf: alte Augen komplett weg: ovale Tasche + Lidmulde
(Kegel), Rand der Mulde weich geglättet.
Aufruf: blender -b -P augen.py -- <h0-Präfix> <h0_farbe.npy> <kopf.stl> <aus_kopf.stl> <aus_dir>
Env NUR_TEILE=1: nur Augenteile (schnelle Bilder).
"""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib

C_EYE = 6
PRESS = 0.15
R_UMRISS = float(os.environ.get("R_UMRISS", "5.6"))     # Augenumriss (Vorlage: schwarz bis r 5,4 / 5,9)
GRIP = 3.0                                              # Rückseite so weit unter dem Augenrand
TEIL_TIEF = 1.0                                         # Trennebene weiß/schwarz unter dem Augenrand
MULDE_K = float(os.environ.get("MULDE_K", "0.8"))       # Lidmulde: radiale Aufweitung je mm nach vorn
MULDE_EIN = 0.25
RAND_B = float(os.environ.get("RAND_B", "1.2"))                                        # Augenrand sitzt so tief in der Mulde
GLANZ_AB, GLANZ_AUF = 0.36, 0.36                        # Glanzpunkt-Mitte relativ zum Umriss (rechts, oben)
GLANZ_A, GLANZ_B, GLANZ_DREH = 1.25, 1.55, -25.0        # Halbachsen (mm), Drehung (°)
SEG = 192

a = sys.argv[sys.argv.index("--") + 1:]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
V = np.fromfile(a[0] + "_v.bin").reshape(-1, 3); F = np.fromfile(a[0] + "_f.bin", dtype=np.int32).reshape(-1, 3)
col = np.load(a[1])
T = V[F]; ct = T.mean(1); cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = np.linalg.norm(cr, axis=1) / 2
out_dir = a[4]


def obj(b, name):
    me = bpy.data.meshes.new(name); b.to_mesh(me); o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o); return o


def boolean(o, cutter, op, tol=False):
    m = o.modifiers.new("b", "BOOLEAN"); m.operation = op; m.object = cutter; m.solver = "EXACT"
    if tol:
        m.use_self = True
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="b"); cutter.hide_set(True)


def drehkoerper(profil, P, ax, e1, e2, seg=SEG):
    """geschlossener Drehkörper aus Profil [(r, t), ...] (erster und letzter Punkt auf der Achse)."""
    b = bmesh.new(); ringe = []
    for r, t in profil:
        if r < 1e-9:
            ringe.append([b.verts.new(Vector(P + ax * t))])
        else:
            ringe.append([b.verts.new(Vector(P + ax * t + r * (e1 * math.cos(2 * math.pi * k / seg) + e2 * math.sin(2 * math.pi * k / seg))))
                          for k in range(seg)])
    for A_, B_ in zip(ringe[:-1], ringe[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            if len(A_) == 1:
                b.faces.new((A_[0], B_[k], B_[j]))
            elif len(B_) == 1:
                b.faces.new((A_[k], B_[0], A_[j]))
            else:
                b.faces.new((A_[k], B_[k], B_[j], A_[j]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if b.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces)
    return b


def oval_prisma(P, ax, e1, e2, cu, cv, A, B, rot, t0, t1, seg=96):
    b = bmesh.new(); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = []
    for k in range(seg):
        x, y = A * math.cos(2 * math.pi * k / seg), B * math.sin(2 * math.pi * k / seg)
        pts.append((cu + c * x - s * y, cv + s * x + c * y))
    lo = [b.verts.new(Vector(P + ax * t0 + e1 * u + e2 * v)) for u, v in pts]
    hi = [b.verts.new(Vector(P + ax * t1 + e1 * u + e2 * v)) for u, v in pts]
    for k in range(seg):
        j = (k + 1) % seg; b.faces.new((lo[k], lo[j], hi[j], hi[k]))
    b.faces.new(hi); b.faces.new(lo[::-1]); bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if b.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces)
    return b



# Maße aus dem Nahfoto (Verhältnisse) auf die Augenstellen der Vorlage
AW, BW = float(os.environ.get("AW", "5.6")), float(os.environ.get("BW", "7.2"))   # weiß: Halbachsen quer/hoch
AP, BP = float(os.environ.get("AP", "4.15")), float(os.environ.get("BP", "6.35"))   # Pupille
P_NASE, P_AB = 0.65, 0.05                                 # Pupillen-Versatz zur Nase / nach unten
G_A, G_B = 0.31 * AP, 0.31 * BP                          # Glanzpunkt-Halbachsen
G_AUF = 0.22 * 2 * BP                                    # Glanzpunkt über Pupillenmitte
G_RECHTS = {"auge_rechts": 0.076 * 2 * AP, "auge_links": 0.076 * 2 * AP}   # im Bild nach rechts (beide gleich: druckbarer Steg)
WOELB = float(os.environ.get("WOELB", "1.6"))            # Wölbung weiß (Rand -> Mitte)
LIFT, REC = 0.5, 0.7                                     # Pupille steht vor / Mulde unter Augenrand
NB = 40
FREI = float(os.environ.get("FREI", "1.5"))              # rechtes Auge: freier Einsetzweg (Abstand zum Weiß)


def ring_pts(cu, cv, A, B, seg=SEG):
    return [(cu + A * math.cos(2 * math.pi * k / seg), cv + B * math.sin(2 * math.pi * k / seg)) for k in range(seg)]


def oval_feld(P, ax, e1, e2, cu, cv, A, B, front, t_back, seg=SEG, nb=None):
    """geschlossener Körper: ovaler Umriss, vorn Höhenfeld front(u, v), hinten Ebene t_back."""
    b = bmesh.new(); V_ = lambda u, v, t: b.verts.new(Vector(P + ax * t + e1 * u + e2 * v))
    top = V_(cu, cv, front(cu, cv)); ringe = []
    nb = nb or NB
    for i in range(1, nb + 1):
        s = math.sin(0.5 * math.pi * i / nb) if nb == NB else i / nb
        ringe.append([V_(u, v, front(u, v)) for u, v in ring_pts(cu, cv, A * s, B * s, seg)])
    tb = t_back if callable(t_back) else (lambda u, v: t_back)
    unten = [V_(u, v, tb(u, v)) for u, v in ring_pts(cu, cv, A, B, seg)]
    mitte = V_(cu, cv, tb(cu, cv))
    for k in range(seg):
        j = (k + 1) % seg; b.faces.new((top, ringe[0][k], ringe[0][j]))
    for R0, R1 in zip(ringe[:-1] + [ringe[-1]], ringe[1:] + [unten]):
        for k in range(seg):
            j = (k + 1) % seg; b.faces.new((R0[k], R1[k], R1[j], R0[j]))
    for k in range(seg):
        j = (k + 1) % seg; b.faces.new((mitte, unten[j], unten[k]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if b.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces)
    return b


def oval_loft(P, ax, e1, e2, prof, seg=SEG):
    """Körper aus Ringen [(d, t)]: Ellipse (AW+d, BW+d) auf Höhe t; Anfang/Ende mit Deckel."""
    b = bmesh.new(); R_ = []
    for d, t in prof:
        R_.append([b.verts.new(Vector(P + ax * t + e1 * u + e2 * v)) for u, v in ring_pts(0, 0, AW + d, BW + d, seg)])
    for R0, R1 in zip(R_[:-1], R_[1:]):
        for k in range(seg):
            j = (k + 1) % seg; b.faces.new((R0[k], R1[k], R1[j], R0[j]))
    b.faces.new(R_[0][::-1]); b.faces.new(R_[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if b.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces)
    return b


def ell_abstand(u, v, A, B):
    """Abstand d (Ellipsen-Offset): (u/(A+d))² + (v/(B+d))² = 1, Bisektion."""
    lo, hi = -min(A, B) + 1e-3, 40.0
    for _ in range(40):
        m_ = 0.5 * (lo + hi)
        if (u / (A + m_)) ** 2 + (v / (B + m_)) ** 2 > 1: lo = m_
        else: hi = m_
    return 0.5 * (lo + hi)


def rahmen(ax):
    e2 = np.array([0, 0, 1.0]); e2 = e2 - ax * (e2 @ ax); e2 /= np.linalg.norm(e2); e1 = np.cross(e2, ax)
    return (-e1 if e1[1] < 0 else e1), e2                # e1 = im Bild rechts (+y), e2 = oben


# alte Augen der Vorlage
alt = {}
for s, name in ((1, "auge_links"), (-1, "auge_rechts")):
    m = (col == C_EYE) & (np.sign(ct[:, 1]) == s)
    ax = cr[m].sum(0); ax /= np.linalg.norm(ax)
    P = (ct[m] * ar[m, None]).sum(0) / ar[m].sum()
    rel = ct[m] - P; t = rel @ ax; P = P + ((rel - np.outer(t, ax)) * ar[m, None]).sum(0) / ar[m].sum()
    alt[name] = (P, ax)
# symmetrische neue Lage: Mittel aus Auge und gespiegeltem Gegenauge
SP = np.array([1, -1, 1.0])
neu_lage = {}
for name, gegen in (("auge_links", "auge_rechts"), ("auge_rechts", "auge_links")):
    P = 0.5 * (alt[name][0] + alt[gegen][0] * SP); ax = alt[name][1] + alt[gegen][1] * SP; ax /= np.linalg.norm(ax)
    ein = float(os.environ.get("EIN_" + name.split("_")[1].upper(), {"auge_links": "0", "auge_rechts": "16.5"}[name]))
    auf = float(os.environ.get("AUF_" + name.split("_")[1].upper(), {"auge_links": "0", "auge_rechts": "3.9"}[name]))
    P = P - np.array([0, np.sign(P[1]) * ein, -auf])          # zur Mitte (Vorgabe Auftraggeber: nur rechtes Auge)
    neu_lage[name] = (P, ax)
    print(name, "alt", alt[name][0].round(2), alt[name][1].round(3), "-> neu", P.round(2), ax.round(3),
          "Gierwinkel %.1f°" % math.degrees(math.atan2(abs(ax[1]), ax[0])))

# ---------------------------------------------------------------- Kopf: alte Augen glatt zumachen
from mathutils.bvhtree import BVHTree
bpy.ops.wm.stl_import(filepath=a[2]); ko = bpy.context.selected_objects[0]
K = bmesh.new(); K.from_mesh(ko.data); K.transform(ko.matrix_world); v0 = K.calc_volume(signed=True)
bpy.data.objects.remove(ko)
FSEG, FNB = int(os.environ.get("FSEG", "128")), int(os.environ.get("FNB", "28")); RF = float(os.environ.get("RF", "7.0")); RF_AB = float(os.environ.get("RF_AB", "7.0")); NA = 128; NF = int(os.environ.get("NF", "10"))


def tiefster_treffer(bvh, o, d, tmin):
    """tiefster eintretender Treffer entlang d (Fläche unter überhängenden Strähnen)."""
    best = None; p = Vector(o); dd = Vector(d)
    for _ in range(20):
        hit = bvh.ray_cast(p, dd)
        if hit[0] is None:
            break
        t_ = (hit[0] - Vector(o)).dot(dd)
        if hit[1].dot(dd) < 0:
            best = t_
        p = hit[0] + dd * 1e-3
    return best




def vereint(bs):
    me = bpy.data.meshes.new("v"); b = bmesh.new()
    for x in bs:
        x.to_mesh(me); b.from_mesh(me)
    return b


# alte Augenstellen: Ringnut + Kugel als Netzbereich löschen, Loch mit Ringen füllen, biharmonisch glätten
from scipy import sparse
from scipy.sparse.linalg import spsolve
R_DEL, T_DEL = float(os.environ.get("R_DEL", "7.0")), float(os.environ.get("T_DEL", "3.0"))
for name, (P, ax) in alt.items():
    K.faces.ensure_lookup_table()
    def lage(co):
        d_ = np.array(co[:]) - P; t = d_ @ ax; return np.linalg.norm(d_ - ax * t), t
    sel = set()
    for f in K.faces:
        r_, t_ = lage(f.calc_center_median())
        if r_ < R_DEL and -6 < t_ < T_DEL:
            sel.add(f)
    f0 = min(sel, key=lambda f: (Vector(f.calc_center_median()) - Vector(P + ax * 2)).length)
    comp = {f0}; st = [f0]
    while st:
        f = st.pop()
        for e in f.edges:
            for g in e.link_faces:
                if g in sel and g not in comp:
                    comp.add(g); st.append(g)
    bmesh.ops.delete(K, geom=list(comp), context="FACES")
    bmesh.ops.delete(K, geom=[v for v in K.verts if not v.link_faces], context="VERTS")
    rand = [e for e in K.edges if len(e.link_faces) == 1 and lage(e.verts[0].co)[0] < R_DEL + 3]
    loops = sorted(blib.loops_from_edges(rand), key=lambda l: -len(l))
    print(name, "alte Stelle: Flächen gelöscht", len(comp), "Randschleifen", [len(l) for l in loops[:5]])
    neu_f = []; innen = []
    for lp in loops:
        ctr = sum((v.co for v in lp), Vector()) / len(lp)
        rg = max(2, min(24, len(lp) // 6))
        ringe = [lp] + [[K.verts.new(v.co.lerp(ctr, k / rg)) for v in lp] for k in range(1, rg)]
        mv = K.verts.new(ctr); innen += [v for R_ in ringe[1:] for v in R_] + [mv]
        for k in range(rg - 1):
            A_, B_ = ringe[k], ringe[k + 1]
            for i in range(len(lp)):
                j = (i + 1) % len(lp)
                neu_f.append(K.faces.new((A_[i], A_[j], B_[j]))); neu_f.append(K.faces.new((A_[i], B_[j], B_[i])))
        for i in range(len(lp)):
            neu_f.append(K.faces.new((ringe[-1][i], ringe[-1][(i + 1) % len(lp)], mv)))
    bmesh.ops.recalc_face_normals(K, faces=neu_f)
    innen_s = set(innen); fest = {v for lp in loops for v in lp}
    for _ in range(2):
        fest |= {e.other_vert(v) for v in list(fest) for e in v.link_edges}
    fest -= innen_s
    alle = list(innen) + list(fest); ix = {v: i for i, v in enumerate(alle)}; ni = len(innen)
    rows, cols, vals = [], [], []
    for v in alle:
        i = ix[v]; nbs = [e.other_vert(v) for e in v.link_edges]; rows.append(i); cols.append(i); vals.append(-1.0)
        for u in nbs:
            if u in ix:
                rows.append(i); cols.append(ix[u]); vals.append(1.0 / len(nbs))
    Lm = sparse.csr_matrix((vals, (rows, cols)), shape=(len(alle), len(alle))); L2 = (Lm @ Lm)[:ni]
    X = np.array([v.co[:] for v in alle])
    Xi = np.column_stack([spsolve(L2[:, :ni].tocsc(), -(L2[:, ni:] @ X[ni:, k])) for k in range(3)])
    for v, x in zip(innen, Xi):
        v.co = Vector(x)
    kern = [v for v in innen if v.index < 0 or True][len(innen) // 3:]      # innere zwei Drittel (Ringe zur Mitte)
    for _ in range(15):
        pos = {v: v.co * 0.5 + 0.5 * sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) for v in kern}
        for v, p_ in pos.items():
            v.co = p_
    bmesh.ops.beautify_fill(K, faces=neu_f, edges=list({e for f in neu_f for e in f.edges if all(g in set(neu_f) for g in e.link_faces)}))
    print(name, "geschlossen: neue Flächen", len(neu_f), "Randkanten", sum(1 for e in K.edges if len(e.link_faces) == 1),
          "nm", sum(1 for e in K.edges if not e.is_manifold))
if os.environ.get("DUMP"):
    blib.save_stl(K, os.environ["DUMP"]); sys.exit(0)
bvh = BVHTree.FromBMesh(K)

info = {}
kopf_schnitte = []
rand_t = {}
for s, name in ((1, "auge_links"), (-1, "auge_rechts")):
    P, ax = neu_lage[name]
    if name == "auge_rechts" and os.environ.get("NORMALE"):   # verschobenes Auge: Achse halb zur Flächennormale drehen
        pts = []
        for k_ in range(48):
            ph_ = 2 * math.pi * k_ / 48; e1_, e2_ = rahmen(ax)
            q = P + ax * 30 + e1_ * (AW + 1) * math.cos(ph_) + e2_ * (BW + 1) * math.sin(ph_)
            tt = tiefster_treffer(bvh, q, -ax, None)
            if tt is not None:
                pts.append(q - ax * tt)
        pts = np.array(pts); c0 = pts.mean(0); nrm = np.linalg.svd(pts - c0)[2][2]
        nrm = nrm if nrm @ ax > 0 else -nrm
        ax = ax + nrm; ax /= np.linalg.norm(ax); neu_lage[name] = (P, ax)
        print(name, "Flächennormale", nrm.round(3), "-> Achse", ax.round(3), "Gierwinkel %.1f°" % math.degrees(math.atan2(abs(ax[1]), ax[0])))
    e1, e2 = rahmen(ax)
    # Augenrand: Kopffläche entlang des neuen Umrisses (unteres Drittel, damit das Auge nirgends übersteht)
    ts = []; tu = []
    for k_ in range(96):
        ph_ = 2 * math.pi * k_ / 96; q = P + ax * 30 + e1 * (AW + 0.5) * math.cos(ph_) + e2 * (BW + 0.5) * math.sin(ph_)
        tt = tiefster_treffer(bvh, q, -ax, None)
        if tt is not None:
            ts.append(30 - tt); tu.append(30 - tt if math.sin(ph_) < -0.2 else None)
    rand_t[name] = (P, ax, e1, e2, ts, [x for x in tu if x is not None])
for s, name in ((1, "auge_links"), (-1, "auge_rechts")):
    P, ax, e1, e2, ts, tu = rand_t[name]
    # linkes Auge bleibt exakt wie freigegeben; rechtes nach seiner Fläche
    tE = float(os.environ.get("TE_LINKS", "-0.09")) if name == "auge_links" else float(np.percentile(ts, float(os.environ.get("RAND_PZ_R", "30")))) - float(os.environ.get("TE_R_TIEFER", "1.0"))   # rechts: nach seiner Fläche, 1,0 mm tiefer (Vorgabe)
    tB = tE - GRIP
    nase = -1.0 if s > 0 else 1.0                        # Richtung zur Nase in e1
    pu, pv = nase * P_NASE, -P_AB                        # Pupillenmitte
    gu, gv = pu + G_RECHTS[name], pv + G_AUF             # Glanzpunktmitte
    D = lambda u, v: tE + WOELB * math.sqrt(max(0.0, 1 - (u / AW) ** 2 - (v / BW) ** 2))
    Df = lambda u, v: D(u, v) + LIFT
    tR = tE - REC
    print(name, "Achse", ax.round(3), "Mitte", P.round(2), "Rand t %.2f (Fläche %.2f..%.2f) Rückseite t %.2f" % (tE, min(ts), max(ts), tB),
          "weiß %.1fx%.1f Pupille %.1fx%.1f Glanz %.1fx%.1f" % (2 * AW, 2 * BW, 2 * AP, 2 * BP, 2 * G_A, 2 * G_B))
    # weiß: Wölbung - Pupillenmulde + Glanzzapfen
    wo = obj(oval_feld(P, ax, e1, e2, 0, 0, AW, BW, D, tB), name + "_weiss")
    boolean(wo, obj(oval_feld(P, ax, e1, e2, pu, pv, AP, BP, lambda u, v: tE + WOELB + 3, tR), name + "_mulde"), "DIFFERENCE")
    boolean(wo, obj(oval_feld(P, ax, e1, e2, gu, gv, G_A - PRESS, G_B - PRESS, Df, tR - 0.3), name + "_zapfen"), "UNION")
    # schwarz: Kappe (Presspassung in der Mulde), Loch für den Glanzpunkt
    ko_ = obj(oval_feld(P, ax, e1, e2, pu, pv, AP - PRESS, BP - PRESS, Df, tR), name + "_schwarz")
    boolean(ko_, obj(oval_prisma(P, ax, e1, e2, gu, gv, G_A, G_B, 0.0, tR - 1, tE + WOELB + 3), name + "_loch"), "DIFFERENCE")
    for o_, suf in ((ko_, "schwarz"), (wo, "weiss")):
        b = bmesh.new(); b.from_mesh(o_.data)
        print("  ", suf, "Flächen", len(b.faces), "nicht-mannigfaltig", sum(1 for e in b.edges if not e.is_manifold),
              "Volumen %.1f mm³" % b.calc_volume(signed=True))
        blib.save_stl(b, os.path.join(out_dir, f"{name}_{suf}.stl"))
    t0 = tE - MULDE_EIN; L = float(os.environ.get("MULDE_L", "3.0"))   # kurz: keine Strähne von unten anschneiden
    kprof = [(PRESS, tB - 0.3), (PRESS, t0), (PRESS + MULDE_K * L, t0 + L)]
    if name == "auge_rechts":                            # Einsetzweg frei: Strähne darüber entlang der Achse zurückgenommen
        kprof = [(PRESS, tB - 0.3), (PRESS, t0), (FREI, t0 + (FREI - PRESS) / MULDE_K), (FREI, t0 + 30)]
    kopf_schnitte.append((name, oval_loft(P, ax, e1, e2, kprof), P, ax, e1, e2, t0))
    info[name] = dict(achse=list(ax), mitte=list(P), e1=list(e1), e2=list(e2), weiss=[AW, BW], pupille=[pu, pv, AP, BP],
                      glanz=[gu, gv, G_A, G_B], t_rand=tE, t_rueck=tB, t_mulde=tR, oben_schwarz=list(ax))
json.dump(info, open(os.path.join(out_dir, "augen.json"), "w"), indent=1)

# ---------------------------------------------------------------- Kopf
kopf = obj(K, "kopf")
boolean(kopf, obj(vereint([b for _, b, *_ in kopf_schnitte]), "ks"), "DIFFERENCE")
K = bmesh.new(); K.from_mesh(kopf.data)
for name, b, P, ax, e1, e2, t0 in kopf_schnitte:
    band = []
    for v in K.verts:
        d_ = np.array(v.co[:]) - P; t = d_ @ ax
        frei = name == "auge_rechts"
        if not (t0 + 0.05 < t < t0 + (30 if frei else 10)):
            continue
        u, w = d_ @ e1, d_ @ e2
        if abs(u) > AW + 15 or abs(w) > BW + 15:
            continue
        dd = ell_abstand(u, w, AW, BW)
        if PRESS + 0.05 < dd < (FREI + 1.5 if frei else PRESS + MULDE_K * (t - t0) + RAND_B):
            band.append(v)
    for _ in range(int(os.environ.get("RAND_IT", "6")) + (6 if name == "auge_rechts" else 0)):
        pos = {v: v.co * 0.5 + 0.5 * sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) for v in band}
        for v, p_ in pos.items():
            v.co = p_
    print(name, "Muldenrand geglättet: Punkte", len(band))
# (alt) Glätten der Füllfläche, mit Netz-Füllung nicht mehr nötig
if False:
  pass
# alte Augenstellen: Fächer-/Sternstruktur der Füllfläche glätten (außerhalb der neuen Taschen/Mulden)
for name_alt, (Pa, axa) in (alt.items() if os.environ.get("STERN") else []):
    zone = []
    for v in K.verts:
        d_ = np.array(v.co[:]) - Pa; t = d_ @ axa
        if not (-4 < t < 5) or np.linalg.norm(d_ - axa * t) > RF + 0.8:
            continue
        frei_ = True
        for name, b, P, ax, e1, e2, t0 in kopf_schnitte:
            dn = np.array(v.co[:]) - P; tn = dn @ ax
            if ell_abstand(dn @ e1, dn @ e2, AW, BW) < float(os.environ.get("STERN_ABST", "4.5")) and tn > info[name]["t_rueck"] - 1:
                frei_ = False; break
        if frei_ and not v.is_boundary:
            zone.append(v)
    for _ in range(int(os.environ.get("STERN_IT", "25"))):
        pos = {v: v.co * 0.4 + 0.6 * sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) for v in zone}
        for v, p_ in pos.items():
            v.co = p_
    print(name_alt, "alte Stelle geglättet: Punkte", len(zone))
# Reste der alten Auffüllung im Taschenraum (innere Flächen) entfernen
rest = []
for f in K.faces:
    c = np.array(f.calc_center_median()[:])
    for name, b, P, ax, e1, e2, t0 in kopf_schnitte:
        d_ = c - P; t = d_ @ ax
        if info[name]["t_rueck"] - 0.2 < t < t0 + 2.5:
            u, w = d_ @ e1, d_ @ e2
            if (u / AW) ** 2 + (w / BW) ** 2 < 0.9:
                rest.append(f); break
print("Reste im Taschenraum:", len(rest))
bmesh.ops.delete(K, geom=rest, context="FACES")
bmesh.ops.delete(K, geom=[v for v in K.verts if not v.link_faces], context="VERTS")
# Aufräumen: entartete Splitter (aus Boolean + Glätten) und lose Kleinteile in der Augengegend
nah = lambda co: any((Vector(co) - Vector(P_)).length < 14 for P_, _ in list(alt.values()) + list(neu_lage.values()))
bmesh.ops.triangulate(K, faces=[f for f in K.faces if len(f.verts) > 3])
bmesh.ops.remove_doubles(K, verts=[v for v in K.verts if nah(v.co)], dist=2e-4)
bmesh.ops.dissolve_degenerate(K, dist=1e-4, edges=[e for e in K.edges if nah(e.verts[0].co)])
from collections import defaultdict
gl = defaultdict(list)
for f in K.faces:
    if nah(f.verts[0].co):
        gl[frozenset(v.index for v in f.verts)].append(f)
K.verts.index_update()
gl = defaultdict(list)
for f in K.faces:
    if nah(f.verts[0].co):
        gl[frozenset(v.index for v in f.verts)].append(f)
dop = [f for fs in gl.values() if len(fs) > 1 for f in fs]
bmesh.ops.delete(K, geom=dop, context="FACES")
print("doppelte Flächen entfernt", len(dop))
seen = set(); klein = []
for f0 in K.faces:
    if f0 in seen: continue
    st = [f0]; comp = []; seen.add(f0)
    while st:
        f = st.pop(); comp.append(f)
        for e in f.edges:
            if not e.is_manifold:
                continue
            for g in e.link_faces:
                if g not in seen: seen.add(g); st.append(g)
    if len(comp) < 200 and nah(comp[0].calc_center_median()):
        klein += comp
bmesh.ops.delete(K, geom=klein, context="FACES")
bmesh.ops.delete(K, geom=[v for v in K.verts if not v.link_faces], context="VERTS")
print("aufgeräumt: Flächen entfernt", len(klein))
bvh2 = BVHTree.FromBMesh(K)
for name, b, P, ax, e1, e2, t0 in kopf_schnitte:
    zu = 0
    for k_ in range(72):
        for sc in (0.3, 0.7, 1.0):
            ph_ = 2 * math.pi * k_ / 72
            q = P + ax * (t0 + 0.2) + e1 * (AW * sc) * math.cos(ph_) + e2 * (BW * sc) * math.sin(ph_)
            if bvh2.ray_cast(Vector(q), Vector(ax), 60)[0] is not None:
                zu += 1
    print(name, "Einsetzweg: blockierte Strahlen", zu, "von 216")
print("Kopf: Volumen -%.2f cm³" % ((v0 - K.calc_volume(signed=True)) / 1000), "Randkanten", sum(1 for e in K.edges if len(e.link_faces) == 1),
      "nicht-mannigfaltig", sum(1 for e in K.edges if not e.is_manifold))
blib.save_stl(K, a[3])
