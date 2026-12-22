"""Finale Beine/Hufe exportieren (bis 21.12.2026 „Alternative“): Vorderbeine/-hufe nach vorn gezogen (Kippsicherheit), Hinterbeine/-hufe mit
Ballasttasche für 9 Muttern M8 je Bein (Huf von unten verschraubt); alle Hufe mit Klaue.

Baut bein_1..4 und huf_1..4 aus cad/koerper.py, überträgt die Gravur (VL/VR/HL/HR) 1:1
von der Oberseite der finalen Beine in export/00_FinalExportPrint (Gravurgrund -> Prisma bis über die Oberseite)
(Klaue der Vorderhufe kommt aus cad/koerper.py).  Schreibt:
  export/3mf/<teil>.3mf, export/00_FinalExportPrint/<leg|hoof>_<k>_<farbe>.3mf,
  export/step/beine_hufe/<leg|hoof>_<k>_<farbe>.step (Druckausrichtung) +
  export/step/beine_hufe/beine_hufe.step (Baugruppe aller Beine/Hufe + Muttern in Montagelage), STL für Viewer
"""
import sys, os, json, time
os.environ["TZ"] = "Europe/Berlin"; time.tzset()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
import numpy as np, trimesh, manifold3d as m3
import build as B
from cad.koerper import build_koerper, BOT_Z0, GROUND, JOINT_Z, LEG_X, mutter_positionen, mutter_m8, hinterbein_teile
from cad.mesh import to_manifold
from cad.mesh import mesh_to_tess_solid, enable_step_tessellation
import cadquery as cq

from cad.mesh import to_trimesh, write_3mf
from cad.params import COLORS

OUT_STL = sys.argv[1] if len(sys.argv) > 1 else "/tmp/yarncow_build/beine_final"
os.makedirs(OUT_STL, exist_ok=True)
FIN = "export/00_FinalExportPrint"
# Vorlage (Oberseite, Gravur, Kanten): die ursprünglich gedruckten Beine des Auftraggebers; seit der Übernahme der
# Alternativen als final liegen sie nur noch im Git-Verlauf
SRC_REV = "ea4cfcd155ad10b32edf0c90177c2e714db2f143"


def original(name):
    import subprocess, io
    data = subprocess.run(["git", "show", f"{SRC_REV}:{FIN}/{name}.3mf"], capture_output=True, check=True).stdout
    return trimesh.util.concatenate(trimesh.load(io.BytesIO(data), file_type="3mf").dump())


def gravur(k):
    """Gravur aus der Oberseite des finalen Beins: Grundflächen (Normale +z, knapp unter der Oberseite) als Prismen."""
    m = original(f"leg_{k}_brown")
    n, c = m.face_normals, m.triangles_center
    sel = (n[:, 2] > 0.99) & (c[:, 2] < BOT_Z0 - 0.05) & (c[:, 2] > BOT_Z0 - 1.5)
    prisms = []
    for tri in m.triangles[sel]:
        z0 = tri[:, 2].min()
        pts = [(float(p[0]), float(p[1])) for p in tri]
        if np.cross(tri[1] - tri[0], tri[2] - tri[0])[2] < 0:
            pts = pts[::-1]
        prisms.append(m3.Manifold.extrude(m3.CrossSection([pts]), BOT_Z0 + 0.5 - z0).translate((0, 0, z0)))
    tiefe = BOT_Z0 - m.triangles_center[sel][:, 2].mean()
    return m3.Manifold.batch_boolean(prisms, m3.OpType.Add), m.area_faces[sel].sum(), tiefe


parts = {k: v for k, v in build_koerper().items() if k.startswith(("bein_", "huf_"))}
rep = json.load(open("export/pruefbericht.json"))
stp = []
for name, p in parts.items():
    man = B.part_manifold(p, False)
    k = int(name[-1])
    if name.startswith("bein") and k in (3, 4):
        # Hinterbein: Original des Auftraggebers (Oberseite, Kanten, Gravur, Bohrungen unverändert; Stand SRC_REV) + Ballasttasche
        t = hinterbein_teile(LEG_X[1], 1 if k == 3 else -1)
        M = lambda sh: to_manifold(sh, 0.03, 0.15)
        u = original(f"leg_{k}_brown")
        man = m3.Manifold(m3.Mesh(np.asarray(u.vertices, np.float32), np.asarray(u.faces, np.uint32)))
        for pl in t["boden_ruthex"]:
            man = man + M(pl)
        man = man - M(t["unten"]) - M(t["tasche"])
        for st in t["stifte_bein"]:
            man = man + M(st)
        for r_ in t["ruthex"] + t["fase_ruthex"]:
            man = man - M(r_)
        p["desc"] += "; Oberseite mit Gravur, Kanten und Ruthex-Bohrungen 1:1 vom ursprünglich gedruckten Bein"
    elif name.startswith("bein"):
        g, a, t = gravur(k)
        man = man - g
        man = max(man.decompose(), key=lambda q: q.volume())   # Splitter der Gravur (Volumen ~0) verwerfen
        p["desc"] += f"; Gravur der Oberseite übernommen ({a:.1f} mm², {t:.2f} mm tief)"
    else:
        p["desc"] += ("; Rundung R 0,5 oben" + (", Fase 0,5 am Steckloch" if k in (1, 2) else "") +
                      "; Klaue vorn (Spalt von der Sohle breit bis zur Fuge "
                      f"schmal auslaufend{'' if k in (1, 2) else ', etwas schwächer als vorn'}, Kanten R 0,6)")
    pm = B.print_pose(man, p)

    def druckmesh(pm):
        tp = to_trimesh(pm)
        tp = trimesh.Trimesh(np.round(tp.vertices, 4), tp.faces)   # wie im 3MF (4 Nachkommastellen), dann zusammenführen
        tp.update_faces(tp.nondegenerate_faces(height=1e-5)); tp.remove_unreferenced_vertices()
        return max(tp.split(only_watertight=False), key=lambda q: abs(q.volume))   # Splitter / Mini-Hohlräume verwerfen
    tp = druckmesh(pm)
    for tol in (0.002, 0.005):          # Mikrokanten, die nach dem Runden nicht mehr geschlossen sind
        if tp.is_watertight:
            break
        tp = druckmesh(pm.simplify(tol))
    bad, area, barea = B.overhang_check(tp); cmax = B.max_cluster(tp, bad)
    ok = man.status().name == "NoError" and len(man.decompose()) == 1 and area < p.get("overhang_ok", 1.0) and cmax < 5.0
    print(f"{name}: ok={ok} körper={len(man.decompose())} druck={np.round(tp.extents, 1)} überhang={area:.1f} "
          f"(max {cmax:.1f}) brücken={barea:.0f} vol={man.volume() / 1000:.2f}  {p['desc']}")
    col = COLORS[p["color"]][1]
    write_3mf(tp, f"export/3mf/{name}.3mf", name, col)
    fin = f"{FIN}/{'leg' if name.startswith('bein') else 'hoof'}_{k}_{'brown' if name.startswith('bein') else 'black'}.3mf"
    write_3mf(tp, fin, os.path.basename(fin)[:-4], col)
    to_trimesh(man).export(f"{OUT_STL}/{name}.stl")
    stp.append((os.path.basename(fin)[:-4], tp, to_trimesh(man), cq.Color(col)))
    for r in rep:
        if r["teil"] == name:
            r.update(ok=bool(ok), druckmass_mm=[round(float(e), 1) for e in tp.extents], ueberhang_mm2=round(float(area), 1),
                     groesste_stelle_mm2=round(float(cmax), 1), bruecken_mm2=round(float(barea), 1),
                     volumen_cm3=round(man.volume() / 1000, 1), beschreibung=p["desc"])
json.dump(rep, open("export/pruefbericht.json", "w"), indent=1, ensure_ascii=False)

# STEP separat für die Alternative: Einzelteile in Druckausrichtung + Baugruppe in Montagelage
enable_step_tessellation()
SD = "export/step/beine_hufe"; os.makedirs(SD, exist_ok=True)
assy = cq.Assembly(name="YarnCow_Beine_Hufe")
for nm, tp, ta, col in stp:
    a = cq.Assembly(name=f"YarnCow_{nm}"); a.add(mesh_to_tess_solid(tp), name=nm, color=col); a.save(f"{SD}/{nm}.step")
    assy.add(mesh_to_tess_solid(ta), name=nm, color=col)
grau = cq.Color("#9AA4AD")
for k, s_ in ((3, 1), (4, -1)):      # Ballast: Muttern M8 (Kaufteile) in Montagelage
    for j, (pos, a) in enumerate(mutter_positionen(LEG_X[1], s_)):
        assy.add(mutter_m8(pos, a), name=f"mutter_m8_bein{k}_{j + 1}", color=grau)
assy.save(f"{SD}/beine_hufe.step")
print("STEP:", sorted(os.listdir(SD)))
