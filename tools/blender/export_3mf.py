"""Teil als 3MF in Druckausrichtung schreiben (Blender): Richtung <up> zeigt nach +z, tiefster Punkt auf z = 0,
Grundfläche mittig.
Aufruf: blender -b -P export_3mf.py -- <ein.stl|bin-Präfix> <aus.3mf> <Name> <Farbe #RRGGBB> <ux,uy,uz> [...]
(mehrere Teile als Fünfergruppen hintereinander)"""
import os as _os, time as _time
_os.environ["TZ"] = "Europe/Berlin"; _time.tzset()   # Zeitstempel in deutscher Ortszeit (Container läuft auf UTC)
import bpy, bmesh, sys, os, zipfile
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib

CT = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
      '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n</Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>')

a = sys.argv[sys.argv.index("--") + 1:]
for k in range(0, len(a), 5):
    src, dst, name, col, up = a[k:k + 5]
    if src.endswith(".stl"):
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        bpy.ops.wm.stl_import(filepath=src); o = bpy.context.selected_objects[0]
        B = bmesh.new(); B.from_mesh(o.data); B.transform(o.matrix_world)
        bmesh.ops.remove_doubles(B, verts=B.verts, dist=1e-6)
    else:
        B = blib.load_bin(src)
    u = Vector(tuple(map(float, up.split(",")))).normalized()
    B.transform(u.rotation_difference(Vector((0, 0, 1))).to_matrix().to_4x4())
    xs = [v.co.x for v in B.verts]; ys = [v.co.y for v in B.verts]; zs = [v.co.z for v in B.verts]
    sh = Vector((-(min(xs) + max(xs)) / 2, -(min(ys) + max(ys)) / 2, -min(zs)))
    B.verts.index_update()
    out = ['<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="de-DE" '
           'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
           f'<metadata name="Title">{name}</metadata>\n<metadata name="Application">YarnCow Blender</metadata>\n<resources>\n'
           f'<basematerials id="1"><base name="{name}" displaycolor="{col}FF"/></basematerials>\n'
           f'<object id="2" name="{name}" type="model" pid="1" pindex="0">\n<mesh><vertices>\n']
    out += [f'<vertex x="{v.co.x + sh.x:.4f}" y="{v.co.y + sh.y:.4f}" z="{v.co.z + sh.z:.4f}"/>\n' for v in B.verts]
    out.append('</vertices><triangles>\n')
    bmesh.ops.triangulate(B, faces=[f for f in B.faces if len(f.verts) > 3])
    out += ['<triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(v.index for v in f.verts) for f in B.faces]
    out.append('</triangles></mesh></object>\n</resources>\n<build><item objectid="2"/></build>\n</model>\n')
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT); z.writestr("_rels/.rels", RELS); z.writestr("3D/3dmodel.model", "".join(out))
    print(dst, len(B.faces), "Dreiecke, Größe %.1f x %.1f x %.1f mm" % (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)))
