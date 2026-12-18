"""Horn rechts: Keil oben hinten an der Wurzel (glatte Hornfläche zwischen Zackennaht, Fellwulst-Unterkante und Falte)
zum Horn nehmen; innere Trennfläche (Kappe) samt Wänden parallel um <Versatz> mm nach innen (entlang n) verschieben.

Aufruf: blender -b -P horn_keil.py -- <horn_ein> <horn_aus> <keil.json> <Versatz mm>
keil.json: n (Wandrichtung, unverändert), Wachstum (Knickwinkel°, Mitte, Radius),
           Faltenlinie A–C als Ebene durch A mit Normale nc (aus der Skizze des Auftraggebers).
<horn_ein> ist das Horn aus horn_trennen.py (ohne Keil).
Eingabe Vorlage: <Arbeitsordner>/h0_v.bin, h0_f.bin.
"""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector, kdtree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib

D = os.environ.get("YARNCOW_BLENDER_DIR", "/tmp/yarncow_build/blender/")
a = sys.argv[sys.argv.index("--") + 1:]
H = blib.load_bin(a[0]); k = json.load(open(a[2])); shift = float(a[3])
R = blib.load_bin(D + "h0"); R.faces.ensure_lookup_table(); R.verts.ensure_lookup_table()
n = Vector(k["n"]).normalized()


def kd_of(vs):
    t = kdtree.KDTree(len(vs))
    for i, v in enumerate(vs):
        t.insert(v.co, i)
    t.balance(); return t


tH, tR = kd_of(H.verts), kd_of(R.verts)
inH = {f.index for f in R.faces if all(tH.find(v.co)[2] < 1e-5 for v in f.verts)}
# 1. Keil: von der Hornfläche aus über alle Kanten bis <Knickwinkel>° wachsen (über die Zacken der alten Naht hinweg),
#    begrenzt durch die klaren Kanten: Unterkante des Fellwulstes (stärkerer Knick) und Faltenlinie A–C (Ebene mit Normale nc)
c0, rad, thr = Vector(k["mitte"]), k["radius"], math.radians(k["knick"])
A, nc = Vector(k["A"]), Vector(k["nc"])
st = [i for i in inH if (R.faces[i].calc_center_median() - c0).length < rad]; vis = set(st); keil = set()
while st:
    f = R.faces[st.pop()]
    for e in f.edges:
        if len(e.link_faces) != 2 or e.calc_face_angle(0.0) > thr:
            continue
        for g in e.link_faces:
            if g.index in vis:
                continue
            c = g.calc_center_median()
            if (c - c0).length > rad or (c - A).dot(nc) < 0:
                continue
            vis.add(g.index); st.append(g.index)
            if g.index not in inH:
                keil.add(g.index)
# Zacken an der Falte: im Streifen bis <falte_band> mm vor der Faltenebene (unterhalb <falte_z_max>) ohne Knickgrenze
band, zmax = k.get("falte_band", 0.0), k.get("falte_z_max", 1e9)
ueber, thr2 = k.get("falte_ueber", 0.0), math.radians(k.get("falte_knick", 180.0))
st = list(keil | {i for i in inH if (R.faces[i].calc_center_median() - c0).length < rad}); vis2 = set(st)
while st and band > 0:
    f = R.faces[st.pop()]
    for e in f.edges:
        if len(e.link_faces) != 2 or e.calc_face_angle(0.0) > thr2:
            continue
        for g in e.link_faces:
            if g.index in vis2:
                continue
            c = g.calc_center_median(); dpl = (c - A).dot(nc)
            if (c - c0).length > rad or dpl < -ueber or c.z > zmax:
                continue
            vis2.add(g.index)
            if dpl < band or g.index in keil:
                st.append(g.index)
                if g.index not in inH:
                    keil.add(g.index)
# eingeschlossene Kopfinseln (rundum Horn) gehören zum Horn
horn = inH | keil; frei = set()
for i in list(keil):
    for e in R.faces[i].edges:
        for g in e.link_faces:
            if g.index in horn or g.index in frei:
                continue
            comp = {g.index}; st = [g.index]; offen = False
            while st and not offen:
                h = R.faces[st.pop()]
                for e2 in h.edges:
                    for g2 in e2.link_faces:
                        if g2.index in horn or g2.index in comp:
                            continue
                        comp.add(g2.index); st.append(g2.index)
                        if len(comp) > 200:
                            offen = True
            if offen:
                frei |= comp
            else:
                keil |= comp; horn |= comp
print("Keil", len(keil), "Flächen,", round(sum(R.faces[i].calc_area() for i in keil), 1), "mm²")
# 2. Horn: Wände und Kappe (Flächen mit Punkten außerhalb der Vorlage) entfernen, Keil dazu
alt_kappe = max(v.co.dot(n) for v in H.verts)
bmesh.ops.delete(H, geom=[f for f in H.faces if any(tR.find(v.co)[2] > 1e-5 for v in f.verts)], context="FACES")
for i in keil:
    H.faces.new([H.verts.new(v.co) for v in R.faces[i].verts])
bmesh.ops.remove_doubles(H, verts=H.verts[:], dist=1e-5)
bmesh.ops.delete(H, geom=[v for v in H.verts if not v.link_faces], context="VERTS")
loops = blib.loops_from_edges([e for e in H.edges if e.is_boundary])
print("Randschleifen", [len(L) for L in loops])
# Restlöcher an Nahtpunkten zwischen Keil und Horn (ohne Vorlagendreieck dort): winzige Füllflächen
klein_e = {e for L_ in loops if len(L_) <= 12 for v in L_ for e in v.link_edges if e.is_boundary}
fl = bmesh.ops.holes_fill(H, edges=list(klein_e), sides=12)["faces"]
print("Restlöcher gefüllt", len(fl), "Fläche", round(sum(f.calc_area() for f in fl), 4), "mm²")
loops = blib.loops_from_edges([e for e in H.edges if e.is_boundary])
print("Randschleifen", [len(L_) for L_ in loops])
root = max(loops, key=len)
# 3. Wände entlang n bis zur verschobenen Kappenebene, ebene Kappe
lvl = alt_kappe + shift
dev = max(v.co.dot(n) for v in root)
print("alte Kappe", round(alt_kappe, 4), "neue Kappe", round(lvl, 4), "Wurzel max", round(dev, 4))
if os.environ.get("DIAG"):
    for v in sorted(root, key=lambda v: -v.co.dot(n))[:12]:
        print("  tief", round(v.co.dot(n) - alt_kappe, 2), tuple(round(c, 2) for c in v.co))
assert dev < lvl, "Keil reicht über die neue Kappe"
new = [H.verts.new(v.co + n * (lvl - v.co.dot(n))) for v in root]
m = len(root)
for i in range(m):
    H.faces.new([root[i], root[(i + 1) % m], new[(i + 1) % m], new[i]])
H.faces.new(new)
bmesh.ops.triangulate(H, faces=H.faces[:])
bmesh.ops.recalc_face_normals(H, faces=H.faces[:])
if H.calc_volume(signed=True) < 0:
    bmesh.ops.reverse_faces(H, faces=H.faces[:])
print("Volumen", round(H.calc_volume(), 1), "Rand", sum(e.is_boundary for e in H.edges),
      "nicht mannigfaltig", sum(not e.is_manifold for e in H.edges))
blib.save_bin(H, a[1])
