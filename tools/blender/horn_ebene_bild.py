"""Prüfbild für eine Anschnittebene (Blender): Seitenansicht (Wurzel links) und Blick auf die Trennfläche,
Ebenenspur als grüne Linie (in der Seitenansicht: Schnitt mit der Mittelebene; auf der Trennfläche: Schnittgerade).
Aufruf: blender -b -P horn_ebene_bild.py -- <horn_prefix> <ebene.json> <kappe x,y,z> <ausgabe_prefix>"""
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib
a = sys.argv[sys.argv.index("--") + 1:]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
bm = blib.load_bin(a[0]); e = json.load(open(a[1])); base = Vector(tuple(map(float, a[2].split(","))))
g = Vector(e["g"]); off = e["off"]; n = Vector(e["n"]).normalized()
g0 = (Vector((0, 0, -1)) - n * (-n.z)).normalized(); q = n.cross(g0).normalized(); side = e.get("seite", 1)
V = [v.co for v in bm.verts]; hc = sum(V, Vector()) / len(V)


def add(b, name, col):
    me = bpy.data.meshes.new(name); b.to_mesh(me); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    m = bpy.data.materials.new(name); m.diffuse_color = (*col, 1); me.materials.append(m)


add(bm, "horn", (0.85, 0.75, 0.58))


def bar(p0, p1, r=0.25):
    b = bmesh.new(); d = p1 - p0
    bmesh.ops.create_cone(b, cap_ends=True, segments=8, radius1=r, radius2=r, depth=d.length)
    rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    for v in b.verts:
        v.co = rot @ v.co + (p0 + p1) / 2
    return b


def plane_line(pn, pp):
    """Schnittgerade der Anschnittebene (g·x = off) mit Ebene (pn·x = pn·pp)."""
    d = g.cross(pn).normalized()
    A = [[g.x, g.y, g.z], [pn.x, pn.y, pn.z], [d.x, d.y, d.z]]
    from mathutils import Matrix
    x = Matrix(A).inverted() @ Vector((off, pn.dot(pp), d.dot(hc)))
    return x - d * 60, x + d * 60


p0, p1 = plane_line(q, hc); add(bar(p0, p1), "spur_seite", (0.1, 0.7, 0.1))
p0, p1 = plane_line(n, base + n * 0.3); add(bar(p0, p1), "spur_kappe", (0.1, 0.7, 0.1))
sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "MATERIAL"
sc.render.resolution_x = sc.render.resolution_y = 700
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"
up = -g0
for name, d, objs in (("seite", -q * side, ["spur_kappe"]), ("kappe", n, ["spur_seite"])):
    for o in sc.objects:
        o.hide_render = o.name in objs
    d = d.normalized(); cam.location = hc + d * 300; cam.data.ortho_scale = 75; cam.data.clip_end = 1000
    z = -d; x = z.cross(up).normalized(); y = x.cross(z)
    from mathutils import Matrix
    cam.matrix_world = Matrix(((x.x, y.x, -z.x, cam.location.x), (x.y, y.y, -z.y, cam.location.y), (x.z, y.z, -z.z, cam.location.z), (0, 0, 0, 1)))
    sc.render.filepath = f"{a[3]}_{name}.png"; bpy.ops.render.render(write_still=True)
