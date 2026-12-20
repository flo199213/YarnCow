"""Hinterkopf: die von oben ankommende Fellform über die geraden Extrusionen weich nach unten auslaufen lassen.

Aufruf: blender -b --python-exit-code 1 -P hinterkopf_fell.py -- <ein.stl> <aus.stl>   (Vorlage: tools/hinterkopf_vorlage_stl.py)

Arbeitsweise mit Blender-Werkzeugen (Modifier mit Gewichtsgruppen):
  1. Netz nur im Arbeitsbereich (unterhalb der Bohrungen, hinter x = 0) verfeinern.
  2. Gewichtsgruppen: "band" (Übergang ankommende Form -> Extrusion), "rechts" (−y: Absatz/Überhang am kurzen
     Auslauf), "links" (+y: langer Auslauf mit flachen Facetten).
  3. Laplacian Smooth, Displace mit senkrecht gestreckter Wolkentextur (grobe Strähnen) nur links, danach glätten.
Fest (Gewicht 0): Ebene x = 0 samt Umriss, Decke z = 142 und Wände y = ±32,3 des Ausschnitts, Bohrungen."""
import bpy, bmesh, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib

a = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = a[0], a[1]
P = dict(gs_y0=32.6, gs_y1=33.8, gs_r=1.5, gs_rep=25, uk_it=150, st_it=200, lg_it=400, kn_rep=80, kn_fak=1.0, kn_b=3.0, band_it=12, band_lam=0.6, re_it=80, re_lam=1.0, li_str=0.7, li_sk=1.2, li_turb=1.0, li_b=7.0, li_it=80, li_lam=1.0)
for kv in a[2:]:
    k, v = kv.split("="); P[k] = type(P[k])(v)
Z_TOP = 147.5
Z_DECKE, Y_WAND = 142.0, 32.3
BOHR = [(16.0, 156.0), (-16.0, 156.0)]
KANTE = 0.5

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.wm.stl_import(filepath=SRC)
ob = bpy.context.selected_objects[0]
bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world)
ob.matrix_world.identity()
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
# Splitter ohne Volumen aus der STEP (bei y ≈ −32,25, z ≈ 141,75 in x = 0) und entartete Dreiecke entfernen
bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.calc_center_median().x) < 1e-3 and f.normal.x < -0.99
                           and abs(f.calc_center_median().y + 32.25) < 0.1], context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bmesh.ops.dissolve_degenerate(bm, dist=1e-3, edges=bm.edges)
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])


def fest_f(f):
    c = f.calc_center_median(); n = f.normal
    return (c.x > -0.02 and n.x > 0.999) or \
        (abs(abs(n.y) - 1) < 1e-3 and abs(abs(c.y) - Y_WAND) < 0.05 and c.z < Z_DECKE + 0.05) or \
        (abs(n.z + 1) < 1e-3 and abs(c.z - Z_DECKE) < 0.02 and abs(c.y) < Y_WAND)


def decke_f(f):
    c = f.calc_center_median()
    return abs(f.normal.z + 1) < 1e-3 and abs(c.z - Z_DECKE) < 0.02


def bereich_f(f):
    c = f.calc_center_median()
    return (c.z < 151.0 and c.x < -0.02 and (not fest_f(f) or decke_f(f))) or \
        (c.x > -0.02 and f.normal.x > 0.999 and c.y > Y_WAND and c.z < 140.0)      # Ebene am langen Auslauf (siehe unten)


for _ in range(10):
    lang = {e for f in bm.faces if bereich_f(f) for e in f.edges if e.calc_length() > KANTE}
    if not lang:
        break
    bmesh.ops.subdivide_edges(bm, edges=list(lang), cuts=1, use_grid_fill=True, use_single_edge=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
print("Netz:", len(bm.faces))
# Unterkante des Bandes (Kante Decke z = 142 / Rückseite): nur entlang der Kante waagrecht glätten (Taubin, schrumpft nicht)
def ssts(e0, e1, x):
    t = min(max((x - e0) / (e1 - e0), 0.0), 1.0)
    return t * t * (3 - 2 * t)
ukante = [e for e in bm.edges if len(e.link_faces) == 2 and (decke_f(e.link_faces[0]) != decke_f(e.link_faces[1]))
          and abs(e.verts[0].co.z - Z_DECKE) < 1e-3 and abs(e.verts[1].co.z - Z_DECKE) < 1e-3]
nb = {}
for e in ukante:
    a_, b_ = e.verts
    nb.setdefault(a_, []).append(b_); nb.setdefault(b_, []).append(a_)
# Deckendreiecke, die nur aus Kantenpunkten bestehen, bekommen einen Mittelpunkt (sonst klappen sie beim Glätten um)
spitz = [f for f in bm.faces if decke_f(f) and all(v in nb for v in f.verts)]
bmesh.ops.poke(bm, faces=spitz)
print("Deckendreiecke nur aus Kantenpunkten:", len(spitz))
uk_w = {v: ssts(0.3, 2.5, abs(abs(v.co.y) - Y_WAND)) * ssts(0.15, 2.5, -v.co.x) for v in nb}
for it in range(2 * P["uk_it"]):
    lam = 0.5 if it % 2 == 0 else -0.53
    neu = {}
    for v, ns in nb.items():
        if len(ns) != 2 or uk_w[v] <= 0:
            continue
        mx = sum(n.co.x for n in ns) / 2; my = sum(n.co.y for n in ns) / 2
        neu[v] = (v.co.x + lam * uk_w[v] * (mx - v.co.x), v.co.y + lam * uk_w[v] * (my - v.co.y))
    for v, (nx, ny) in neu.items():
        v.co.x, v.co.y = nx, ny
uk_idx = None
bm.verts.index_update()
fest_idx = {v.index for f in bm.faces if fest_f(f) for v in f.verts}
# Decke (z = 142) ohne Ränder an x = 0 und an den Wänden: darf in der Ebene gleiten (nur waagrecht), damit die Riefen bis unten verschwinden
kante_idx = {v.index for f in bm.faces if fest_f(f) and abs(f.normal.z + 1) < 1e-3 for v in f.verts
             if abs(abs(v.co.y) - Y_WAND) > 0.05 and v.co.x < -0.02}
fest_idx -= kante_idx
bm.verts.index_update()
uk_idx = {v.index for v in nb}
kante_idx -= uk_idx
bm.to_mesh(ob.data); bm.free()
me = ob.data


def sst(e0, e1, x):
    t = min(max((x - e0) / (e1 - e0), 0.0), 1.0)
    return t * t * (3 - 2 * t)


g_band = ob.vertex_groups.new(name="band")
g_re = ob.vertex_groups.new(name="rechts")
g_li = ob.vertex_groups.new(name="links")
g_kn = ob.vertex_groups.new(name="knick")
g_st = ob.vertex_groups.new(name="riefen")
g_de = ob.vertex_groups.new(name="decke")
for v in me.vertices:
    if v.index in fest_idx:
        continue
    x, y, z = v.co
    if x > -0.02:
        continue
    w0 = sst(0.15, 2.5, -x)
    if z < Z_DECKE + 0.5 and abs(abs(y) - Y_WAND) < 1.2:             # Wände des Ausschnitts
        w0 *= sst(0.1, 1.2, abs(abs(y) - Y_WAND))
    for by, bz in BOHR:
        w0 *= sst(5.0, 7.0, math.hypot(y - by, z - bz))
    if w0 <= 0:
        continue
    # waagrechtes Glätten (nur x/y): senkrechte Extrusions-Riefen entfernen, Höhe und Deckenebene bleiben
    ws = w0 * (1 - sst(Z_TOP, Z_TOP + 3.0, z)) * (0.0 if v.index in uk_idx else 1.0)
    if ws > 0:
        g_st.add([v.index], ws, "REPLACE")
    if v.index in kante_idx:
        g_de.add([v.index], w0, "REPLACE")
        continue
    w0 *= sst(0.0, 1.0, z - Z_DECKE) if abs(y) < Y_WAND else 1.0   # allseitiges Glätten nicht an der Deckenkante
    if w0 <= 0:
        continue
    wb = w0 * (1 - sst(Z_TOP + 1.0, Z_TOP + 3.5, z))
    if wb > 0:
        g_band.add([v.index], wb, "REPLACE")
    wk = w0 * (1 - sst(0, P["kn_b"], abs(z - Z_TOP)))
    if wk > 0:
        g_kn.add([v.index], wk, "REPLACE")
    if y < -Y_WAND + 0.5 and z < Z_TOP + 2.5:
        g_re.add([v.index], w0 * (1 - sst(Z_TOP, Z_TOP + 2.5, z)), "REPLACE")
    if y > Y_WAND - 0.5 and z < Z_TOP + 1.0:
        g_li.add([v.index], w0 * (1 - sst(Z_TOP - 2.0, Z_TOP + 1.0, z)), "REPLACE")

ob.data = me.copy(); me = ob.data
bpy.context.view_layer.objects.active = ob; ob.select_set(True)


def laplace(gruppe, it, lam, name):
    if it <= 0:
        return
    m = ob.modifiers.new(name, "LAPLACIANSMOOTH")
    m.vertex_group = gruppe; m.iterations = it; m.lambda_factor = lam; m.lambda_border = 0.0
    m.use_volume_preserve = False; m.use_normalized = True
    bpy.ops.object.modifier_apply(modifier=name)


# Knick zwischen ankommender Form und Extrusion weich verschleifen (Smooth-Modifier, nur in der Knickzone)
if P["kn_rep"] > 0:
    m = ob.modifiers.new("k", "SMOOTH"); m.vertex_group = "knick"; m.factor = P["kn_fak"]; m.iterations = P["kn_rep"]
    m.use_x = m.use_y = m.use_z = True
    bpy.ops.object.modifier_apply(modifier="k")
laplace("band", P["band_it"], P["band_lam"], "l1")
# rechter Auslauf: Absatz/Überhang am Übergang Band -> kurzer Auslauf ausglätten (Smooth-Modifier, kräftig)
m = ob.modifiers.new("r", "SMOOTH"); m.vertex_group = "rechts"; m.factor = 1.0; m.iterations = P["re_it"]
bpy.ops.object.modifier_apply(modifier="r")
# Riefen der Extrusion: Smooth-Modifier nur waagrecht (z aus)
m = ob.modifiers.new("s", "SMOOTH"); m.vertex_group = "riefen"; m.factor = 0.5; m.iterations = P["st_it"]
m.use_x = m.use_y = True; m.use_z = False
bpy.ops.object.modifier_apply(modifier="s")
# Deckenfläche in ihrer Ebene entspannen (Unterkante fest), damit keine Dreiecke umklappen
m = ob.modifiers.new("de", "SMOOTH"); m.vertex_group = "decke"; m.factor = 0.5; m.iterations = 60
m.use_x = m.use_y = True; m.use_z = False
bpy.ops.object.modifier_apply(modifier="de")
# linker Auslauf: erst sauber glätten (Facetten, Kanten weg), dann breite flache Strähnen
m = ob.modifiers.new("lg", "SMOOTH"); m.vertex_group = "links"; m.factor = 0.5; m.iterations = P["lg_it"]
bpy.ops.object.modifier_apply(modifier="lg")
if P["li_str"] > 0:
    # senkrechte Streifen (Marble, Sinus, leicht verwirbelt) = grobe Strähnen; nur nach außen (mid_level 0)
    tex = bpy.data.textures.new("straehnen", "MARBLE"); tex.marble_type = "SOFT"; tex.noise_basis_2 = "SIN"
    tex.noise_scale = P["li_sk"]; tex.turbulence = P["li_turb"]; tex.noise_depth = 0
    emp = bpy.data.objects.new("tex_raum", None); bpy.context.scene.collection.objects.link(emp)
    emp.scale = (P["li_b"], P["li_b"], 60.0)                                  # entlang z kaum Änderung -> senkrechte Strähnen
    d = ob.modifiers.new("d", "DISPLACE"); d.texture = tex; d.texture_coords = "OBJECT"; d.texture_coords_object = emp
    d.vertex_group = "links"; d.strength = P["li_str"]; d.mid_level = 0.0; d.direction = "NORMAL"
    bpy.ops.object.modifier_apply(modifier="d")
laplace("links", P["li_it"], P["li_lam"], "l3")

# Langer Auslauf (+y): die Unterkante der Ebene x = 0 soll bündig auf dem Rand der Kopf-Rückfläche enden – weder darf
# vom Hinterkopf noch vom Kopf eine flache Fläche sichtbar sein. Je Spalte y wird der Auslauf weich gestaucht bzw.
# gestreckt: Δz = (z_kopf(y) − z_unten(y)) · (1 − smoothstep(z_unten, 146, z)), quer über y weich eingeblendet.
# Gleiche Verschiebung für alle x: die Ebene bleibt flach auf dem Bett (wie Proportional Editing, stetig, ohne Schnitt).
import json
POLY = [[tuple(p) for p in pg] for pg in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
        "..", "..", "cad", "assets", "blender", "kopf_rueckflaeche.json")))["polygone"]]


def z_kopf_roh(y):
    """Unterkante der Kopf-Rückfläche in der Spalte y (unterster Schnitt im Bereich z 112…146)."""
    zs = [z1 + (y - y1) * (z2 - z1) / (y2 - y1) for pg in POLY for (y1, z1), (y2, z2) in zip(pg, pg[1:])
          if (y1 > y) != (y2 > y)]
    zs = [z for z in zs if 112.0 < z < 146.0]
    return min(zs) if zs else None


_zk = {}


def z_kopf(y):
    """über ±gs_r gemittelt (Stufen im Kopfrand weich), auf 0,05 mm gerastert."""
    k = round(y / 0.05)
    if k not in _zk:
        w = [z_kopf_roh(k * 0.05 + d * 0.1) for d in range(-int(P["gs_r"] / 0.1), int(P["gs_r"] / 0.1) + 1)]
        w = [z for z in w if z is not None]
        _zk[k] = sum(w) / len(w) if w else None
    return _zk[k]


Y0 = P["gs_y0"]
# Unterkante der eigenen Ebene x = 0 exakt aus ihren Randkanten (Schnitt mit der Senkrechten y)
_bm = bmesh.new(); _bm.from_mesh(me)
def _eben(f):
    return f.calc_center_median().x > -0.005 and f.normal.x > 0.999
RAND = [((e.verts[0].co.y, e.verts[0].co.z), (e.verts[1].co.y, e.verts[1].co.z)) for e in _bm.edges
        if len(e.link_faces) == 2 and _eben(e.link_faces[0]) != _eben(e.link_faces[1])
        and max(e.verts[0].co.y, e.verts[1].co.y) > Y0 - 1 and min(e.verts[0].co.z, e.verts[1].co.z) < 146.0]
_bm.free()
_zu = {}


def z_unten(y):
    k = round(y / 0.05)
    if k not in _zu:
        yy = k * 0.05
        zs = [z1 + (yy - y1) * (z2 - z1) / (y2 - y1) for (y1, z1), (y2, z2) in RAND if (y1 > yy) != (y2 > yy)]
        zs = [z for z in zs if z < 146.0]
        _zu[k] = min(zs) if zs else None
    return _zu[k]


_zug = {}


def z_unten_glatt(y):
    k = round(y / 0.05)
    if k not in _zug:
        w = [z_unten(k * 0.05 + d * 0.1) for d in range(-int(P["gs_r"] / 0.1), int(P["gs_r"] / 0.1) + 1)]
        w = [z for z in w if z is not None]
        _zug[k] = sum(w) / len(w) if w else None
    return _zug[k]


def _dummy():
    k = 0
    return _zu[k]


n_gs = 0
dz_max = 0.0
for v in me.vertices:
    x, y, z = v.co
    t = sst(Y0, P["gs_y1"], y)
    if t <= 0 or z >= 146.0:
        continue
    zu, zk = z_unten_glatt(y), z_kopf(y)
    if zu is None or zk is None:
        continue
    dz = t * (zk - zu)
    v.co.z = z + dz * (1 - sst(zu, 146.0, z)); n_gs += 1
    dz_max = max(dz_max, abs(dz))
print("Auslauf an Kopfrand angepasst: %d Punkte, max. Hub %.2f mm" % (n_gs, dz_max))
g_gs = ob.vertex_groups.new(name="anpassen")
for v in me.vertices:
    if v.co.y > Y0 and v.co.z < 146.0 and v.co.x < -0.01:
        g_gs.add([v.index], sst(Y0, P["gs_y1"], v.co.y) * (1 - sst(136.0, 146.0, v.co.z)), "REPLACE")
if P["gs_rep"] > 0:
    m = ob.modifiers.new("gs", "SMOOTH"); m.vertex_group = "anpassen"; m.factor = 0.5; m.iterations = P["gs_rep"]
    m.use_x = m.use_y = m.use_z = True                            # Ebene x = 0 hat Gewicht 0 und bleibt
    bpy.ops.object.modifier_apply(modifier="gs")

bm = bmesh.new(); bm.from_mesh(me)
print("nicht-manifold:", sum(1 for e in bm.edges if not e.is_manifold), "| Volumen %.2f cm³" % (bm.calc_volume() / 1000))
blib.save_stl(bm, DST)
print("geschrieben", DST)
