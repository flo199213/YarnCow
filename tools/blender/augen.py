"""Zweiteilige Augen (Blender, bmesh + exakte Booleans).

Je Auge: weißes Auge (Scheibe in der Kopftasche, Presspassung) mit ovalem Zapfen oben rechts in Blickrichtung,
darauf gepresst die schwarze Kappe (Wölbung nach der Vorlage, runder Umriss, flache Rückseite) mit ovalem Loch,
durch das der weiße Zapfen bündig als Glanzpunkt nach vorn kommt. Beide Teile liegen flach (Rückseite aufs Bett).
Kopf: alte Knopfbohrung und Augenfläche komplett weg: Tasche (Presspassung) + Lidmulde als Kegel um den
Augenrand, Rand der Mulde weich geglättet.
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


info = {}
kopf_schnitte = []
for s, name in ((1, "auge_links"), (-1, "auge_rechts")):
    m = (col == C_EYE) & (np.sign(ct[:, 1]) == s)
    ax = cr[m].sum(0); ax /= np.linalg.norm(ax)
    P = (ct[m] * ar[m, None]).sum(0) / ar[m].sum()
    rel = ct[m] - P; t = rel @ ax; P = P + ((rel - np.outer(t, ax)) * ar[m, None]).sum(0) / ar[m].sum()
    rel = ct[m] - P; t = rel @ ax; r = np.linalg.norm(rel - np.outer(t, ax), axis=1)
    k = r < 4.5                                         # Kugel mit Mitte auf der Achse: r² + t² = 2 t tc + (R² - tc²)
    Am = np.c_[2 * t[k], np.ones(k.sum())]; sol = np.linalg.lstsq(Am, r[k] ** 2 + t[k] ** 2, rcond=None)[0]
    tc = sol[0]; R = math.sqrt(sol[1] + tc * tc)
    rE = R_UMRISS
    kr = (r > rE - 0.5) & (r < rE + 0.1)
    tE = float(np.median(t[kr])) if kr.sum() > 5 else tc   # Rand: Höhe der Vorlage am Umriss
    tT = tc + R                                         # Kuppe aus der Kugel
    CH = tT - tE                                        # Halbkugel-artig: Ellipse r²/rE² + (t-tE)²/CH² = 1
    tB = tE - GRIP                                      # flache Rückseite
    # Rahmen: e1 = in Blickrichtung rechts (Bild rechts = +y), e2 = oben
    e2 = np.array([0, 0, 1.0]); e2 = e2 - ax * (e2 @ ax); e2 /= np.linalg.norm(e2); e1 = np.cross(e2, ax)
    if e1[1] < 0:
        e1 = -e1
    print(name, "Achse", ax.round(3), "Mitte", P.round(2), "Kugel R %.2f (Mitte t %.2f)" % (R, tc), "Umriss r %.2f" % rE,
          "Kuppe t %.2f Rand t %.2f Rückseite t %.2f" % (tT, tE, tB))
    # Profil der Augenwölbung (Ellipse vom Rand tE bis zur Kuppe tT)
    nb = 48
    kuppe = [(0.0, tT)] + [(rE * math.sin((math.pi / 2) * i / nb), tE + CH * math.cos((math.pi / 2) * i / nb)) for i in range(1, nb + 1)]
    tS = tE - TEIL_TIEF                                 # Trennebene weiß/schwarz (in der Kopftasche verdeckt)
    cu, cv = GLANZ_AB * rE, GLANZ_AUF * rE
    # schwarze Kappe: Wölbung bis zur Trennebene, flache Rückseite, ovales Loch für den Glanzpunkt
    ko_ = obj(drehkoerper(kuppe + [(rE, tS), (0.0, tS)], P, ax, e1, e2), name + "_schwarz")
    boolean(ko_, obj(oval_prisma(P, ax, e1, e2, cu, cv, GLANZ_A, GLANZ_B, GLANZ_DREH, tS - 1, tT + 2), name + "_loch"), "DIFFERENCE")
    # weißes Auge: Scheibe (Trennebene bis Rückseite) + ovaler Zapfen bis in die Wölbung (= Glanzpunkt), PRESS kleiner
    wo = obj(drehkoerper(kuppe + [(rE, tB), (0.0, tB)], P, ax, e1, e2), name + "_weiss")
    boolean(wo, obj(oval_prisma(P, ax, e1, e2, cu, cv, GLANZ_A - PRESS, GLANZ_B - PRESS, GLANZ_DREH, tB - 1, tT + 2), name + "_zapfen"), "INTERSECT")
    boolean(wo, obj(drehkoerper([(0.0, tS), (rE, tS), (rE, tB), (0.0, tB)], P, ax, e1, e2), name + "_scheibe"), "UNION")
    for o_, suf in ((ko_, "schwarz"), (wo, "weiss")):
        b = bmesh.new(); b.from_mesh(o_.data)
        print("  ", suf, "Flächen", len(b.faces), "nicht-mannigfaltig", sum(1 for e in b.edges if not e.is_manifold),
              "Volumen %.1f mm³" % b.calc_volume(signed=True))
        blib.save_stl(b, os.path.join(out_dir, f"{name}_{suf}.stl"))
    # Kopf-Schnitt: Tasche (Presspassung) + Lidmulde (Kegel nach vorn)
    rp = rE + PRESS; t0 = tE - MULDE_EIN; L = 10.0
    kprof = [(0.0, tB - 0.3), (rp, tB - 0.3), (rp, t0), (rp + MULDE_K * L, t0 + L), (0.0, t0 + L)]
    kopf_schnitte.append((name, drehkoerper(kprof, P, ax, e1, e2), P, ax, rp, t0))
    info[name] = dict(achse=list(ax), mitte=list(P), R=R, tc=tc, r_umriss=rE, t_rand=tE, t_rueck=tB,
                      oben_schwarz=list(ax), glanz=[cu, cv, GLANZ_A, GLANZ_B, GLANZ_DREH])
json.dump(info, open(os.path.join(out_dir, "augen.json"), "w"), indent=1)
if os.environ.get("NUR_TEILE"):
    for name, b, *_ in kopf_schnitte:
        blib.save_stl(b, os.path.join(out_dir, f"{name}_kopfschnitt.stl"))
    sys.exit(0)

# ---------------------------------------------------------------- Kopf
bpy.ops.wm.stl_import(filepath=a[2]); ko = bpy.context.selected_objects[0]
K = bmesh.new(); K.from_mesh(ko.data); K.transform(ko.matrix_world); v0 = K.calc_volume(signed=True)
kopf = obj(K, "kopf")
for name, b, P, ax, rp, t0 in kopf_schnitte:
    boolean(kopf, obj(b, name + "_ks"), "DIFFERENCE")
K = bmesh.new(); K.from_mesh(kopf.data)
# Muldenrand weich: Punkte an der Schnittkante Kegel/Fell (außerhalb der Tasche) leicht glätten
for name, b, P, ax, rp, t0 in kopf_schnitte:
    def lage(v):
        d = np.array(v.co[:]) - P; t = d @ ax; r = np.linalg.norm(d - ax * t); return r, t
    band = []
    for v in K.verts:
        r, t = lage(v)
        if t > t0 + 0.05 and rp + 0.05 < r < rp + MULDE_K * (t - t0) + RAND_B and t < t0 + 10:
            band.append(v)
    for _ in range(int(os.environ.get("RAND_IT", "6"))):
        pos = {v: v.co * 0.5 + 0.5 * sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) for v in band}
        for v, p_ in pos.items():
            v.co = p_
    print(name, "Muldenrand geglättet: Punkte", len(band))
print("Kopf: Volumen -%.2f cm³" % ((v0 - K.calc_volume(signed=True)) / 1000), "Randkanten", sum(1 for e in K.edges if len(e.link_faces) == 1),
      "nicht-mannigfaltig", sum(1 for e in K.edges if not e.is_manifold))
blib.save_stl(K, a[3])
