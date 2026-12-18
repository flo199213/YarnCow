"""Schritt 2: Sechskantzapfen an die innere Trennfläche des Horns.

Achse = Normale n der Trennfläche (in den Kopf), in die Druckebene projiziert; eine Sechskantseite liegt unten bündig in der
Anschnittebene (Druckfläche), oben eine waagrechte Sechskantseite (kurze Brücke), Flanken 60°.
Schlüsselweite fest (Vorgabe Auftraggeber), seitlich mittig auf der Trennfläche (Mitte der Breite auf halber Zapfenhöhe).
Länge = Überstand an der Oberkante des Zapfens über die Trennfläche; Stirnfläche senkrecht zur Achse.
Aufruf: blender -b -P horn_zapfen.py -- <ein> <aus> <Ebene.json> <Kappenpunkt x,y,z> <Länge mm> <Schlüsselweite mm>
"""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib

ZAPFEN_RAND = 1.6
a = sys.argv[sys.argv.index("--") + 1:]
src, dst, ebene = a[0], a[1], json.load(open(a[2]))
base = Vector(tuple(map(float, a[3].split(",")))); L = float(a[4]); SW = float(a[5])
n = Vector(ebene["n"]).normalized(); g = Vector(ebene["g"]).normalized(); off = ebene["off"]
nc = n                                                  # Normale der Trennfläche
n = (n - g * n.dot(g)).normalized()                     # Zapfenachse in der Druckebene
u = n.cross(g).normalized(); w = -g                      # w zeigt nach oben (weg von der Druckfläche)
bm = blib.load_bin(src)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)   # deckungsgleiche Punkte stören den exakten Boolean
bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:]); bmesh.ops.triangulate(bm, faces=bm.faces[:])   # entartete Dreiecke ebenso
# Trennfläche (Kappe): Dreiecke in der Ebene durch base mit Normale n
cap = [f for f in bm.faces if abs((f.calc_center_median() - base).dot(nc)) < 0.05 and f.normal.dot(nc) > 0.99]
edges = [e for f in cap for e in f.edges if sum(1 for ff in e.link_faces if ff in cap) == 1]
loop = max(blib.loops_from_edges(edges), key=len)
P = [((v.co - base).dot(u), (v.co).dot(w)) for v in loop]
wb = -off                                                # Höhe der Druckebene in w
print("Trennfläche", len(cap), "Dreiecke, Fläche", round(sum(f.calc_area() for f in cap), 1),
      "u", round(min(p[0] for p in P), 1), round(max(p[0] for p in P), 1),
      "w über Druckebene", round(min(p[1] for p in P) - wb, 2), round(max(p[1] for p in P) - wb, 2))


def inside(q):
    c = False
    for i in range(len(P)):
        (x1, y1), (x2, y2) = P[i], P[(i + 1) % len(P)]
        if (y1 > q[1]) != (y2 > q[1]) and q[0] < x1 + (q[1] - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def dist(q):
    best = 1e9
    for i in range(len(P)):
        (x1, y1), (x2, y2) = P[i], P[(i + 1) % len(P)]
        if y1 - wb < 0.1 and y2 - wb < 0.1:            # Kante in der Druckfläche ist kein Rand für den Zapfen
            continue
        dx, dy = x2 - x1, y2 - y1; l2 = dx * dx + dy * dy or 1e-12
        t = max(0, min(1, ((q[0] - x1) * dx + (q[1] - y1) * dy) / l2))
        best = min(best, math.hypot(q[0] - x1 - t * dx, q[1] - y1 - t * dy))
    return best


def hexagon(uc, sw):
    R = sw / math.sqrt(3)
    return [(uc - R / 2, wb), (uc + R / 2, wb), (uc + R, wb + sw / 2), (uc + R / 2, wb + sw),
            (uc - R / 2, wb + sw), (uc - R, wb + sw / 2)]


def ok(uc, sw):
    H = hexagon(uc, sw)
    for k in range(11):                                  # untere Seite: in der Druckfläche, innerhalb der Kante
        q = (H[0][0] + (H[1][0] - H[0][0]) * k / 10, wb + 0.05)
        if not inside(q):
            return False
    for i in range(1, 6):                                # übrige Seiten mit Randabstand
        p1, p2 = H[i], H[(i + 1) % 6]
        for k in range(11):
            q = (p1[0] + (p2[0] - p1[0]) * k / 10, p1[1] + (p2[1] - p1[1]) * k / 10)
            if q[1] - wb < 0.3:
                if not inside((q[0], wb + 0.05)):
                    return False
                continue
            if not inside(q) or dist(q) < ZAPFEN_RAND:
                return False
    return True


sw = SW
hm = wb + sw / 2
ss = []
for i in range(len(P)):                                   # Schnitt des Umrisses auf halber Zapfenhöhe
    (x1, y1), (x2, y2) = P[i], P[(i + 1) % len(P)]
    if (y1 - hm) * (y2 - hm) < 0:
        ss.append(x1 + (hm - y1) * (x2 - x1) / (y2 - y1))
uc = (min(ss) + max(ss)) / 2
if os.environ.get("ZAPFEN_UC"):                          # feste Seitenlage (z. B. Trennfläche nur verschoben)
    uc = float(os.environ["ZAPFEN_UC"])
print("Zapfen passt mit Randabstand", ZAPFEN_RAND, ":", ok(uc, sw))
print("Zapfen: Schlüsselweite", sw, "mm, Mitte u", round(uc, 2), "Länge", L)
# Prisma von der Trennfläche bis L in den Kopf
htop = wb + sw - base.dot(w)                             # Oberkante relativ zum Kappenpunkt
t_top = -w.dot(nc) * htop / n.dot(nc)                    # Achsabstand der Trennfläche an der Oberkante
L = t_top + L
H = hexagon(uc, sw)
pz = bmesh.new()
ring = lambda t: [pz.verts.new(base + u * p[0] + w * (p[1] - base.dot(w)) + n * t) for p in H]
r1 = ring(L)
r0 = []                                                  # Rückseite parallel zur Trennfläche, 0,3 mm im Horn
for p in H:
    q = base + u * p[0] + w * (p[1] - base.dot(w))
    r0.append(pz.verts.new(q + n * ((-(q - base).dot(nc) - 0.3) / n.dot(nc))))
pz.faces.new(r0[::-1]); pz.faces.new(r1)
for i in range(6):
    pz.faces.new([r0[i], r0[(i + 1) % 6], r1[(i + 1) % 6], r1[i]])
bmesh.ops.recalc_face_normals(pz, faces=pz.faces[:])
# Vereinigen mit dem Boolean-Modifier (exakt)
def obj(b, name):
    me = bpy.data.meshes.new(name); b.to_mesh(me); o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o); return o
oh, op = obj(bm, "horn"), obj(pz, "zapfen")
mod = oh.modifiers.new("vereinen", "BOOLEAN"); mod.operation = "UNION"; mod.object = op; mod.solver = "EXACT"; mod.use_self = os.environ.get("ZAPFEN_SELF") == "1"
bpy.context.view_layer.objects.active = oh
bpy.ops.object.modifier_apply(modifier=mod.name)
out = bmesh.new(); out.from_mesh(oh.data)
bmesh.ops.remove_doubles(out, verts=out.verts[:], dist=1e-5)       # Nullkanten aus dem Boolean entfernen
bmesh.ops.dissolve_degenerate(out, dist=1e-5, edges=out.edges[:]); bmesh.ops.triangulate(out, faces=out.faces[:])
print("nicht mannigfaltig", sum(1 for e in out.edges if not e.is_manifold))
print("Rand", sum(1 for e in out.edges if e.is_boundary), "Volumen", round(out.calc_volume(), 1))
blib.save_bin(out, dst)
json.dump(dict(sw=sw, uc=uc, L=L, n=list(n), nc=list(nc), u=list(u), w=list(w), wb=wb, base=list(base)), open(dst + "_zapfen.json", "w"))
