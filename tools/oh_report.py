"""Listet Überhang-Cluster eines Teils in Montagekoordinaten. Aufruf: python3 tools/oh_report.py teil [teil...]"""
import sys, math, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import trimesh
import build
from cad.mesh import to_trimesh

names = sys.argv[1:]
parts = build.collect(names)
for name, p in parts.items():
    man = build.part_manifold(p, False)
    tm = to_trimesh(man)
    up = np.array(p["up"], float); up /= np.linalg.norm(up)
    n = tm.face_normals; c = tm.triangles_center
    h = c @ up; h -= (tm.vertices @ up).min()
    lim = -math.sin(math.radians(47.5))
    bad = (n @ up < lim) & (h > 0.3)
    bridge = bad & (n @ up < -0.9995)
    bad &= ~bridge
    print(f"== {name}: Überhang {tm.area_faces[bad].sum():.1f} mm², Brücken {tm.area_faces[bridge].sum():.1f} mm²")
    for label, mask in (("Überhang", bad), ("Brücke", bridge)):
      idx = np.where(mask)[0]
      if len(idx) == 0:
        continue
      print(f" -- {label}")
      adj = tm.face_adjacency
      sel = set(idx.tolist())
      import networkx as nx
      g = nx.Graph(); g.add_nodes_from(idx)
      for a, b in adj:
          if a in sel and b in sel:
              g.add_edge(a, b)
      cl = sorted(nx.connected_components(g), key=lambda s: -tm.area_faces[list(s)].sum())
      for s in cl[:12]:
          s = list(s)
          a = tm.area_faces[s].sum()
          cc = (c[s] * tm.area_faces[s, None]).sum(0) / a
          print(f"  {a:7.1f} mm²  bei x={cc[0]:6.1f} y={cc[1]:6.1f} z={cc[2]:6.1f}  (Höhe im Druck {h[s].mean():5.1f})  min n·up={(n[s]@up).min():.2f}")
