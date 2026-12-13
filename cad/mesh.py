"""Mesh-Hilfen: CadQuery -> manifold3d, Booleans, 3MF-Export, facettierter STEP-Körper."""
import math
import zipfile
import numpy as np
import manifold3d as mf
import trimesh
import cadquery as cq


def _mk(v, f):
    m = mf.Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32))
    m.merge()
    try:
        man = mf.Manifold(m)
    except Exception:
        return None
    if man.status() != mf.Error.NoError:
        return None
    return man


def to_manifold(shape, tol=0.06, ang=0.25):
    err = None
    for k in (1.0, 0.6, 1.7, 0.35, 2.5):
        try:
            return _to_manifold(shape, tol * k, ang)
        except RuntimeError as e:
            err = e
    raise err


def _to_manifold(shape, tol, ang):
    vs, tris = shape.tessellate(tol, ang)
    v = np.array([(p.x, p.y, p.z) for p in vs], dtype=np.float64)
    f = np.array(tris, dtype=np.int64)
    tm = trimesh.Trimesh(v, f, process=True)
    if tm.is_watertight and tm.volume < 0:
        tm.invert()
    man = _mk(tm.vertices, tm.faces) if tm.is_watertight else None
    if man is None:
        tm.merge_vertices(digits_vertex=4)
        tm.update_faces(tm.nondegenerate_faces())
        tm.update_faces(tm.unique_faces())
        tm.remove_unreferenced_vertices()
        trimesh.repair.fill_holes(tm)
        trimesh.repair.fix_normals(tm)
        if tm.volume < 0:
            tm.invert()
        man = _mk(tm.vertices, tm.faces)
        if man is None:
            raise RuntimeError("Kein Manifold nach Reparatur (wasserdicht=%s)" % tm.is_watertight)
    if man.volume() < 0:
        raise RuntimeError("negatives Volumen")
    return man


def union(mans):
    mans = [m for m in mans if m is not None and not m.is_empty()]
    if not mans:
        return mf.Manifold()
    return mf.Manifold.batch_boolean(mans, mf.OpType.Add)


def subtract(a, tools):
    tools = [t for t in tools if t is not None and not t.is_empty()]
    if not tools:
        return a
    return a - union(tools)


def to_trimesh(man):
    m = man.to_mesh()
    return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=False)


def transform(man, R=None, t=None):
    M = np.eye(4)
    if R is not None:
        M[:3, :3] = R
    if t is not None:
        M[:3, 3] = t
    return man.transform(M[:3, :])


def rot_to_z(up):
    up = np.asarray(up, float)
    up = up / np.linalg.norm(up)
    z = np.array([0, 0, 1.0])
    ax = np.cross(up, z)
    s = np.linalg.norm(ax)
    c = np.dot(up, z)
    if s < 1e-9:
        return np.eye(3) if c > 0 else np.diag([1, -1, -1])
    ax /= s
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    ang = math.atan2(s, c)
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


def write_3mf(tm, path, name, color_hex):
    """Einfacher 3MF-Writer (Einheit mm) mit Objektname und Farbe."""
    v = np.asarray(tm.vertices)
    f = np.asarray(tm.faces)
    vx = "\n".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in v)
    tx = "\n".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in f)
    model = f'''<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="de-DE" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
<metadata name="Title">{name}</metadata>
<metadata name="Application">YarnCow build.py (CadQuery)</metadata>
<resources>
<basematerials id="1"><base name="{name}" displaycolor="{color_hex}FF"/></basematerials>
<object id="2" name="{name}" type="model" pid="1" pindex="0">
<mesh><vertices>
{vx}
</vertices><triangles>
{tx}
</triangles></mesh></object>
</resources>
<build><item objectid="2"/></build>
</model>'''
    ct = '''<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
</Types>'''
    rels = '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>'''
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)


def mesh_to_tess_solid(tm):
    """Körper aus einem Dreiecksnetz als reine Triangulierung (STEP AP242 'tessellated'),
    kompakt (~80 B/Dreieck) und in voller Auflösung. Erfordert enable_step_tessellation()."""
    from OCP.Poly import Poly_Triangulation, Poly_Triangle
    from OCP.gp import gp_Pnt
    from OCP.TopoDS import TopoDS_Face, TopoDS_Shell, TopoDS_Solid
    from OCP.BRep import BRep_Builder
    v = np.asarray(tm.vertices)
    f = np.asarray(tm.faces)
    tri = Poly_Triangulation(len(v), len(f), False)
    for i, p in enumerate(v):
        tri.SetNode(i + 1, gp_Pnt(*map(float, p)))
    for i, (a, b, c) in enumerate(f):
        tri.SetTriangle(i + 1, Poly_Triangle(int(a) + 1, int(b) + 1, int(c) + 1))
    B = BRep_Builder()
    face = TopoDS_Face(); B.MakeFace(face, tri)
    sh = TopoDS_Shell(); B.MakeShell(sh); B.Add(sh, face)
    so = TopoDS_Solid(); B.MakeSolid(so); B.Add(so, sh)
    return cq.Shape.cast(so)


def enable_step_tessellation():
    from OCP.STEPControl import STEPControl_Controller
    from OCP.Interface import Interface_Static
    STEPControl_Controller.Init_s()
    Interface_Static.SetCVal_s("write.step.schema", "AP242DIS")
    Interface_Static.SetIVal_s("write.step.tessellated", 1)


def mesh_to_solid(tm):
    """Facettierter, genähter BREP-Körper aus einem Dreiecksnetz (für STEP)."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing, \
        BRepBuilderAPI_MakeSolid
    from OCP.gp import gp_Pnt
    from OCP.TopoDS import TopoDS
    tm = tm.copy()
    tm.update_faces(tm.nondegenerate_faces(height=1e-5))
    tm.remove_unreferenced_vertices()
    sew = BRepBuilderAPI_Sewing(1e-4)
    v = np.asarray(tm.vertices)
    pts = [gp_Pnt(*map(float, p)) for p in v]
    for a, b, c in np.asarray(tm.faces):
        poly = BRepBuilderAPI_MakePolygon(pts[a], pts[b], pts[c], True)
        face = BRepBuilderAPI_MakeFace(poly.Wire(), True)
        if face.IsDone():
            sew.Add(face.Face())
    sew.Perform()
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_SHELL
    ex = TopExp_Explorer(sew.SewedShape(), TopAbs_SHELL)
    solids = []
    while ex.More():
        ms = BRepBuilderAPI_MakeSolid(TopoDS.Shell_s(ex.Current()))
        solids.append(cq.Solid(ms.Solid()))
        ex.Next()
    if len(solids) == 1:
        return solids[0]
    print(f"   Hinweis: {len(solids)} Schalen beim Nähen")
    return cq.Compound.makeCompound(solids)
