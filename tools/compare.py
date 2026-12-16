"""Bildabgleich: rendert die Baugruppe aus der Blickrichtung des Referenzfotos und stellt sie
dem Original gegenüber.  Voraussetzung: vorher `python3 build.py` (legt STLs + scene.json an).
Aufruf: python3 tools/compare.py [--dir x,y,z] [--zoom z] [--out docs/vergleich/vergleich.png]"""
import sys, os, json, argparse, subprocess
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = "/tmp/yarncow_build"
REF = os.path.join(ROOT, "docs", "referenz", "original_ausschnitt.jpg")

# Blickrichtung des Fotos: Kamera vorne links von der Kuh (Kuh blickt nach +X, links = +Y),
# leicht erhöht. Kalibriert an Maul (fast frontal) und sichtbarer linker Flanke.
FOTO_DIR = (0.95, 1.0, 0.32)

ap = argparse.ArgumentParser()
ap.add_argument("--dir", default=",".join(map(str, FOTO_DIR)))
ap.add_argument("--zoom", type=float, default=1.12)
ap.add_argument("--fov", type=float, default=22)
ap.add_argument("--out", default=os.path.join(ROOT, "docs", "vergleich", "vergleich.png"))
ap.add_argument("--extra", default="", help="weitere Ansichten name:x,y,z;...")
a = ap.parse_args()

scene = json.load(open(os.path.join(TMP, "scene.json")))
# Wollknäuel nur zur Anschauung (kein Bauteil): Innenraum Ø110 x 160
sys.path.insert(0, ROOT)
import trimesh
from cad.koerper import ZC
wf = os.path.join(TMP, "wolle_dummy2.stl")
if not os.path.exists(wf):
    ball = trimesh.creation.icosphere(5, 1.0)
    ball.apply_scale((80, 55, 55)); ball.apply_translation((-89.5, 0, ZC))
    ball.export(wf)
scene["parts"] = [p for p in scene["parts"] if p.get("name") != "wolle"] + [dict(stl=wf, color="#E9DFCB", name="wolle")]
views = [dict(name="foto", dir=[float(v) for v in a.dir.split(",")], zoom=a.zoom, light=[0.5, 1.0, 1.6])]
for e in [e for e in a.extra.split(";") if e]:
    n, d = e.split(":")
    views.append(dict(name=n, dir=[float(v) for v in d.split(",")], zoom=a.zoom, light=[0.5, 1.0, 1.6]))
scene["views"] = views
scene["fov"] = a.fov
sp = os.path.join(TMP, "scene_compare.json")
json.dump(scene, open(sp, "w"))
W, H = 980, 1068
subprocess.run(["node", os.path.join(ROOT, "tools/render/render.js"), sp, os.path.join(TMP, "cmp"), str(W), str(H)],
               check=True)

ref = Image.open(REF).convert("RGB")
ref = ref.resize((int(ref.width * H / ref.height), H))
mod = Image.open(os.path.join(TMP, "cmp_foto.png")).convert("RGB")
out = Image.new("RGB", (ref.width + mod.width + 20, H + 40), "white")
out.paste(ref, (0, 40)); out.paste(mod, (ref.width + 20, 40))
d = ImageDraw.Draw(out)
d.text((10, 10), "Original (Referenz)", fill="black")
d.text((ref.width + 30, 10), "Modell (gleiche Blickrichtung)", fill="black")
os.makedirs(os.path.dirname(a.out), exist_ok=True)
out.save(a.out)
print(a.out)
