"""Horn rechts: Keil oben hinten an der Wurzel (glatte Hornfläche zwischen Zackennaht, Fellwulst-Unterkante und Falte)
zum Horn nehmen; innere Trennfläche (Kappe) samt Wänden parallel um <Versatz> mm nach innen (entlang n) verschieben.

Aufruf: blender -b -P horn_keil.py -- <horn_ein> <horn_aus> <keil.json> <Versatz mm>
keil.json: n (Wandrichtung, unverändert), Wachstum (Knickwinkel°, Mitte, Radius, Startbedingung x<, z>),
           Linie A–C mit Normale nc (Falte, aus der Skizze des Auftraggebers), B = Punkt im Keil an der Naht.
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
# 1. Keil: von der Naht aus über Kanten bis <Knickwinkel>° wachsen (begrenzt), an der Faltenlinie A–C abschneiden
c0, rad, thr = Vector(k["mitte"]), k["radius"], math.radians(k["knick"])
seeds = {g.index for i in inH for e in R.faces[i].edges for g in e.link_faces
         if g.index not in inH and g.calc_center_median().z > k["z_min"] and g.calc_center_median().x < k["x_max"]}
reg = set(seeds); st = list(seeds)
while st:
    f = R.faces[st.pop()]
    for e in f.edges:
        if len(e.link_faces) != 2 or e.calc_face_angle(0.0) > thr:
            continue
        for g in e.link_faces:
            if g.index in inH or g.index in reg or (g.calc_center_median() - c0).length > rad:
                continue
            reg.add(g.index); st.append(g.index)
A, B, nc = Vector(k["A"]), Vector(k["B"]), Vector(k["nc"])
ok = {i for i in reg if (R.faces[i].calc_center_median() - A).dot(nc) > 0}
s0 = min(ok, key=lambda i: (R.faces[i].calc_center_median() - B).length); keil = {s0}; st = [s0]
while st:
    f = R.faces[st.pop()]
    for e in f.edges:
        for g in e.link_faces:
            if g.index in ok and g.index not in keil:
                keil.add(g.index); st.append(g.index)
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
