"""Zapfentaschen im Kopf (Blender, exakter Boolean).
Je Horn: Sechskantprisma wie der Zapfen (gleiche Achse, Lage aus <horn>_zapfen.json), Schlüsselweite + 2·Toleranz,
Rückseite parallel zur Trennfläche 1 mm vor dem Kopf, Tiefe = Zapfenlänge + Zusatztiefe.
Prüft außerdem die Restwandstärke zwischen Tasche und Außenhaut des Kopfes.
Aufruf: blender -b -P kopf_taschen.py -- <kopf.stl> <aus.stl> <Toleranz mm> <Zusatztiefe mm> <zapfen1.json> [<zapfen2.json> ...]"""
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib
a = sys.argv[sys.argv.index("--") + 1:]
tol, extra = float(a[2]), float(a[3])
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
bpy.ops.wm.stl_import(filepath=a[0]); kopf = bpy.context.selected_objects[0]; kopf.data = kopf.data.copy()
bk = bmesh.new(); bk.from_mesh(kopf.data); bmesh.ops.remove_doubles(bk, verts=bk.verts[:], dist=1e-5); bk.to_mesh(kopf.data)
v0 = bk.calc_volume()
# Außenhaut ohne die ebenen Trennflächen der Hörner (dort öffnet sich die Tasche gewollt)
caps = []
for p_ in a[4:]:
    z_ = json.load(open(p_)); caps.append((Vector(z_["base"]), Vector(z_["nc"])))
skin = [f for f in bk.faces if not any(abs((f.calc_center_median() - c).dot(nn)) < 0.05 and abs(f.normal.dot(nn)) > 0.99 for c, nn in caps)]
tree = BVHTree.FromPolygons([v.co.copy() for v in bk.verts], [[v.index for v in f.verts] for f in skin])
print("Kopf vorher Volumen", round(v0, 1))


def pocket(z):
    n, u, w = Vector(z["n"]), Vector(z["u"]), Vector(z["w"]); base = Vector(z["base"])
    nc = Vector(z.get("nc", z["n"]))
    sw = z["sw"] + 2 * tol; R = sw / math.sqrt(3); wb = z["wb"] - tol; uc = z["uc"]
    H = [(uc - R / 2, wb), (uc + R / 2, wb), (uc + R, wb + sw / 2), (uc + R / 2, wb + sw), (uc - R / 2, wb + sw), (uc - R, wb + sw / 2)]
    pts = [base + u * x + w * (y - base.dot(w)) for x, y in H]
    b = bmesh.new()
    r0 = [b.verts.new(q + n * ((-(q - base).dot(nc) - 1.0) / n.dot(nc))) for q in pts]   # 1 mm vor der Trennfläche
    r1 = [b.verts.new(q + n * (z["L"] + extra)) for q in pts]
    b.faces.new(r0[::-1]); b.faces.new(r1)
    for i in range(6):
        b.faces.new([r0[i], r0[(i + 1) % 6], r1[(i + 1) % 6], r1[i]])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    # Restwand: Abstand der Taschenoberfläche (innerhalb des Kopfes) zur Kopfoberfläche
    dmin = 1e9; where = None
    for f in b.faces:
        f.normal_update()
    for k in range(6):
        for s in range(21):
            for t in range(41):
                p = (pts[k] * (1 - s / 20) + pts[(k + 1) % 6] * (s / 20)) + n * (z["L"] + extra) * t / 40
                if (p - base).dot(nc) < 0.0:                 # vor der Trennfläche (im Horn)
                    continue
                loc, nor, idx, d = tree.find_nearest(p)
                if d < dmin:
                    dmin, where = d, p
    for s in range(11):
        for t in range(11):                              # Taschenboden
            p = base + n * (z["L"] + extra) + u * (uc - R + 2 * R * s / 10) + w * (wb + sw * t / 10 - base.dot(w))
            loc, nor, idx, d = tree.find_nearest(p)
            dmin = min(dmin, d)
    print("Tasche", z.get("name", "?"), "SW", round(sw, 2), "Tiefe", round(z["L"] + extra, 2), "mm, kleinste Restwand", round(dmin, 2), "mm bei", tuple(round(c, 1) for c in where))
    return b


for p in a[4:]:
    z = json.load(open(p)); z["name"] = os.path.basename(p)
    me = bpy.data.meshes.new("t"); pocket(z).to_mesh(me); o = bpy.data.objects.new("t", me); sc.collection.objects.link(o)
    m = kopf.modifiers.new("b", "BOOLEAN"); m.operation = "DIFFERENCE"; m.object = o; m.solver = "EXACT"
    bpy.context.view_layer.objects.active = kopf; bpy.ops.object.modifier_apply(modifier=m.name)
out = bmesh.new(); out.from_mesh(kopf.data)
print("Kopf nachher Volumen", round(out.calc_volume(), 1), "Differenz", round(v0 - out.calc_volume(), 1), "Rand", sum(e.is_boundary for e in out.edges), "nicht mannigfaltig", sum(not e.is_manifold for e in out.edges))
blib.save_stl(out, a[1])
