"""Horn entlang der Übergangskante Kopf/Horn vom Kopf trennen (Blender, bmesh).

Aufruf:  blender -b -P tools/blender/horn_trennen.py -- <Winkel°> <x,y,z Startpunkt auf dem Horn> <Ausgabe> <Ebenenversatz> [rechts|links]
         rechts = horn_rechts (y < 0, Standard), links = horn_links (y > 0)
Eingabe: <Arbeitsordner>/h0_v.bin, h0_f.bin  (Kopf aus der Vorlage vor dem Zerlegen, float64/int32)

Ablauf:
1. Flächen des Horns ab dem Startpunkt sammeln, ohne über Kanten mit mehr als <Winkel>° Knick zu gehen:
   Die Hornfläche endet so genau an der Übergangskante (Kehle) zu Fell und Ohr; kein Schnitt mit Ebenen.
2. Randschleifen: Wurzel (Übergang ins Fell) und Ohransatz unter dem Horn.
3. Ohransatz: Dreiecksfüllung (liegt verdeckt zwischen Horn und Ohr).
4. Wurzel: Ausgleichsebene durch die Kante, kurze Wände entlang der Ebenennormale bis zur Ebene durch
   den innersten Kantenpunkt, dort eine ebene Kappe (innenliegende Trennfläche = eine Ebene).
"""
import bpy, bmesh, sys, math, array, json, os
from mathutils import Vector, Matrix
D=os.environ.get("YARNCOW_BLENDER_DIR", "/tmp/yarncow_build/blender/")
args=sys.argv[sys.argv.index("--")+1:]
thr=float(args[0]); sg=-1 if (args[4] if len(args)>4 else 'rechts')=='rechts' else 1; seed=Vector(tuple(map(float,args[1].split(",")))); out=args[2]
va=array.array("d"); va.frombytes(open(D+"h0_v.bin","rb").read())
fa=array.array("i"); fa.frombytes(open(D+"h0_f.bin","rb").read())
V=[tuple(va[i:i+3]) for i in range(0,len(va),3)]; F=[tuple(fa[i:i+3]) for i in range(0,len(fa),3)]
bm=bmesh.new()
for v in V: bm.verts.new(v)
bm.verts.ensure_lookup_table()
for f in F: bm.faces.new([bm.verts[i] for i in f])
bm.faces.ensure_lookup_table(); bm.normal_update()
box=lambda c: c.x<50 and sg*c.y>28 and c.z>125
best=min((f for f in bm.faces if (f.calc_center_median()-seed).length<3), key=lambda f:(f.calc_center_median()-seed).length)
reg={best}; st=[best]
while st:
    f=st.pop()
    for e in f.edges:
        if len(e.link_faces)!=2 or e.calc_face_angle(0.0)>math.radians(thr): continue
        for g in e.link_faces:
            if g not in reg and box(g.calc_center_median()): reg.add(g); st.append(g)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in reg], context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
# Randschleifen ordnen
bnd=[e for e in bm.edges if e.is_boundary]
loops=[]; used=set()
for e0 in bnd:
    if e0 in used: continue
    loop=[e0.verts[0]]; used.add(e0); cur=e0.verts[1]
    while cur!=loop[0]:
        loop.append(cur)
        nx=[e for e in cur.link_edges if e.is_boundary and e not in used]
        if not nx: break
        used.add(nx[0]); cur=nx[0].other_vert(cur)
    loops.append(loop)
loops.sort(key=lambda L: -max(-sg*v.co.y for v in L))   # Wurzelschleife = am weitesten innen (zur Kopfmitte)
root=loops[0]; print("Schleifen",[len(L) for L in loops])
# kleine Schleifen (Ohransatz, Löcher): Dreiecksfüllung
for L in loops[1:]:
    es=[e for v in L for e in v.link_edges if e.is_boundary]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=list(set(es)))
# Wurzel: Ausgleichsebene, Wände entlang -n bis zur Ebene durch den innersten Punkt, ebene Kappe
P=[v.co.copy() for v in root]; c=sum(P,Vector())/len(P)
C=Matrix(((0,0,0),(0,0,0),(0,0,0)))
for q in P:
    d=q-c
    for i in range(3):
        for j in range(3): C[i][j]+=d[i]*d[j]
# kleinster Eigenvektor: inverse Iteration
Ci=(C+Matrix.Identity(3)*1e-6).inverted(); n=Vector((0,1,0))
for _ in range(50): n=(Ci@n).normalized()
# n zeigt vom Horn weg in den Kopf (zur Mitte y=0)
if sg*n.y>0: n=-n
def crossings(d):
    # Anzahl Selbstschnitte der entlang d projizierten Wurzelkante (Kappe muss ein einfaches Vieleck sein)
    e1=d.orthogonal().normalized(); e2=d.cross(e1); Q=[(q.dot(e1),q.dot(e2)) for q in P]; k=len(Q); cnt=0
    def cr(a,b,c_): return (b[0]-a[0])*(c_[1]-a[1])-(b[1]-a[1])*(c_[0]-a[0])
    for i in range(k):
        a,b=Q[i],Q[(i+1)%k]
        for j in range(i+2,k):
            if i==0 and j==k-1: continue
            c_,d_=Q[j],Q[(j+1)%k]
            if cr(a,b,c_)*cr(a,b,d_)<0 and cr(c_,d_,a)*cr(c_,d_,b)<0: cnt+=1
    return cnt
if os.environ.get("HORN_EINFACHE_KAPPE")=="1" and crossings(n)>0:
    # kleinste Abweichung von n, bei der die Kappe ein einfaches Vieleck ist (innenliegend, Außenform unberührt)
    t1=n.orthogonal().normalized(); t2=n.cross(t1); best=None
    for ang in range(1,31):
        for k_ in range(24):
            ph=math.radians(15*k_); d=(n*math.cos(math.radians(ang))+(t1*math.cos(ph)+t2*math.sin(ph))*math.sin(math.radians(ang))).normalized()
            if crossings(d)==0: best=d; break
        if best: break
    print("Kappe: Selbstschnitte", crossings(n), "-> Wandrichtung um", ang, "° geneigt"); n=best
dev=[(q-c).dot(n) for q in P]; dmax=max(dev); print("Normale",n,"Abweichung",min(dev),dmax)
base=c+n*(dmax+float(args[3]))
new=[]
for v in root:
    d=(base-v.co).dot(n); new.append(bm.verts.new(v.co+n*d))
k=len(root)
for i in range(k):
    a,b=root[i],root[(i+1)%k]; a2,b2=new[i],new[(i+1)%k]
    bm.faces.new([a,b,b2,a2])
cap=bm.faces.new(new)
bmesh.ops.triangulate(bm, faces=[cap]+[f for f in bm.faces if len(f.verts)==4])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bm.normal_update()
vol=bm.calc_volume(signed=True); print("Volumen",vol)
if vol<0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
bm.verts.ensure_lookup_table(); bm.verts.index_update()
ov=array.array("d",[x for v in bm.verts for x in v.co]); of=array.array("i",[v.index for f in bm.faces for v in f.verts])
open(D+out+"_v.bin","wb").write(ov.tobytes()); open(D+out+"_f.bin","wb").write(of.tobytes())
print("Teil",len(bm.verts),len(bm.faces), "Ebene Punkt",base,"n",n)
