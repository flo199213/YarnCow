"""Anschnittebene direkt aus einer Vorgabeskizze (zwei Ansichten mit grüner Linie) bestimmen (Blender).
Je Ansicht: orthografische Projektion des Horns (Seite: entlang q, Trennfläche: entlang n), Ähnlichkeits-
transformation (Maßstab, Drehung, Verschiebung) Modell->Bild über die Silhouette; die grüne Linie wird per
Ausgleichsgerade aus den grünen Pixeln bestimmt und ins Modell übertragen.
Trennflächenansicht -> Schnittgerade der Ebene mit der Trennfläche; Seitenansicht -> Neigung um diese Gerade.
Aufruf: blender -b -P horn_ebene_aus_bild.py -- <horn_prefix> <nx,ny,nz> <kappe x,y,z> <bild> <seite x0,x1> <kappe x0,x1> <aus.json> <prüfbild.png>"""
import bpy, sys, os, json, math, numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib, ref_lib as L
from scipy.optimize import minimize
a = sys.argv[sys.argv.index("--") + 1:]
bm = blib.load_bin(a[0]); n = np.array(list(map(float, a[1].split(",")))); n /= np.linalg.norm(n)
base = np.array(list(map(float, a[2].split(","))))
img = L.load_rgb(a[3]); horn, care, red, green = L.masks(img)
P = L.surface_points(bm, 0.3); hc = P.mean(0)
g0 = np.array([0, 0, -1.0]) - n * (-n[2]); g0 /= np.linalg.norm(g0); q = np.cross(n, g0); q /= np.linalg.norm(q); up = -g0
cap = np.abs((P - base) @ n) < 0.05
side = 1 if (hc - P[cap].mean(0)) @ q > 0 else -1


def frame(d):
    z = -d / np.linalg.norm(d); x = np.cross(z, up); x /= np.linalg.norm(x); y = np.cross(x, z)
    return x, y


def fit(d, x0, x1):
    X, Y = frame(d); u = np.c_[(P - hc) @ X, (P - hc) @ Y]          # mm, y nach oben
    hm = horn[:, x0:x1]; cm = care[:, x0:x1]; H, W = hm.shape
    ys, xs = np.nonzero(hm)
    s0 = (ys.max() - ys.min()) / (u[:, 1].max() - u[:, 1].min())
    t0 = [xs.mean(), ys.mean()]
    sub = u[np.random.default_rng(1).choice(len(u), 150000, replace=False)]
    def proj(p, uu):
        s, th, tx, ty = p; c, si = math.cos(th), math.sin(th)
        return np.c_[s * (c * uu[:, 0] - si * uu[:, 1]) + tx, -s * (si * uu[:, 0] + c * uu[:, 1]) + ty]
    Wt = np.where(cm, np.where(hm, 1.0, -1.0), 0.0)
    def cost(p, k=2):
        xy = np.round(proj(p, sub)).astype(int)
        m = (xy[:, 0] >= 0) & (xy[:, 0] < W) & (xy[:, 1] >= 0) & (xy[:, 1] < H)
        A = np.zeros((H, W), bool); A[xy[m, 1], xy[m, 0]] = True
        for _ in range(k):
            A |= np.roll(A, 1, 0) | np.roll(A, 1, 1)
        return -(Wt * A).sum() / hm.sum()
    best = None
    for th in np.radians(np.arange(-20, 21, 5)):
        p = [s0, th, t0[0] - s0 * (u[:, 0].mean()), t0[1] + s0 * (u[:, 1].mean())]
        r = minimize(cost, p, method="Powell", options=dict(maxiter=3000, xtol=1e-4))
        if best is None or r.fun < best.fun:
            best = r
    p = best.x
    xy = np.round(proj(p, u)).astype(int); m = (xy[:, 0] >= 0) & (xy[:, 0] < W) & (xy[:, 1] >= 0) & (xy[:, 1] < H)
    A = np.zeros((H, W), bool); A[xy[m, 1], xy[m, 0]] = True
    for _ in range(2):
        A |= np.roll(A, 1, 0) | np.roll(A, 1, 1) | np.roll(A, -1, 0) | np.roll(A, -1, 1)
    iou = (A & hm & cm).sum() / ((A | hm) & cm).sum()
    # grüne Linie: Ausgleichsgerade
    gy, gx = np.nonzero(green[:, x0:x1]); k_, d_ = np.polyfit(gx, gy, 1)
    def img2mm(xp, yp):
        s, th, tx, ty = p; c, si = math.cos(th), math.sin(th)
        vx, vy = (xp - tx) / s, -(yp - ty) / s
        return np.array([c * vx + si * vy, -si * vx + c * vy])
    print(f"Ansicht x{x0}-{x1}: IoU {iou:.3f}, Maßstab {p[0]:.2f} px/mm, Drehung {math.degrees(p[1]):.1f}°")
    return dict(X=X, Y=Y, p=p, A=A, k=k_, d=d_, img2mm=img2mm, proj=proj, x0=x0, x1=x1, W=W, H=H, gx=(gx.min(), gx.max()))


sx = list(map(int, a[4].split(","))); kx = list(map(int, a[5].split(",")))
S = fit(q * side, *sx); K = fit(n, *kx)
# Trennflächenansicht: zwei Punkte der Linie -> 3D auf der Kappenebene
pts = []
for xp in K["gx"]:
    m2 = K["img2mm"](xp, K["k"] * xp + K["d"]); P3 = hc + m2[0] * K["X"] + m2[1] * K["Y"]
    pts.append(P3 - n * ((P3 - base) @ n))                           # auf die Trennfläche
A3, B3 = pts; ld = (B3 - A3) / np.linalg.norm(B3 - A3)
# Seitenansicht: Linie in mm (Ebene durch hc senkrecht zur Blickrichtung)
s1 = S["img2mm"](S["gx"][0], S["k"] * S["gx"][0] + S["d"]); s2 = S["img2mm"](S["gx"][1], S["k"] * S["gx"][1] + S["d"])
Sd = (s2[0] - s1[0]) * S["X"] + (s2[1] - s1[1]) * S["Y"]; Sd /= np.linalg.norm(Sd)
g = np.cross(ld, Sd); g /= np.linalg.norm(g)                       # Ebene enthält beide Linienrichtungen
if g @ g0 < 0:
    g = -g
off = g @ A3                                                        # Lage aus der Trennflächenansicht
# Kontrolle Seitenansicht: Höhenabstand der Seitenlinie zur Ebenenspur (Mittelebene) an beiden Enden
errs = [((off - g @ (hc + sp[0] * S["X"])) / (g @ S["Y"]) - sp[1]) for sp in (s1, s2)]
print("Seitenlinie Abweichung an den Enden (mm):", [round(float(e), 2) for e in errs], "Winkel Linien", round(math.degrees(math.acos(abs(ld @ Sd))), 1))
off = off - float(np.mean(errs)) * (g @ S["Y"])                     # Höhe aus der Seitenansicht (dort liegt die Ebene auf Kante)
print("Blickrichtung Seite in der Ebene: Winkel", round(math.degrees(math.asin(abs(g @ np.cross(S["X"], S["Y"])))), 1), "°; Trennflächenansicht:", round(math.degrees(math.asin(abs(g @ np.cross(K["X"], K["Y"])))), 1), "°")
V = np.array([v.co[:] for v in bm.verts]); depth = V @ g - off
capv = np.abs((V - base) @ n) < 0.05
print(f"Ebene g {np.round(g, 4)}  max. Anschnitt {depth.max():.2f} mm, an der Trennfläche {depth[capv].max():.2f} mm")
json.dump(dict(g=list(g), off=float(off), n=list(n), seite=side, tmax=float(depth.max()), twurzel=float(depth[capv].max())), open(a[6], "w"))
# Prüfbild: Ebenenspur des Modells (rot) über dem Original
out = img.copy()
for V_ in (S, K):
    X, Y = V_["X"], V_["Y"]; dview = np.cross(X, Y)
    for xm in np.linspace(-60, 60, 2400):
        # Seite: Spur in der Mittelebene; Trennfläche: Spur auf der Kappenebene
        if V_ is S:
            ym = (off - g @ (hc + xm * X)) / (g @ Y)
        else:
            # Punkt auf Kappenebene: hc + xm X + ym Y + t n, mit n·(...)=n·base und g·(...)=off
            M = np.array([[g @ Y, g @ n], [n @ Y, n @ n]]); r = np.array([off - g @ (hc + xm * X), n @ base - n @ (hc + xm * X)])
            ym = np.linalg.solve(M, r)[0]
        xy = V_["proj"](V_["p"], np.array([[xm, ym]]))[0]
        xi, yi = int(round(xy[0])) + V_["x0"], int(round(xy[1]))
        if 0 <= yi < out.shape[0] and V_["x0"] <= xi < V_["x1"]:
            out[max(0, yi - 1):yi + 2, xi] = (255, 0, 0)
    ys, xs = np.nonzero(V_["A"] & ~horn[:, V_["x0"]:V_["x1"]] & care[:, V_["x0"]:V_["x1"]]); out[ys, xs + V_["x0"]] = (0, 0, 255)
L.save_rgb(out, a[7])
