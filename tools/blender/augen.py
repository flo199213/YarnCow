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


def boolean(o, cutter, op):
    m = o.modifiers.new("b", "BOOLEAN"); m.operation = op; m.object = cutter; m.solver = "EXACT"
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
G_RECHTS = {"auge_rechts": 0.076 * 2 * AP, "auge_links": 0.23 * 2 * AP}   # im Bild nach rechts
WOELB = float(os.environ.get("WOELB", "1.6"))            # Wölbung weiß (Rand -> Mitte)
LIFT, REC = 0.5, 0.7                                     # Pupille steht vor / Mulde unter Augenrand
NB = 40


def ring_pts(cu, cv, A, B, seg=SEG):
    return [(cu + A * math.cos(2 * math.pi * k / seg), cv + B * math.sin(2 * math.pi * k / seg)) for k in range(seg)]


def oval_feld(P, ax, e1, e2, cu, cv, A, B, front, t_back, seg=SEG):
    """geschlossener Körper: ovaler Umriss, vorn Höhenfeld front(u, v), hinten Ebene t_back."""
    b = bmesh.new(); V_ = lambda u, v, t: b.verts.new(Vector(P + ax * t + e1 * u + e2 * v))
    top = V_(cu, cv, front(cu, cv)); ringe = []
    for i in range(1, NB + 1):
        s = math.sin(0.5 * math.pi * i / NB)
        ringe.append([V_(u, v, front(u, v)) for u, v in ring_pts(cu, cv, A * s, B * s, seg)])
    unten = [V_(u, v, t_back) for u, v in ring_pts(cu, cv, A, B, seg)]
    mitte = V_(cu, cv, t_back)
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


info = {}
kopf_schnitte = []
for s, name in ((1, "auge_links"), (-1, "auge_rechts")):
    m = (col == C_EYE) & (np.sign(ct[:, 1]) == s)
    ax = cr[m].sum(0); ax /= np.linalg.norm(ax)
    P = (ct[m] * ar[m, None]).sum(0) / ar[m].sum()
    rel = ct[m] - P; t = rel @ ax; P = P + ((rel - np.outer(t, ax)) * ar[m, None]).sum(0) / ar[m].sum()
    rel = ct[m] - P; t = rel @ ax; r = np.linalg.norm(rel - np.outer(t, ax), axis=1)
    kr = (r > R_UMRISS - 0.5) & (r < R_UMRISS + 0.1)
    tE = float(np.median(t[kr]))                         # Augenrand: Höhe der Vorlage am alten Umriss
    tB = tE - GRIP
    e2 = np.array([0, 0, 1.0]); e2 = e2 - ax * (e2 @ ax); e2 /= np.linalg.norm(e2); e1 = np.cross(e2, ax)
    if e1[1] < 0:
        e1 = -e1                                         # e1 = im Bild rechts (+y), e2 = oben
    nase = -1.0 if s > 0 else 1.0                        # Richtung zur Nase in e1
    pu, pv = nase * P_NASE, -P_AB                        # Pupillenmitte
    gu, gv = pu + G_RECHTS[name], pv + G_AUF             # Glanzpunktmitte
    D = lambda u, v: tE + WOELB * math.sqrt(max(0.0, 1 - (u / AW) ** 2 - (v / BW) ** 2))
    Df = lambda u, v: D(u, v) + LIFT
    tR = tE - REC
    print(name, "Achse", ax.round(3), "Mitte", P.round(2), "Rand t %.2f Rückseite t %.2f" % (tE, tB),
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
    t0 = tE - MULDE_EIN; L = 10.0
    kprof = [(PRESS, tB - 0.3), (PRESS, t0), (PRESS + MULDE_K * L, t0 + L)]
    kopf_schnitte.append((name, oval_loft(P, ax, e1, e2, kprof), P, ax, e1, e2, t0))
    info[name] = dict(achse=list(ax), mitte=list(P), e1=list(e1), e2=list(e2), weiss=[AW, BW], pupille=[pu, pv, AP, BP],
                      glanz=[gu, gv, G_A, G_B], t_rand=tE, t_rueck=tB, t_mulde=tR, oben_schwarz=list(ax))
json.dump(info, open(os.path.join(out_dir, "augen.json"), "w"), indent=1)
if os.environ.get("NUR_TEILE"):
    for name, b, *_ in kopf_schnitte:
        blib.save_stl(b, os.path.join(out_dir, f"{name}_kopfschnitt.stl"))
    sys.exit(0)

# ---------------------------------------------------------------- Kopf
bpy.ops.wm.stl_import(filepath=a[2]); ko = bpy.context.selected_objects[0]
K = bmesh.new(); K.from_mesh(ko.data); K.transform(ko.matrix_world); v0 = K.calc_volume(signed=True)
kopf = obj(K, "kopf")
for name, b, *_ in kopf_schnitte:
    boolean(kopf, obj(b, name + "_ks"), "DIFFERENCE")
K = bmesh.new(); K.from_mesh(kopf.data)
for name, b, P, ax, e1, e2, t0 in kopf_schnitte:
    band = []
    for v in K.verts:
        d_ = np.array(v.co[:]) - P; t = d_ @ ax
        if not (t0 + 0.05 < t < t0 + 10):
            continue
        u, w = d_ @ e1, d_ @ e2
        if abs(u) > AW + 15 or abs(w) > BW + 15:
            continue
        dd = ell_abstand(u, w, AW, BW)
        if PRESS + 0.05 < dd < PRESS + MULDE_K * (t - t0) + RAND_B:
            band.append(v)
    for _ in range(int(os.environ.get("RAND_IT", "6"))):
        pos = {v: v.co * 0.5 + 0.5 * sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) for v in band}
        for v, p_ in pos.items():
            v.co = p_
    print(name, "Muldenrand geglättet: Punkte", len(band))
print("Kopf: Volumen -%.2f cm³" % ((v0 - K.calc_volume(signed=True)) / 1000), "Randkanten", sum(1 for e in K.edges if len(e.link_faces) == 1),
      "nicht-mannigfaltig", sum(1 for e in K.edges if not e.is_manifold))
blib.save_stl(K, a[3])
