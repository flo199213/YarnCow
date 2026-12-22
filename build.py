#!/usr/bin/env python3
"""Baut die YarnCow-Baugruppe, prüft alle Teile und exportiert:
  export/step/yarncow.step      Baugruppe (farbig)
  export/3mf/<teil>.3mf         jedes Teil in Druckausrichtung
  export/preview/*.png          Vorschaubilder
Aufruf: python3 build.py [--only teil1,teil2] [--no-export] [--no-render] [--fast]
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
import cadquery as cq
import trimesh

from cad.params import COLORS, OVERHANG_MAX
from cad.util import V, to_bed

ROOT = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.join(ROOT, "export")
TMP = os.environ.get("YARNCOW_TMP", "/tmp/yarncow_build")
BED = 300.0
STEP_MAX_TRI = 350_000   # GitHub-Dateigrenze 100 MB: dichte Netze im STEP ausdünnen
WEB_MAX_TRI = 300_000    # Webviewer: Netze in Montagelage, dichte Netze ausgedünnt
VIEWER = os.path.join(ROOT, "docs", "viewer")
# Explosionsansicht: Teile, die mit einem anderen Teil mitwandern (relativ dazu auseinander)
WEB_PARENT = {"maul": "kopf", "auge_links": "kopf", "auge_rechts": "kopf",
              "horn_links": "kopf", "horn_rechts": "kopf", "huf_1": "bein_1", "huf_2": "bein_2",
              "huf_3": "bein_3", "huf_4": "bein_4", "pupille_links": "auge_links", "pupille_rechts": "auge_rechts",
              "nasenloch_links": "maul", "nasenloch_rechts": "maul", "bein_1": "bodenplatte", "bein_2": "bodenplatte",
              "bein_3": "bodenplatte", "bein_4": "bodenplatte"}
WEB_MONTAGE = {   # Explosionsansicht: Montagerichtung (Einheitsvektor, aus dem CAD) und Weg in mm
    'auge_links': ((0.7027, 0.7115, 0.0089), 30),
    'pupille_links': ((0.7027, 0.7115, 0.0089), 12),
    'auge_rechts': ((0.8585, -0.5128, -0.0009), 30),
    'pupille_rechts': ((0.8585, -0.5128, -0.0009), 12),
    'horn_links': ((0.0681, 0.9854, 0.1561), 45),
    'horn_rechts': ((0.0197, -0.9943, 0.1048), 45),
    'maul': ((0.9726, 0.0109, -0.2322), 45),
    'nasenloch_links': ((0.9726, 0.0109, -0.2322), 12),
    'nasenloch_rechts': ((0.9726, 0.0109, -0.2322), 12),
    'bein_1': ((0.0512, 0.2076, -0.9769), 60),
    'huf_1': ((0.0, 0.0, -1.0), 35),
    'bein_2': ((0.0512, -0.2076, -0.9769), 60),
    'huf_2': ((0.0, 0.0, -1.0), 35),
    'bein_3': ((-0.0512, 0.2076, -0.9769), 60),
    'huf_3': ((0.0, 0.0, -1.0), 35),
    'bein_4': ((-0.0512, -0.2076, -0.9769), 60),
    'huf_4': ((0.0, 0.0, -1.0), 35),
}


def export_web(parts, report):
    """Webviewer (docs/viewer/index.html): jedes Teil als GLB in Montagelage + teile.json."""
    from cad.mesh import to_trimesh
    mdir = os.path.join(VIEWER, "modelle")
    os.makedirs(mdir, exist_ok=True)
    rep = {r["teil"]: r for r in report}
    items = []
    for name, p in parts.items():
        tm = to_trimesh(p["_man"])
        if len(tm.faces) > WEB_MAX_TRI:
            import fast_simplification
            vv, ff = fast_simplification.simplify(np.asarray(tm.vertices, np.float32), np.asarray(tm.faces),
                                                  target_reduction=1 - WEB_MAX_TRI / len(tm.faces))
            tm = trimesh.Trimesh(vv, ff, process=False)
        tm.export(os.path.join(mdir, f"{name}.glb"))
        r = rep.get(name, {})
        items.append(dict(name=name, datei=f"modelle/{name}.glb", farbe=COLORS[p["color"]][0],
                          hex=COLORS[p["color"]][1], beschreibung=p.get("desc", ""),
                          druckmass_mm=r.get("druckmass_mm"), volumen_cm3=r.get("volumen_cm3"),
                          eltern=WEB_PARENT.get(name), dreiecke=int(len(tm.faces))))
        if name in WEB_MONTAGE:
            items[-1].update(richtung=list(WEB_MONTAGE[name][0]), weg=WEB_MONTAGE[name][1])
    for f in os.listdir(mdir):                       # Teile, die es nicht mehr gibt
        if f.endswith(".glb") and f[:-4] not in parts:
            os.remove(os.path.join(mdir, f))
    with open(os.path.join(VIEWER, "teile.json"), "w") as fh:
        json.dump(dict(stand=time.strftime("%d.%m.%Y %H:%M"), teile=items), fh, indent=1, ensure_ascii=False)
    print(f"   Webviewer: {len(items)} Teile nach docs/viewer/modelle exportiert")


def collect(only=None):
    """Kopf aus der Vorlage (cad/kopf_import.py, Schritt 1) + Körper (cad/koerper.py, Schritt 2)."""
    import manifold3d as m3
    from cad.kopf_import import build_parts
    from cad.koerper import build_koerper, kopf_insert_holes
    from cad.mesh import to_manifold
    parts = {}
    kp, _ = build_parts(report=True)
    for name, p in kp.items():
        parts[name] = dict(mesh=p["man"], up=p["up"], color=p["color"], desc=p["desc"],
                           layer_check=name in ("horn_links", "horn_rechts"))
        if "ins" in p:
            parts[name]["ins"] = p["ins"]
    # Kopf: Ruthex-Einsätze an der Rückseite für die Laschen von Deck- und Bodenplatte
    holes = m3.Manifold.batch_boolean([to_manifold(h, 0.02, 0.15) for h in kopf_insert_holes()], m3.OpType.Add)
    parts["kopf"]["mesh"] = parts["kopf"]["mesh"] - holes
    parts["kopf"]["desc"] += "; 4 Ruthex M3 an der Rückseite; mit Stützen drucken"
    parts["kopf"]["supports"] = True          # Fellüberhänge: Druck mit Slicer-Stützen (Vorgabe 16.12.2026)
    # Maul: Sichtfläche stützfrei; nur die verdeckte Rückseite (steckt in der Kopftasche) braucht
    # wenige Stützen vom Druckbett (Rückwand ab dem Zapfenrand schon 40° angeschrägt)
    parts["maul"]["supports"] = True
    parts["maul"]["desc"] += "; Stützen nur an der verdeckten Rückseite (vom Druckbett)"
    parts.update(build_koerper())
    if only:
        parts = {k: v for k, v in parts.items() if any(k.startswith(o) for o in only)}
    return parts


def part_manifold(p, fast=False):
    from cad.mesh import to_manifold
    if p.get("mesh") is not None:
        return p["mesh"]
    return to_manifold(p["shape"], 0.08 if fast else 0.03, 0.25 if fast else 0.15)


def print_pose(man, p):
    from cad.mesh import rot_to_z, transform
    R = rot_to_z(p["up"])
    if p.get("spin"):
        a = math.radians(p["spin"])
        Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        R = Rz @ R
    m = transform(man, R)
    lo, hi = np.array(m.bounding_box()[:3]), np.array(m.bounding_box()[3:])
    return transform(m, None, [-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])


def overhang_check(m, max_deg=OVERHANG_MAX + 2.5, bed_eps=0.3):
    """Dreiecke, die steiler als max_deg (gegen die Senkrechte) nach unten zeigen und nicht auf
    dem Bett liegen. +2.5° Toleranz für Tessellierung exakter 45°-Flächen.
    Waagrechte Decken (Brücken) werden getrennt gezählt."""
    n = m.face_normals
    c = m.triangles_center
    lim = -math.sin(math.radians(max_deg))   # nz < lim -> zu steil
    bad = (n[:, 2] < lim) & (c[:, 2] > bed_eps)
    bridge = bad & (n[:, 2] < -0.9995)
    return bad & ~bridge, m.area_faces[bad & ~bridge].sum(), m.area_faces[bridge].sum()


def layer_check(man, h=0.2, max_deg=OVERHANG_MAX + 2.5):
    """Prüfung wie im Slicer: jede Schicht muss auf der vorherigen aufliegen (seitlicher Überstand
    höchstens h*tan(max_deg)).  Liefert (größte freie Stelle in mm², Summe, Anzahl freier Inseln)."""
    import manifold3d as m3
    bb = man.bounding_box()
    allow = h * math.tan(math.radians(max_deg))
    prev = None
    worst, total, islands = 0.0, 0.0, 0
    z = bb[2] + h * 0.5
    while z < bb[5]:
        S = man.slice(float(z))
        if prev is not None and not S.is_empty():
            free = S - prev.offset(allow, m3.JoinType.Round)
            if not free.is_empty():
                for part in free.decompose():
                    a = part.area()
                    if a < 0.05:
                        continue
                    total += a
                    worst = max(worst, a)
                for comp in S.decompose():
                    # schmaler als eine halbe Linienbreite (0,45 mm): erzeugt der Slicer nicht
                    if (comp ^ prev).is_empty() and comp.area() > 0.3 and not comp.offset(-0.225, m3.JoinType.Miter).is_empty():
                        islands += 1
        prev = S
        z += h
    return worst, total, islands


def max_cluster(m, mask):
    """Fläche der größten zusammenhängenden Überhang-Stelle."""
    idx = np.where(mask)[0]
    if len(idx) == 0:
        return 0.0
    import networkx as nx
    sel = set(idx.tolist())
    g = nx.Graph(); g.add_nodes_from(idx)
    for a, b in m.face_adjacency:
        if a in sel and b in sel:
            g.add_edge(a, b)
    return max(m.area_faces[list(c)].sum() for c in nx.connected_components(g))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--no-export", action="store_true")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--fast", action="store_true")
    args = ap.parse_args()
    only = [o for o in args.only.split(",") if o]
    os.makedirs(TMP, exist_ok=True)
    t0 = time.time()
    parts = collect(only)
    print(f"Teile gebaut in {time.time()-t0:.1f}s: {len(parts)}")

    from cad.mesh import to_trimesh, write_3mf, mesh_to_tess_solid, enable_step_tessellation
    report = []
    scene_parts = []
    overhang_parts = []
    ok_all = True
    for name, p in parts.items():
        man = part_manifold(p, args.fast)
        valid = man.status().name == "NoError" and not man.is_empty()
        nsol = len(man.decompose())
        pm = print_pose(man, p)
        tp = to_trimesh(pm)
        ext = tp.extents
        fits = all(e <= BED for e in ext)
        bad, area, barea = overhang_check(tp)
        cmax = max_cluster(tp, bad)
        if p.get("supports"):             # bewusst mit Stützen gedruckt: nur Körper/Bauraum prüfen
            ok = valid and nsol == 1 and fits
            print(f"   {name}: Druck mit Stützen (Überhang {area:.0f} mm²)")
        elif p.get("layer_check"):          # Prüfung schichtweise wie im Slicer
            lw, lt, isl = layer_check(pm)
            ok = valid and nsol == 1 and fits and lw < 5.0 and isl == 0
            print(f"   Schichtprüfung {name}: größte freie Stelle {lw:.1f} mm², Summe {lt:.1f} mm², freie Inseln {isl}")
        else:
            ok = valid and nsol == 1 and fits and area < p.get("overhang_ok", 1.0) and cmax < 5.0
        ok_all &= ok
        vol = man.volume() / 1000
        report.append(dict(teil=name, farbe=COLORS[p["color"]][0], ok=bool(ok), koerper=nsol,
                           druckmass_mm=[round(float(e), 1) for e in ext],
                           ueberhang_mm2=round(float(area), 1), groesste_stelle_mm2=round(float(cmax), 1), bruecken_mm2=round(float(barea), 1),
                           volumen_cm3=round(vol, 1), beschreibung=p.get("desc", "")))
        flag = "OK " if ok else "!! "
        print(f"{flag}{name:14s} valid={valid} körper={nsol} druck={ext[0]:.0f}x{ext[1]:.0f}x{ext[2]:.0f} "
              f"überhang={area:.1f}mm² (max {cmax:.1f}) brücken={barea:.0f}mm² vol={vol:.1f}cm³ tris={len(tp.faces)}")
        if not args.no_render:
            ta = to_trimesh(man)
            f = os.path.join(TMP, f"{name}.stl")
            ta.export(f)
            scene_parts.append(dict(stl=f, color=COLORS[p["color"]][1], name=name))
            if area > 0.5:
                sub = tp.submesh([np.where(bad)[0]], append=True)
                fo = os.path.join(TMP, f"{name}_oh.stl")
                sub.export(fo)
                fp = os.path.join(TMP, f"{name}_print.stl")
                tp.export(fp)
                overhang_parts.append((name, fp, fo))
        if not args.no_export:
            os.makedirs(os.path.join(EXP, "3mf"), exist_ok=True)
            write_3mf(tp, os.path.join(EXP, "3mf", f"{name}.3mf"), name, COLORS[p["color"]][1])
        p["_man"] = man

    if not args.no_export:
        os.makedirs(os.path.join(EXP, "step"), exist_ok=True)
        enable_step_tessellation()
        assy = cq.Assembly(name="YarnCow")
        for name, p in parts.items():
            col = cq.Color(COLORS[p["color"]][1])
            shp = p.get("shape")
            if shp is None:
                t1 = time.time()
                tm = to_trimesh(p["_man"])
                cap = p.get("step_tri", STEP_MAX_TRI)
                if len(tm.faces) > cap:               # STEP nur zur Ansicht/Montage: ausgedünnt (3MF voll)
                    import fast_simplification
                    vv, ff = fast_simplification.simplify(np.asarray(tm.vertices, np.float32), np.asarray(tm.faces),
                                                          target_reduction=1 - cap / len(tm.faces))
                    tm = trimesh.Trimesh(vv, ff, process=False)
                shp = mesh_to_tess_solid(tm)
                print(f"   STEP tesselliert: {name} ({len(tm.faces)} Dreiecke, {time.time()-t1:.0f}s)")
            else:
                from OCP.BRepTools import BRepTools
                BRepTools.Clean_s(shp.wrapped)      # nur exakte Geometrie, keine Zusatz-Triangulierung
            assy.add(shp, name=name, color=col)
        assy.save(os.path.join(EXP, "step", "yarncow.step"))
        with open(os.path.join(EXP, "pruefbericht.json"), "w") as fh:
            json.dump(report, fh, indent=1, ensure_ascii=False)
        if not only:
            export_web(parts, report)

    if not args.no_render and scene_parts:
        views = [
            dict(name="schraeg_vorne", dir=[1.0, -0.75, 0.42]),
            dict(name="seite", dir=[0.0, -1.0, 0.08]),
            dict(name="vorne", dir=[1.0, 0.0, 0.1]),
            dict(name="hinten", dir=[-1.0, 0.55, 0.3]),
            dict(name="oben", dir=[0.25, -0.35, 1.0]),
        ]
        out = os.path.join(TMP, "scene.json")
        if only and os.path.exists(out):           # Teilbau: übrige Teile aus dem letzten Lauf behalten
            names = {sp["name"] for sp in scene_parts}
            old = json.load(open(out))["parts"]
            scene_parts = scene_parts + [sp for sp in old if sp["name"] not in names and os.path.exists(sp["stl"])]
        with open(out, "w") as fh:
            json.dump(dict(parts=scene_parts, views=views), fh)
        prev = os.path.join(EXP, "preview") if not args.no_export else os.path.join(TMP, "preview")
        os.makedirs(prev, exist_ok=True)
        subprocess.run(["node", os.path.join(ROOT, "tools/render/render.js"), out, os.path.join(prev, "yarncow"),
                        "1400", "1050"], check=True)
        for name, fp, fo in overhang_parts:
            sc = os.path.join(TMP, f"oh_{name}.json")
            with open(sc, "w") as fh:
                json.dump(dict(parts=[dict(stl=fp, color="#d9d9d9"), dict(stl=fo, color="#ff0000")],
                               views=[dict(name="a", dir=[1, -1, -0.6]), dict(name="b", dir=[-1, 1, -0.6])]), fh)
            subprocess.run(["node", os.path.join(ROOT, "tools/render/render.js"), sc,
                            os.path.join(TMP, f"oh_{name}"), "900", "700"], check=True)
    print("ALLE OK" if ok_all else "FEHLER vorhanden", f"({time.time()-t0:.1f}s)")


if __name__ == "__main__":
    main()
