"""Hilfsfunktionen für die Blender-Skripte (ohne numpy): Netz laden/speichern als bin bzw. STL."""
import bmesh, array, struct
from mathutils import Vector


def load_bin(prefix):
    va = array.array("d"); va.frombytes(open(prefix + "_v.bin", "rb").read())
    fa = array.array("i"); fa.frombytes(open(prefix + "_f.bin", "rb").read())
    bm = bmesh.new()
    vs = [bm.verts.new((va[i], va[i + 1], va[i + 2])) for i in range(0, len(va), 3)]
    for i in range(0, len(fa), 3):
        bm.faces.new((vs[fa[i]], vs[fa[i + 1]], vs[fa[i + 2]]))
    bm.normal_update()
    return bm


def save_bin(bm, prefix):
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.verts.index_update()
    open(prefix + "_v.bin", "wb").write(array.array("d", [x for v in bm.verts for x in v.co]).tobytes())
    open(prefix + "_f.bin", "wb").write(array.array("i", [v.index for f in bm.faces for v in f.verts]).tobytes())


def save_stl(bm, path):
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    with open(path, "wb") as fh:
        fh.write(b"\0" * 80 + struct.pack("<I", len(bm.faces)))
        for f in bm.faces:
            fh.write(struct.pack("<3f", *f.normal))
            for v in f.verts:
                fh.write(struct.pack("<3f", *v.co))
            fh.write(b"\0\0")


def loops_from_edges(edges):
    """Kanten (Liste) -> geordnete Schleifen aus Knoten."""
    adj = {}
    for e in edges:
        a, b = e.verts
        adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    seen, loops = set(), []
    for s in adj:
        if s in seen:
            continue
        loop = [s]; seen.add(s); prev, cur = None, s
        while True:
            nx = [w for w in adj[cur] if w is not prev and w not in seen]
            if not nx:
                break
            prev, cur = cur, nx[0]; loop.append(cur); seen.add(cur)
        loops.append(loop)
    return loops


def poly_area(pts2):
    a = 0.0
    for i in range(len(pts2)):
        x1, y1 = pts2[i]; x2, y2 = pts2[(i + 1) % len(pts2)]
        a += x1 * y2 - x2 * y1
    return abs(a) / 2
