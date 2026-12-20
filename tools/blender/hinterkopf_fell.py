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
P = dict(gs_hub=12.0, gs_y0=34.5, gs_y1=38.5, uk_it=150, st_it=200, lg_it=400, kn_rep=80, kn_fak=1.0, kn_b=3.0, band_it=12, band_lam=0.6, re_it=80, re_lam=1.0, li_str=0.7, li_sk=1.2, li_turb=1.0, li_b=7.0, li_it=80, li_lam=1.0)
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

# Langer Auslauf (+y): unterhalb der Kopf-Rückfläche (deren Unterkante dort bei z ≈ 128,4 liegt) läge die Ebene
# x = 0 frei (sichtbar im Zusammenbau). Der äußere Teil des Auslaufs wird weich nach oben gestaucht (stetige,
# monotone Verschiebung Δz = HUB · (1 − smoothstep(117, 146, z)), quer über y weich eingeblendet) → die Strähne endet
# innen spitz schräg, außen hinter dem Kopfrand. Alle x gleich verschoben: Ebene x = 0 bleibt flach auf dem Bett.
HUB = P["gs_hub"]
n_gs = 0
for v in me.vertices:
    x, y, z = v.co
    t = sst(P["gs_y0"], P["gs_y1"], y)
    if t > 0 and z < 146.0:
        v.co.z = z + t * HUB * (1 - sst(117.0, 146.0, z)); n_gs += 1
print("Auslauf gestaucht: %d Punkte" % n_gs)

bm = bmesh.new(); bm.from_mesh(me)
print("nicht-manifold:", sum(1 for e in bm.edges if not e.is_manifold), "| Volumen %.2f cm³" % (bm.calc_volume() / 1000))
blib.save_stl(bm, DST)
print("geschrieben", DST)
