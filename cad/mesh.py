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


def slide_envelope(mans, z0, z1, tol=0.25, dz=0.5, roof=True):
    """Bereich, den ein Teil, das senkrecht von oben aufgeschoben wird, in Endlage nicht belegen darf:
    jeder Körperquerschnitt in Höhe z sperrt alles darunter (Abwärts-Sweep), um tol vergrößert.
    roof=True: zusätzlich 45°-Dach (Querschnitt schrumpft nach oben um dz je dz), damit die
    Unterseiten des aufgeschobenen Teils ohne Stützen druckbar bleiben."""
    import manifold3d as m3
    body = mans[0] if len(mans) == 1 else union(mans)
    zs = np.arange(z1, z0 - dz, -dz)
    cs = {}
    for z in zs:
        c = body.slice(float(z))
        cs[z] = None if c.is_empty() else c.offset(tol, m3.JoinType.Round)
    region = {}
    acc = None
    for i, z in enumerate(zs):                    # von oben nach unten akkumulieren
        if cs[z] is not None:
            acc = cs[z] if acc is None else (acc + cs[z])
        r = acc
        below = cs[zs[i + 1]] if i + 1 < len(zs) else None     # Merkmale, deren Oberkante
        if below is not None:                                    # zwischen zwei Schnitten liegt
            r = below if r is None else (r + below)
        region[z] = r
    slabs = []
    prev = None
    for z in zs[::-1]:                            # von unten nach oben: Dach
        cur = region[z]
        if roof and prev is not None:
            sh = prev.offset(-dz, m3.JoinType.Miter)
            cur = sh if cur is None else (cur + sh)
        prev = cur
        if cur is not None and not cur.is_empty():
            slabs.append(m3.Manifold.extrude(cur, dz + 0.02).translate((0, 0, float(z) - dz)))
    return union(slabs)


def _levels(z0, lo, hi, h):
    """Schichtmitten auf dem festen Raster z0 + h/2 + k·h (wie Slicer und Schichtprüfung)."""
    k0 = max(0, int(math.floor((lo - z0) / h)))
    k1 = int(math.ceil((hi - z0) / h))
    return [z0 + h * 0.5 + k * h for k in range(k0, k1 + 1)]


def _slab(cs, z, h):
    import manifold3d as m3
    return m3.Manifold.extrude(cs.offset(0.02, m3.JoinType.Miter), h + 0.02).translate((0, 0, float(z) - h * 0.5 - 0.01))


def printable_fill(man, z0, dz=0.2, keep_out=None, angle=45.0, return_fill=False):
    """Macht einen Körper (Druckrichtung +Z, Bett bei z0) stützenfrei druckbar, indem unter jedem
    Überhang Material mit 'angle' (gegen die Senkrechte) bis zum darunterliegenden Körper bzw. zum
    Bett ergänzt wird.  keep_out: Bereich, der frei bleiben muss (Steckwege, Taschen ...).
    Ablauf auf dem Schichtraster von oben nach unten: F(z) = S(z) ∪ shrink(F(z+dz)) − K(z)."""
    import manifold3d as m3
    bb = man.bounding_box()
    shrink = dz * math.tan(math.radians(angle))
    F_prev = None
    slabs = []
    for z in reversed(_levels(z0, z0, bb[5], dz)):
        S = man.slice(float(z))
        F = S if (F_prev is None or F_prev.is_empty()) else S + F_prev.offset(-shrink, m3.JoinType.Miter)
        if keep_out is not None:
            K = keep_out.slice(float(z))
            if not K.is_empty():
                F = F - K
        fill = (F - S).simplify(0.005)
        if not fill.is_empty() and fill.area() > 0.02:
            slabs.append(_slab(fill, z, dz))
        F_prev = F
    fill_m = union(slabs) if slabs else mf.Manifold()
    if return_fill:
        return fill_m
    return union([man, fill_m])


def roof_keepout(K, z0, dz=0.2, angle=45.0):
    """Hohlraum/Freiraum K mit Dach versehen: nach oben darf er sich höchstens mit 'angle'
    schließen (sonst hängt das Material darüber frei).  R(z+dz) = K(z+dz) ∪ shrink(R(z)).
    Schichtraster wie printable_fill (z0 = Druckbett)."""
    import manifold3d as m3
    bb = K.bounding_box()
    shrink = dz * math.tan(math.radians(angle))
    slabs = []
    R = None
    for z in _levels(z0, bb[2], bb[5] + 150, dz):
        S = K.slice(float(z))
        R = S if (R is None or R.is_empty()) else S + R.offset(-shrink, m3.JoinType.Miter)
        if R.is_empty() and z > bb[5]:
            break
        extra = (R - S).simplify(0.005)
        if not extra.is_empty() and extra.area() > 0.02:
            slabs.append(_slab(extra, z, dz))
    return union([K] + slabs)


def printable_carve(man, z0, h=0.2, angle=46.0, report=True):
    """Letzter Schritt nach der Stützfüllung: entfernt schichtweise (Schichtraster wie der Slicer)
    alles, was nicht auf der Schicht darunter aufliegt (Restinseln, Splitter).
    C(z) = S(z) ∩ grow(C(z-h), h·tan(angle))."""
    import manifold3d as m3
    bb = man.bounding_box()
    allow = h * math.tan(math.radians(angle))
    prev = None
    slabs = []
    removed = 0.0
    for z in _levels(z0, z0, bb[5], h):
        S = man.slice(float(z))
        if prev is None:
            C = S
        else:
            C = (S ^ prev.offset(allow, m3.JoinType.Miter)).simplify(0.005)
            R = (S - C).simplify(0.005)
            if not R.is_empty() and R.area() > 0.01:
                removed += R.area() * h
                slabs.append(_slab(R.offset(0.03, m3.JoinType.Miter), z, h))
        prev = C
    if report:
        print(f"   Restschnitt: {removed:.1f} mm³ in {len(slabs)} Schichten entfernt")
    return subtract(man, slabs) if slabs else man
