"""Vorschau: Kopf (Vorlage h0) mit dem per Knickkante gefundenen Hornbereich eingefärbt (Blender, Workbench).
Aufruf: blender -b -P horn_bereich_ansicht.py -- <h0_prefix> <Winkel°> <Start x,y,z> <ausgabe_prefix> <Ansichten json>
Ansichten: [[name, [dx,dy,dz], [zx,zy,zz], ortho_mm], ...] (Blickrichtung zur Kamera hin, Ziel, Bildbreite)."""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib
a = sys.argv[sys.argv.index("--") + 1:]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bm = blib.load_bin(a[0]); thr = math.radians(float(a[1])); seed = Vector(tuple(map(float, a[2].split(","))))
sg = 1 if seed.y > 0 else -1
box = lambda c: c.x < 50 and sg * c.y > 28 and c.z > 125
bm.faces.ensure_lookup_table()
start = min((f for f in bm.faces if (f.calc_center_median() - seed).length < 3), key=lambda f: (f.calc_center_median() - seed).length)
reg = {start}; st = [start]
while st:
    f = st.pop()
    for e in f.edges:
        if len(e.link_faces) != 2 or e.calc_face_angle(0.0) > thr:
            continue
        for g in e.link_faces:
            if g not in reg and box(g.calc_center_median()):
                reg.add(g); st.append(g)
for f in bm.faces:
    f.material_index = 1 if f in reg else 0
me = bpy.data.meshes.new("k"); bm.to_mesh(me)
for i, col in enumerate([(0.80, 0.50, 0.20, 1), (0.92, 0.86, 0.72, 1)]):
    m = bpy.data.materials.new(f"m{i}"); m.diffuse_color = col; me.materials.append(m)
ob = bpy.data.objects.new("k", me); sc = bpy.context.scene; sc.collection.objects.link(ob)
sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "MATERIAL"
sc.display.shading.show_cavity = True; sc.render.resolution_x = sc.render.resolution_y = 700
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"
for name, d, t, w in json.loads(a[4]):
    d = Vector(d).normalized(); t = Vector(t); cam.location = t + d * 400; cam.data.ortho_scale = w
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); cam.data.clip_end = 2000
    sc.render.filepath = f"{a[3]}_{name}.png"; bpy.ops.render.render(write_still=True)
print("Bereich", len(reg))
