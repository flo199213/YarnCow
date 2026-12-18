"""Kontrollbilder eines Horns in Druckausrichtung (Blender, Workbench): Seite, Gegenseite, Blick auf die
Trennfläche/Zapfen (gegen die Zapfenachse), von unten.
Aufruf: blender -b -P horn_ansicht.py -- <horn_prefix> <zapfen.json> <ausgabe_prefix>"""
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib
a = sys.argv[sys.argv.index("--") + 1:]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)                           # Standardszene (Würfel, Kamera, Licht) weg
bm = blib.load_bin(a[0]); z = json.load(open(a[1])); out = a[2]
n, u, w = Vector(z["n"]), Vector(z["u"]), Vector(z["w"])
print("nicht mannigfaltig", sum(1 for e in bm.edges if not e.is_manifold), "Rand", sum(1 for e in bm.edges if e.is_boundary))
R = Matrix((u, n, w))                                     # Druckrahmen: x=u, y=Achse, z=oben
for v in bm.verts:
    v.co = R @ v.co
zmin = min(v.co.z for v in bm.verts)
lo = Vector([min(v.co[i] for v in bm.verts) for i in range(3)]); hi = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
c = (lo + hi) / 2
for v in bm.verts:
    v.co -= Vector((c.x, c.y, zmin))
me = bpy.data.meshes.new("h"); bm.to_mesh(me)
for p in me.polygons:
    p.use_smooth = False
ob = bpy.data.objects.new("h", me); sc = bpy.context.scene; sc.collection.objects.link(ob)
sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "SINGLE"
sc.display.shading.single_color = (0.85, 0.78, 0.62); sc.display.shading.show_cavity = True
sc.render.resolution_x = sc.render.resolution_y = 600; sc.render.film_transparent = False
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 90
tgt = Vector((0, 0, (hi.z - lo.z) / 2))
for name, d in [("seite", (1, 0, 0)), ("gegenseite", (-1, 0, 0)), ("trennflaeche", (0, 1, 0.0)), ("unten", (0.15, 0.1, -1))]:
    d = Vector(d).normalized(); cam.location = tgt + d * 200
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{out}_{name}.png"; bpy.ops.render.render(write_still=True)
