#!/usr/bin/env python3
"""STEP-Export des aktuellen Gesamtstands.

  export/step/yarncow.step        Baugruppe in Montagelage, farbig
  export/step/yarncow_kopf.step   Teilbaugruppe Kopf (Kopf, Hinterkopf, Maul, Hörner, Augen, Pupillen, Nasenlöcher) in Montagelage, farbig
  export/step/teile/<teil>.step   jedes Teil einzeln, in Druckausrichtung (wie export/3mf/<teil>.3mf)

Quellen: Kopf, Hinterkopf, Maul und Hörner aus der Blender-Bearbeitung (Montagelage: Blender-Ergebnis bzw.
cad/assets/blender, Druckausrichtung: export/3mf), Augen aus dem letzten build.py-Lauf, Körperteile aus
cad/koerper.py (Platten, Beine, Hufe, Hinterteil als exakte CAD-Körper).
Dichte Netze werden im STEP ausgedünnt (GitHub-Grenze 100 MB); die 3MF-Dateien bleiben in voller Auflösung.
Aufruf: python3 tools/step_export.py [--kopf kopf.stl] [--maul maul.stl]
"""
import os as _os, time as _time
_os.environ["TZ"] = "Europe/Berlin"; _time.tzset()   # Zeitstempel in deutscher Ortszeit (Container läuft auf UTC)
import argparse, os, sys, time, zipfile, re, math
import numpy as np
import trimesh
import cadquery as cq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from cad.params import COLORS
from cad.mesh import to_trimesh, mesh_to_tess_solid, enable_step_tessellation, rot_to_z

EXP = os.path.join(ROOT, "export")
BL = os.path.join(ROOT, "cad", "assets", "blender")
TMP = "/tmp/yarncow_build"
ASSY_TRI = {"kopf": 350_000, "maul": 150_000}      # Baugruppe: Obergrenze je Teil (Rest 350 000)
TEIL_TRI = 600_000                                  # Einzelteile


def duenn(tm, cap):
    if len(tm.faces) <= cap:
        return tm
    import fast_simplification
    vv, ff = fast_simplification.simplify(np.asarray(tm.vertices, np.float32), np.asarray(tm.faces),
                                          target_reduction=1 - cap / len(tm.faces))
    return trimesh.Trimesh(vv, ff, process=False)


def lies_3mf(p):
    s = zipfile.ZipFile(p).read("3D/3dmodel.model").decode()
    v = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', s), float)
    f = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', s), int)
    return trimesh.Trimesh(v, f, process=False)


def druckpose_shape(shp, up, spin=None):
    R = rot_to_z(up)
    if spin:
        a = math.radians(spin)
        R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]) @ R
    from OCP.gp import gp_Trsf
    t = gp_Trsf()
    t.SetValues(*R[0], 0.0, *R[1], 0.0, *R[2], 0.0)
    s = cq.Shape.cast(shp.wrapped.Moved(__import__("OCP.TopLoc", fromlist=["TopLoc_Location"]).TopLoc_Location(t)))
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    b = Bnd_Box(); BRepBndLib.AddOptimal_s(s.wrapped, b, False, False)
    x0, y0, z0, x1, y1, z1 = b.Get()
    return s.translate(cq.Vector(-(x0 + x1) / 2, -(y0 + y1) / 2, -z0))


def speichere(shp, name, col, pfad):
    a = cq.Assembly(name=f"YarnCow_{name}"); a.add(shp, name=name, color=cq.Color(col)); a.save(pfad)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kopf", default=os.path.join(TMP, "augen", "kopfA.stl"))
    ap.add_argument("--maul", default=os.path.join(TMP, "blender", "maulE.stl"))
    args = ap.parse_args()
    enable_step_tessellation()
    from cad.koerper import build_koerper
    t0 = time.time()
    parts = build_koerper()
    print(f"Körperteile: {len(parts)} ({time.time() - t0:.0f}s)")
    blender = {"kopf": (args.kopf, "braun"), "maul": (args.maul, "beige"),
               "horn_links": (os.path.join(BL, "horn_links_zapfen.stl"), "beige"),
               "horn_rechts": (os.path.join(BL, "horn_rechts_zapfen.stl"), "beige"),
               "auge_links": (os.path.join(TMP, "augen", "auge_links_weiss.stl"), "weiss"),
               "auge_rechts": (os.path.join(TMP, "augen", "auge_rechts_weiss.stl"), "weiss"),
               "pupille_links": (os.path.join(TMP, "augen", "auge_links_schwarz.stl"), "schwarz"),
               "pupille_rechts": (os.path.join(TMP, "augen", "auge_rechts_schwarz.stl"), "schwarz"),
               "nasenloch_links": (os.path.join(TMP, "blender", "nasenloch_links.stl"), "braun"),
               "nasenloch_rechts": (os.path.join(TMP, "blender", "nasenloch_rechts.stl"), "braun"),
               "hinterkopf": (os.path.join(BL, "hinterkopf.stl"), "braun")}
    os.makedirs(os.path.join(EXP, "step", "teile"), exist_ok=True)
    assy = cq.Assembly(name="YarnCow")
    kopf_assy = cq.Assembly(name="YarnCow_Kopf")          # alle zum Kopf gehörenden Teile
    for name, (src, col) in blender.items():
        tm = trimesh.load(src, process=True)
        hexc = COLORS[col][1]
        n0 = len(tm.faces)
        tm = duenn(tm, ASSY_TRI.get(name, 350_000))
        sol = mesh_to_tess_solid(tm)
        assy.add(sol, name=name, color=cq.Color(hexc)); kopf_assy.add(sol, name=name, color=cq.Color(hexc))
        tp = duenn(lies_3mf(os.path.join(EXP, "3mf", f"{name}.3mf")), TEIL_TRI)
        speichere(mesh_to_tess_solid(tp), name, hexc, os.path.join(EXP, "step", "teile", f"{name}.step"))
        print(f"   {name}: {n0} Dreiecke -> Baugruppe {len(tm.faces)}, Einzelteil {len(tp.faces)}")
    for name, p in parts.items():
        hexc = COLORS[p["color"]][1]
        shp = p.get("shape")
        if shp is None:
            tm = duenn(to_trimesh(p["mesh"]), p.get("step_tri", 350_000))
            assy.add(mesh_to_tess_solid(tm), name=name, color=cq.Color(hexc))
            tp = duenn(lies_3mf(os.path.join(EXP, "3mf", f"{name}.3mf")), TEIL_TRI)
            speichere(mesh_to_tess_solid(tp), name, hexc, os.path.join(EXP, "step", "teile", f"{name}.step"))
        else:
            from OCP.BRepTools import BRepTools
            BRepTools.Clean_s(shp.wrapped)
            assy.add(shp, name=name, color=cq.Color(hexc))
            speichere(druckpose_shape(shp, p["up"], p.get("spin")), name, hexc,
                      os.path.join(EXP, "step", "teile", f"{name}.step"))
        print(f"   {name}")
    kopf_assy.save(os.path.join(EXP, "step", "yarncow_kopf.step"))
    assy.save(os.path.join(EXP, "step", "yarncow.step"))
    print(f"fertig in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
