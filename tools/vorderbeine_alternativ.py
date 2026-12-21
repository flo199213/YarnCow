"""Alternative Vorderbeine/-hufe (Kippsicherheit) exportieren.

Baut bein_1/2 und huf_1/2 aus cad/koerper.py (Vorderbeine nach vorn gezogen), überträgt die Gravur (VL/VR) 1:1
von der Oberseite der finalen Beine in export/00_FinalExportPrint (Gravurgrund -> Prisma bis über die Oberseite)
und deutet vorn unten am Huf eine gespaltene Klaue an (gerundeter Spalt).  Schreibt:
  export/3mf/<teil>.3mf, export/00_FinalExportPrint/<leg|hoof>_<k>_<farbe>_alternative.3mf,
  export/step/alternative/<leg|hoof>_<k>_<farbe>_alternative.step (Druckausrichtung) +
  export/step/alternative/vorderbeine_alternative.step (Baugruppe der vier Teile in Montagelage), STL für Viewer
"""
import sys, os, json, time
os.environ["TZ"] = "Europe/Berlin"; time.tzset()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
import numpy as np, trimesh, manifold3d as m3
import build as B
from cad.koerper import build_koerper, BOT_Z0, GROUND, JOINT_Z
from cad.mesh import mesh_to_tess_solid, enable_step_tessellation
import cadquery as cq

# Klaue (Spalt vorn unten): von der Sohle bis KL_H hoch, KL_T tief ab der Sohlenvorderkante; Spalt hinten schmal
# (KL_BH), zur Front hin gerundet aufgeweitet (KL_BV) -> zwei angedeutete Zehen mit runden Kanten
KL_H, KL_T, KL_BV, KL_BH = 7.0, 13.0, 9.0, 1.6
from cad.mesh import to_trimesh, write_3mf
from cad.params import COLORS

OUT_STL = sys.argv[1] if len(sys.argv) > 1 else "/tmp/yarncow_build/vorderbeine"
os.makedirs(OUT_STL, exist_ok=True)
FIN = "export/00_FinalExportPrint"


def gravur(k):
    """Gravur aus der Oberseite des finalen Beins: Grundflächen (Normale +z, knapp unter der Oberseite) als Prismen."""
    m = trimesh.util.concatenate(trimesh.load(f"{FIN}/leg_{k}_brown.3mf").dump())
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


def klaue(man):
    """Gerundeter Keil (Hülle aus Kugeln) mittig vorn: oben und hinten rund, nach vorn offen und breiter."""
    tm = to_trimesh(man); v = tm.vertices
    sole = v[v[:, 2] < GROUND + 0.05]
    xf = sole[:, 0].max() + 4.0                                 # vor der Sohlenvorderkante (Rundung R 4)
    yc = 0.5 * (v[:, 1].min() + v[:, 1].max())
    xb = sole[:, 0].max() - KL_T
    zt = GROUND + KL_H
    rb, rv = KL_BH / 2, KL_BV / 2
    kug = []
    for (x, r) in ((xb, rb), (xb + 0.6 * KL_T, 1.3 * rb)):          # schmaler Spalt
        for z in (zt - r, GROUND - 3.0):
            kug.append(m3.Manifold.sphere(r, 48).translate((x, yc, z)))
    spalt = m3.Manifold.batch_hull(kug)
    kug = []
    for z in (zt - 1.2 - rv, GROUND - 3.0):                           # gerundete Aufweitung vorn
        kug.append(m3.Manifold.sphere(rv, 64).translate((xf + rv - 3.5, yc, z)))
    kug.append(m3.Manifold.sphere(1.3 * rb, 32).translate((xb + 0.6 * KL_T, yc, zt - 1.3 * rb)))
    kug.append(m3.Manifold.sphere(1.3 * rb, 32).translate((xb + 0.6 * KL_T, yc, GROUND - 3.0)))
    vorn = m3.Manifold.batch_hull(kug)
    return man - (spalt + vorn), (xb, xf, yc)


parts = {k: v for k, v in build_koerper().items() if k in ("bein_1", "bein_2", "huf_1", "huf_2")}
rep = json.load(open("export/pruefbericht.json"))
stp = []
for name, p in parts.items():
    man = B.part_manifold(p, False)
    k = int(name[-1])
    if name.startswith("bein"):
        g, a, t = gravur(k)
        man = man - g
        p["desc"] += f"; Gravur der Oberseite übernommen ({a:.1f} mm², {t:.2f} mm tief)"
    else:
        man, kl = klaue(man)
        p["desc"] += "; Rundung R 0,5 oben, Fase 0,5 am Steckloch (wie hinten); Klaue vorn unten angedeutet"
    pm = B.print_pose(man, p); tp = to_trimesh(pm)
    bad, area, barea = B.overhang_check(tp); cmax = B.max_cluster(tp, bad)
    ok = man.status().name == "NoError" and len(man.decompose()) == 1 and area < p.get("overhang_ok", 1.0) and cmax < 5.0
    print(f"{name}: ok={ok} körper={len(man.decompose())} druck={np.round(tp.extents, 1)} überhang={area:.1f} "
          f"(max {cmax:.1f}) brücken={barea:.0f} vol={man.volume() / 1000:.2f}  {p['desc']}")
    col = COLORS[p["color"]][1]
    write_3mf(tp, f"export/3mf/{name}.3mf", name, col)
    fin = f"{FIN}/{'leg' if name.startswith('bein') else 'hoof'}_{k}_{'brown' if name.startswith('bein') else 'black'}_alternative.3mf"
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
SD = "export/step/alternative"; os.makedirs(SD, exist_ok=True)
assy = cq.Assembly(name="YarnCow_Vorderbeine_Alternative")
for nm, tp, ta, col in stp:
    a = cq.Assembly(name=f"YarnCow_{nm}"); a.add(mesh_to_tess_solid(tp), name=nm, color=col); a.save(f"{SD}/{nm}.step")
    assy.add(mesh_to_tess_solid(ta), name=nm, color=col)
assy.save(f"{SD}/vorderbeine_alternative.step")
print("STEP:", sorted(os.listdir(SD)))
