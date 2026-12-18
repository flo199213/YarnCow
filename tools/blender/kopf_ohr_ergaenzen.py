"""Ohr unter der Hornwurzel in Originalform wiederherstellen (Blender, reine Netzchirurgie, kein Boolean).
1. R = Vorlage h0, darin je Horn: Hornflächen (Vorlage) an der Ebene 'Druckfläche + tol' geteilt; der Teil auf der
   Hornseite entfällt und wird durch die Abschlussfläche des getrennten Horns (umgedreht, nur Hornseite) und die
   ebene Schnittfläche ersetzt. Unter dem Horn bleibt so das Vorlagenmaterial mit Originaloberfläche stehen und endet
   eben, 'tol' unter der Druckfläche des Horns.
2. Im Kopf werden in einer Kugel um die Hornwurzel alle Flächen, die R nicht hat, durch die Flächen von R ersetzt
   (außerhalb der Änderung identische Punkte -> geschlossene Naht).
Aufruf: blender -b -P kopf_ohr_ergaenzen.py -- <kopf.stl> <aus.stl> <tol> <vorlage_prefix> <horn_getrennt> <ebene.json> [...]
Verwendet: ... -- kopfL.stl kopfO.stl 0.16 h0 hornLT hornLA_ebene.json hornT hornA_ebene.json, danach kopf_taschen.py (0.15, 0.5).
0.16 statt 0.15: Oberseite nicht deckungsgleich mit der Taschenunterseite (0.15)."""
import bpy, bmesh, sys, os, json
from mathutils import Vector, kdtree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib
a = sys.argv[sys.argv.index("--") + 1:]
out, tol = a[1], float(a[2])
EPS = 1e-4
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


def kd_of(verts):
    t = kdtree.KDTree(len(verts))
    for i, v in enumerate(verts):
        t.insert(v.co, i)
    t.balance(); return t


R = blib.load_bin(a[3]); R.verts.ensure_lookup_table(); R.verts.index_update()
V0 = [v.co.copy() for v in R.verts]; kv = kd_of(R.verts)
Vkeys = {tuple(sorted(v.index for v in f.verts)): f for f in R.faces}
vol0 = R.calc_volume(); kugeln = []; alle_add = []; alle_del = []; neu_je_horn = []
for i in range(4, len(a), 2):
    H = blib.load_bin(a[i]); e = json.load(open(a[i + 1])); g = Vector(e["g"]).normalized(); lvl = e["off"] + tol
    bmesh.ops.remove_doubles(H, verts=H.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(H, faces=H.faces[:])
    rf = []; HL = H.faces.layers.int.new("vorlage")
    for f in H.faces:                                  # Hornflächen der Vorlage vs. Abschlussfläche
        ids = []
        for v in f.verts:
            co, j, d = kv.find(v.co)
            if d > EPS:
                break
            ids.append(j)
        k = tuple(sorted(ids))
        f[HL] = int(len(ids) == len(f.verts) and k in Vkeys)
        if f[HL]:
            rf.append(Vkeys[k])
    absch = [v.co.copy() for f in H.faces if not f[HL] for v in f.verts]
    mz = sum(absch, Vector()) / len(absch)
    kugeln.append((mz, max((c - mz).length for c in absch) + 0))
    # Horn an der Ebene teilen (Teilungspunkte auf gemeinsamen Kanten sind für Horn- und Abschlussfläche identisch)
    bmesh.ops.bisect_plane(H, geom=H.verts[:] + H.edges[:] + H.faces[:], plane_co=g * lvl, plane_no=g)
    oben = lambda f: f.calc_center_median().dot(g) < lvl   # Hornseite
    # Schnittfläche: Rand der unteren Hälfte schließen
    U = H.copy(); UL = U.faces.layers.int["vorlage"]
    bmesh.ops.delete(U, geom=[f for f in U.faces if oben(f)], context="FACES")
    fill = [f for f in bmesh.ops.triangle_fill(U, use_beauty=True, use_dissolve=False,
                                               edges=[x for x in U.edges if x.is_boundary], normal=-g)["geom"]
            if isinstance(f, bmesh.types.BMFace)]
    for f in fill:                                     # Normale aus dem Kopf heraus = Richtung Horn (-g)
        if f.normal.dot(g) > 0:
            f.normal_flip()
    add = [[v.co.copy() for v in f.verts] for f in U.faces if f[UL]]                      # Hornfläche unterhalb
    add += [[v.co.copy() for v in f.verts] for f in fill]                                 # ebene Oberseite
    add += [[v.co.copy() for v in reversed(f.verts)] for f in H.faces if not f[HL] and oben(f)]  # Abschluss oberhalb
    rad = max((c - mz).length for poly in add for c in poly) + float(os.environ.get("KUGELRAND", "1"))
    kugeln[-1] = (mz, rad)                             # Kugel umfasst alle neuen Flächen
    print(os.path.basename(a[i]), "Hornflächen", len(rf), "-> neu", len(add), "(Oberseite", len(fill), ")",
          "Kugel", tuple(round(c, 1) for c in mz), round(kugeln[-1][1], 1))
    alle_del += rf; alle_add += add; neu_je_horn.append(add)
bmesh.ops.delete(R, geom=list(set(alle_del)), context="FACES")
Rv = [v for v in R.verts if v.link_faces]; rk = kd_of(Rv); neu = []
def rvert(co):
    c, j, d = rk.find(co)
    if d < EPS:
        return Rv[j]
    for w in neu:
        if (w.co - co).length < 1e-6:
            return w
    w = R.verts.new(co); neu.append(w); return w
fehl = 0
for poly in alle_add:
    try:
        R.faces.new([rvert(c) for c in poly])
    except ValueError:
        fehl += 1
bmesh.ops.delete(R, geom=[v for v in R.verts if not v.link_faces], context="VERTS")
bmesh.ops.remove_doubles(R, verts=R.verts[:], dist=1e-5)
lo = bmesh.ops.holes_fill(R, edges=[x for x in R.edges if x.is_boundary], sides=12)["faces"]   # winzige Restlöcher an Ebene/Wurzelrand
bmesh.ops.triangulate(R, faces=R.faces[:]); bmesh.ops.recalc_face_normals(R, faces=R.faces[:])
print("Restlöcher geschlossen", len(lo))
print("Vorlage ohne Hörner: Volumen", round(vol0, 1), "->", round(R.calc_volume(), 1), "Rand", sum(x.is_boundary for x in R.edges),
      "nicht mannigfaltig", sum(not x.is_manifold for x in R.edges), "Fehler", fehl)
if os.environ.get("NUR_R"):
    blib.save_stl(R, out); sys.exit(0)


def drin(co):
    for (mz, r), bk in zip(kugeln, band_kd):
        if (co - mz).length < r and (bk is None or bk.find(co)[2] < BAND):
            return True
    return False


# Zone je Horn: ganze Kugel, oder (ZONE_BAND_FUER=<Horndateien>) nur ein Band um die neuen Flächen,
# damit die Kugel keine fremden, früheren Kopfänderungen erfasst
BAND = float(os.environ.get("ZONE_BAND", "3"))
band_fuer = [x for x in os.environ.get("ZONE_BAND_FUER", "").split(",") if x]
band_kd = [kd_of([type("P", (), {"co": c})() for poly in neu_je_horn[k] for c in poly])
           if os.path.basename(a[4 + 2 * k]) in band_fuer else None for k in range(len(kugeln))]


bpy.ops.wm.stl_import(filepath=a[0]); ko = bpy.context.selected_objects[0]
K = bmesh.new(); K.from_mesh(ko.data); bmesh.ops.remove_doubles(K, verts=K.verts[:], dist=1e-5); v0 = K.calc_volume()
Rz = [v for v in R.verts if drin(v.co)]; rk = kd_of(Rz); rid = {v: n for n, v in enumerate(Rz)}
kmap = {}
for v in K.verts:
    if drin(v.co):
        c, j, d = rk.find(v.co)
        if d < EPS:
            kmap[v] = j
key = lambda ids: tuple(sorted(ids))
Kf = [f for f in K.faces if all(drin(v.co) for v in f.verts)]
Rf = [f for f in R.faces if all(drin(v.co) for v in f.verts)]
Rkeys = {key(rid[v] for v in f.verts) for f in Rf}
Kkeys = {key(kmap[v] for v in f.verts) for f in Kf if all(v in kmap for v in f.verts)}
dele = [f for f in Kf if not all(v in kmap for v in f.verts) or key(kmap[v] for v in f.verts) not in Rkeys]
add = [f for f in Rf if key(rid[v] for v in f.verts) not in Kkeys]
print("Zone: Kopf", len(Kf), "Flächen, R", len(Rf), "-> ersetzt", len(dele), "durch", len(add))
inv = {j: v for v, j in kmap.items()}
bmesh.ops.delete(K, geom=dele, context="FACES")
nv = {}
def kv_for(rv):
    j = rid[rv]
    if j in inv and inv[j].is_valid:
        return inv[j]
    if j not in nv:
        nv[j] = K.verts.new(rv.co)
    return nv[j]
fehl = 0
for f in add:
    try:
        K.faces.new([kv_for(v) for v in f.verts])
    except ValueError:
        fehl += 1
bmesh.ops.delete(K, geom=[x for x in K.verts if not x.link_faces], context="VERTS")
bmesh.ops.triangulate(K, faces=K.faces[:]); bmesh.ops.recalc_face_normals(K, faces=K.faces[:])
print("Kopf", round(v0, 1), "->", round(K.calc_volume(), 1), "Rand", sum(x.is_boundary for x in K.edges),
      "nicht mannigfaltig", sum(not x.is_manifold for x in K.edges), "Flächen", len(K.faces), "Fehler beim Einsetzen", fehl)
blib.save_stl(K, out)
