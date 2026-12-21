"""Montageprüfung Ballast-Hinterbeine: Muttern M8 aus der Endlage nach unten herausziehen (entlang der Beinachse bzw.
senkrecht) und Huf von unten aufsetzen; meldet die größte Überschneidung mit Bein/Huf/Muttern.
Aufruf: python3 tools/montage_muttern.py <Ordner mit bein_3/4.stl, huf_3/4.stl aus tools/beine_alternativ.py>"""
import sys; import os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import trimesh, numpy as np, manifold3d as m3, cadquery as cq
from cad.koerper import *
VB=(sys.argv[1] if len(sys.argv)>1 else '/tmp/yarncow_build/beine_alternativ').rstrip('/')+'/'
def man(m): return m3.Manifold(m3.Mesh(np.asarray(m.vertices,np.float32),np.asarray(m.faces,np.uint32)))
def tm(sh,tol=0.01):
    v,f=sh.tessellate(tol,0.1); return man(trimesh.Trimesh([[p.x,p.y,p.z] for p in v],f))
for k,s in ((3,1),(4,-1)):
    top,d=leg_axis(LEG_X[1],s); ax=-d/np.linalg.norm(d)      # Achsrichtung nach oben
    L=man(trimesh.load(VB+f'bein_{k}.stl')); H=man(trimesh.load(VB+f'huf_{k}.stl'))
    nuts=[tm(mutter_m8(p,a)) for p,a in mutter_positionen(LEG_X[1],s)]
    for name,dirv in (("entlang Beinachse",ax),("senkrecht",np.array([0,0,1.0]))):
        worst=0; info=[]
        for j,n in enumerate(nuts[3:]):            # Lagen 2 und 3 ins Bein (Lage 1 kommt mit dem Huf / darunter)
            for t in np.arange(0,22,0.25):        # von der Endlage nach unten herausziehen
                v=(n.translate(tuple(-dirv*t))^L).volume()
                if v>worst: worst=v; info=(j+3,round(t,2))
        print(k,name,"Muttern ins Bein: max. Überschneidung",round(worst,3),"mm³",info)
    # Huf aufsetzen: alle 9 Muttern in Endlage, Huf von unten entlang der Achse bzw. senkrecht
    N=nuts[0]
    for n in nuts[1:]: N=N+n
    for name,dirv in (("entlang Beinachse",ax),("senkrecht",np.array([0,0,1.0]))):
        worst=0; at_=None
        for t in np.arange(0,12,0.25):
            Hm=H.translate(tuple(-dirv*t)); v=(Hm^N).volume()+(Hm^L).volume()
            if v>worst: worst=v; at_=round(t,2)
        print(k,name,"Huf aufsetzen: max. Überschneidung",round(worst,3),"mm³ bei",at_)
