"""Alternative Vorderbeine/-hufe (Kippsicherheit) exportieren.

Baut bein_1/2 und huf_1/2 aus cad/koerper.py (Vorderbeine nach vorn gezogen), überträgt die Gravur (VL/VR) 1:1
von der Oberseite der finalen Beine in export/00_FinalExportPrint (Gravurgrund -> Prisma bis über die Oberseite)
und schreibt:
  export/3mf/<teil>.3mf, export/00_FinalExportPrint/<leg|hoof>_<k>_<farbe>_alternative.3mf, STL für Viewer
"""
import sys, os, json, time
os.environ["TZ"] = "Europe/Berlin"; time.tzset()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
import numpy as np, trimesh, manifold3d as m3
import build as B
from cad.koerper import build_koerper, BOT_Z0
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


parts = {k: v for k, v in build_koerper().items() if k in ("bein_1", "bein_2", "huf_1", "huf_2")}
rep = json.load(open("export/pruefbericht.json"))
for name, p in parts.items():
    man = B.part_manifold(p, False)
    k = int(name[-1])
    if name.startswith("bein"):
        g, a, t = gravur(k)
        man = man - g
        p["desc"] += f"; Gravur der Oberseite übernommen ({a:.1f} mm², {t:.2f} mm tief)"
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
    for r in rep:
        if r["teil"] == name:
            r.update(ok=bool(ok), druckmass_mm=[round(float(e), 1) for e in tp.extents], ueberhang_mm2=round(float(area), 1),
                     groesste_stelle_mm2=round(float(cmax), 1), bruecken_mm2=round(float(barea), 1),
                     volumen_cm3=round(man.volume() / 1000, 1), beschreibung=p["desc"])
json.dump(rep, open("export/pruefbericht.json", "w"), indent=1, ensure_ascii=False)
