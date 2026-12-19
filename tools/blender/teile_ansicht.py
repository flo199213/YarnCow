"""Mehrere Teile gemeinsam rendern (Blender, Workbench, orthografisch).
Aufruf: blender -b -P teile_ansicht.py -- <ausgabe_prefix> <json>
json: {"teile": [[pfad (.stl oder bin-Präfix), [r,g,b]], ...], "ansichten": [[name, [dx,dy,dz], [zx,zy,zz], breite_mm], ...]}"""
import bpy, bmesh, sys, os, json
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib
a = sys.argv[sys.argv.index("--") + 1:]; cfg = json.loads(a[1])
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
for i, (p, col) in enumerate(cfg["teile"]):
    if p.endswith(".stl"):
        bpy.ops.wm.stl_import(filepath=p); o = bpy.context.selected_objects[0]
    else:
        b = blib.load_bin(p); me = bpy.data.meshes.new(f"t{i}"); b.to_mesh(me); o = bpy.data.objects.new(f"t{i}", me); sc.collection.objects.link(o)
    m = bpy.data.materials.new(f"m{i}"); m.diffuse_color = (*col, 1); o.data.materials.clear(); o.data.materials.append(m)
sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "MATERIAL"
sc.display.shading.show_cavity = True; sc.render.resolution_x = sc.render.resolution_y = int(os.environ.get("RES", "700"))
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"
for name, d, t, w in cfg["ansichten"]:
    d = Vector(d).normalized(); cam.location = Vector(t) + d * 400; cam.data.ortho_scale = w; cam.data.clip_end = 2000
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{a[0]}_{name}.png"; bpy.ops.render.render(write_still=True)
