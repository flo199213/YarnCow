"""Kopf ohne Horn per Netzchirurgie (Blender, ohne Boolean) – Kopf und Horn passen flächengenau.
1. Kopfdreiecke, die unverändert aus der Vorlage stammen, bleiben (Abgleich der Punkte über KD-Baum).
2. Geänderte Kopfdreiecke (alter Stummel, alte Tasche), die an den Hornbereich grenzen, fallen weg.
3. Fehlende Vorlagendreiecke dort kommen zurück, ohne die Hornfläche selbst.
4. Die vom Horn erzeugten Abschlussflächen (Wände, ebene Kappe, Ohransatz-Füllung) schließen den Kopf
   (umgekehrte Orientierung).
Aufruf: blender -b -P kopf_horn_tauschen.py -- <kopf.stl> <vorlage_prefix> <horn_prefix> <Seite +1|-1> <aus.stl>"""
import bpy, bmesh, sys, os
from mathutils import Vector, kdtree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib
a = sys.argv[sys.argv.index("--") + 1:]
sg = float(a[3])
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.wm.stl_import(filepath=a[0]); ko = bpy.context.selected_objects[0]
K = bmesh.new(); K.from_mesh(ko.data); bmesh.ops.remove_doubles(K, verts=K.verts[:], dist=1e-5)
V = blib.load_bin(a[1]); H = blib.load_bin(a[2])
for b in (K, V, H):
    b.verts.ensure_lookup_table(); b.faces.ensure_lookup_table(); b.verts.index_update()
kd = kdtree.KDTree(len(V.verts))
for v in V.verts:
    kd.insert(v.co, v.index)
kd.balance()


def vmap(b):
    m = {}
    for v in b.verts:
        co, i, d = kd.find(v.co)
        if d < 2e-4:                                    # STL float32-Genauigkeit
            m[v.index] = i
    return m


mk, mh = vmap(K), vmap(H)
key = lambda ids: tuple(sorted(ids))
Vkeys = {key([v.index for v in f.verts]): f.index for f in V.faces}
Kmatched, Kchanged = [], []
for f in K.faces:
    ids = [mk.get(v.index) for v in f.verts]
    (Kmatched if None not in ids and key(ids) in Vkeys else Kchanged).append(f)
used = {key([mk[v.index] for v in f.verts]) for f in Kmatched}
print("Kopf: unverändert", len(Kmatched), "geändert", len(Kchanged))
# Hornbereich (Vorlagenflächen im Horn) und Abschlussflächen des Horns
Hreg, Hclose = set(), []
for f in H.faces:
    ids = [mh.get(v.index) for v in f.verts]
    if None not in ids and key(ids) in Vkeys:
        Hreg.add(key(ids))
    else:
        Hclose.append(f)
print("Horn: Vorlagenflächen", len(Hreg), "Abschluss", len(Hclose))
# fehlende Vorlagenflächen, als zusammenhängende Gruppen; Gruppen, die den Hornbereich enthalten, zählen
miss = {k for k in Vkeys if k not in used}
adj = {}
for k in miss:
    for i in range(3):
        e = (min(k[i], k[(i + 1) % 3]), max(k[i], k[(i + 1) % 3]))
        adj.setdefault(e, []).append(k)
seen, groups = set(), []
for k in miss:
    if k in seen:
        continue
    st, g = [k], []
    seen.add(k)
    while st:
        c = st.pop(); g.append(c)
        for i in range(3):
            e = (min(c[i], c[(i + 1) % 3]), max(c[i], c[(i + 1) % 3]))
            for n in adj[e]:
                if n not in seen:
                    seen.add(n); st.append(n)
    groups.append(g)
hg = [g for g in groups if any(k in Hreg for k in g)]
add = [k for g in hg for k in g if k not in Hreg]
print("fehlende Gruppen", len(groups), "am Horn", len(hg), "-> zurück", len(add))
# geänderte Kopfflächen, die an diese Gruppen grenzen (gemeinsame Vorlagenpunkte), als Gruppen entfernen
gverts = {i for g in hg for k in g for i in k}
kadj = {}
for f in Kchanged:
    for e in f.edges:
        kadj.setdefault(e.index, []).append(f)
cset = set(Kchanged); drop = set()
for f in Kchanged:
    if f in drop:
        continue
    if any(mk.get(v.index) in gverts for v in f.verts):
        st = [f]; drop.add(f)
        while st:
            c = st.pop()
            for e in c.edges:
                for n in e.link_faces:
                    if n in cset and n not in drop and sg * n.calc_center_median().y > 20:   # nur diese Kopfseite
                        drop.add(n); st.append(n)
print("geänderte Kopfflächen entfernt", len(drop), "von", len(Kchanged))
# neues Netz
out = bmesh.new(); vv = {}
def VV(i):
    if i not in vv:
        vv[i] = out.verts.new(V.verts[i].co)
    return vv[i]
kv = {}
def KV(v):
    i = mk.get(v.index)
    if i is not None:
        return VV(i)
    if v.index not in kv:
        kv[v.index] = out.verts.new(v.co)
    return kv[v.index]
hv = {}
def HV(v):
    i = mh.get(v.index)
    if i is not None:
        return VV(i)
    if v.index not in hv:
        hv[v.index] = out.verts.new(v.co)
    return hv[v.index]
def face(vs):
    try:
        out.faces.new(vs)
    except ValueError:
        pass
stub = 0
for f in K.faces:
    if f in drop:
        continue
    ids = [mk.get(v.index) for v in f.verts]
    if None not in ids and key(ids) in Hreg:               # alter Hornstummel am Kopf -> gehört zum Horn
        stub += 1; continue
    face([KV(v) for v in f.verts])
print("Stummelflächen vom Kopf entfernt", stub)
for k in add:
    face([VV(v.index) for v in V.faces[Vkeys[k]].verts])
for f in Hclose:
    face([HV(v) for v in reversed(f.verts)])
bmesh.ops.recalc_face_normals(out, faces=out.faces[:])
print("Ergebnis Flächen", len(out.faces), "Rand", sum(e.is_boundary for e in out.edges), "nicht mannigfaltig",
      sum(not e.is_manifold for e in out.edges), "Volumen", round(out.calc_volume(), 1))
blib.save_stl(out, a[4])
