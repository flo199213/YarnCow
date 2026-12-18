"""Kopf ohne Horn (Blender, exakter Boolean):  Kopf_neu = (Kopf ∪ (Vorlage ∩ Zone)) − Horn.
Die Zone stellt dort die Vorlagenform wieder her (alte Tasche/Stummel weg), dann wird das neue Horn
(Hornfläche + ebene Kappe) abgezogen.
Aufruf: blender -b -P kopf_horn_abziehen.py -- <kopf.stl> <vorlage_prefix> <horn_prefix> <zone x0,y0,z0,x1,y1,z1> <aus.stl>"""
import bpy, bmesh, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib
a = sys.argv[sys.argv.index("--") + 1:]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene


def obj(bm, name):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o


def boolean(target, other, op):
    m = target.modifiers.new("b", "BOOLEAN"); m.operation = op; m.object = other; m.solver = "EXACT"
    bpy.context.view_layer.objects.active = target; bpy.ops.object.modifier_apply(modifier=m.name)


def stats(o, t):
    b = bmesh.new(); b.from_mesh(o.data)
    print(t, "Flächen", len(b.faces), "Rand", sum(e.is_boundary for e in b.edges), "nicht mannigfaltig", sum(not e.is_manifold for e in b.edges), "Volumen", round(b.calc_volume(), 1))
    return b


bpy.ops.wm.stl_import(filepath=a[0]); kopf = bpy.context.selected_objects[0]; kopf.data = kopf.data.copy()
bk = bmesh.new(); bk.from_mesh(kopf.data); bmesh.ops.remove_doubles(bk, verts=bk.verts[:], dist=1e-5); bk.to_mesh(kopf.data)
stats(kopf, "Kopf alt")
z = list(map(float, a[3].split(",")))
zb = bmesh.new(); bmesh.ops.create_cube(zb, size=1)
for v in zb.verts:
    v.co = Vector([(z[i] + z[i + 3]) / 2 + v.co[i] * (z[i + 3] - z[i]) for i in range(3)])
zone = obj(zb, "zone")
vb = blib.load_bin(a[1]); bmesh.ops.remove_doubles(vb, verts=vb.verts[:], dist=1e-5); vor = obj(vb, "vorlage")
boolean(vor, zone, "INTERSECT"); stats(vor, "Vorlage∩Zone")
boolean(kopf, vor, "UNION"); stats(kopf, "Kopf∪")
hb = blib.load_bin(a[2]); bmesh.ops.remove_doubles(hb, verts=hb.verts[:], dist=1e-5); horn = obj(hb, "horn")
boolean(kopf, horn, "DIFFERENCE"); b = stats(kopf, "Kopf neu")
blib.save_stl(b, a[4])
