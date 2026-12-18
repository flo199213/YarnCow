"""Schritt 1: Horn unten minimal eben anschneiden (Druckfläche).

Die Ebene enthält die Achse des späteren Zapfens (Normale n der inneren Trennfläche), damit der Zapfen
unten bündig mit ihr sein kann. Ohne Winkelangabe wird unter allen solchen Ebenen (Drehung um n) die mit der größten Standfläche
gewählt; die Liste der Flächen wird immer ausgegeben.
Aufruf: blender -b -P horn_anschnitt.py -- <ein> <aus> <nx,ny,nz> <Tiefe mm> [Winkel°]
Mit Winkel wird die Ebene fest gewählt (0° = Druckfläche senkrecht nach unten wie im montierten Kopf).
Mit "ebene=<json>" wird eine fertige Ebene (g, off) verwendet (Tiefe wird dann ignoriert).
Mit "wurzel=x,y,z" (Punkt der Trennfläche) wird die 0°-Richtung um die Querachse gekippt, bis die Ebene
zugleich die Unterkante der Trennfläche und den tiefsten Punkt der Hornmitte berührt.
"""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib

a = sys.argv[sys.argv.index("--") + 1:]
src, dst = a[0], a[1]
n = Vector(tuple(map(float, a[2].split(",")))).normalized()
depth = float(a[3])
bm = blib.load_bin(src)
down = Vector((0, 0, -1))
g0 = (down - n * down.dot(n)).normalized()


def section_area(g, off):
    b2 = bm.copy()
    r = bmesh.ops.bisect_plane(b2, geom=b2.verts[:] + b2.edges[:] + b2.faces[:], plane_co=g * off, plane_no=g)
    cut = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    u = n.cross(g).normalized(); w = g.cross(u)
    A = sum(blib.poly_area([((v.co).dot(u), (v.co).dot(w)) for v in L]) for L in blib.loops_from_edges(cut) if len(L) > 2)
    b2.free()
    return A


best = None
for ang in (range(-60, 61, 5) if len(a) < 5 else []):
    g = (Matrix.Rotation(math.radians(ang), 3, n) @ g0).normalized()
    h = max(v.co.dot(g) for v in bm.verts)
    A = section_area(g, h - depth)
    print(f"Winkel {ang:4d}°  Standfläche {A:6.1f} mm²")
    if best is None or A > best[0]:
        best = (A, ang, g, h)
if len(a) > 4 and a[4].startswith("wurzel="):
    spec = a[4][7:].split(";"); base = Vector(tuple(map(float, spec[0].split(","))))
    extra = float(spec[1]) if len(spec) > 1 else 0.0        # zusätzliche Kippung (°), Drehpunkt Wurzelunterkante
    capv = [v.co for v in bm.verts if abs((v.co - base).dot(n)) < 0.05]
    uq = n.cross(g0).normalized()
    gb = lambda b: (Matrix.Rotation(math.radians(b), 3, uq) @ g0).normalized()
    gap = lambda b: max(v.co.dot(gb(b)) for v in bm.verts) - max(c.dot(gb(b)) for c in capv)
    lo, hi = -40.0, 0.0                                  # kleinste Kippung, bei der die Wurzelkante aufliegt
    for _ in range(30):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if gap(m) < 1e-3 else (lo, m)
    g = gb(lo + extra); ang = round(lo + extra, 2)
    # Ebene liegt 'depth' über dem tiefsten Wurzelpunkt (bei extra=0 identisch mit dem tiefsten Punkt überhaupt)
    h = max(c.dot(g) for c in capv); best = (section_area(g, h - depth), ang, g, h)
    print("Anschnitttiefe max", round(max(v.co.dot(g) for v in bm.verts) - h + depth, 2), "mm")
elif len(a) > 4 and a[4].startswith("ebene="):              # fertige Ebene (z. B. aus horn_ebene_aus_bild.py)
    e0 = json.load(open(a[4][6:])); g = Vector(e0["g"]).normalized(); ang = "Vorgabe"
    h = e0["off"] + depth; best = (section_area(g, e0["off"]), ang, g, h)
elif len(a) > 4:
    ang = int(a[4]); g = (Matrix.Rotation(math.radians(ang), 3, n) @ g0).normalized()
    h = max(v.co.dot(g) for v in bm.verts); best = (section_area(g, h - depth), ang, g, h)
A, ang, g, h = best
off = h - depth
print("gewählt", ang, "°  g", tuple(round(x, 4) for x in g), "Fläche", round(A, 1))
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=g * off, plane_no=g, clear_outer=True)
bnd = [e for e in bm.edges if e.is_boundary]
bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=bnd, normal=g)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
print("Rand nach Füllung", sum(1 for e in bm.edges if e.is_boundary), "Volumen", round(bm.calc_volume(), 1))
blib.save_bin(bm, dst)
json.dump(dict(g=list(g), off=off, n=list(n), winkel=ang, flaeche=A, tiefe=depth), open(dst + "_ebene.json", "w"))
