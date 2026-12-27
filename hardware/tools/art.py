# Gold and print, from ../data/art.json, moved to the panel. Gold = copper with an open mask. The pattern of the main board is cut into the GND plane
import math, numpy as np
import layout as Y, design as d, fixed as fx, place as q
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely import affinity
A=Y.ART['pieces']; G_={'F':[],'B':[]}; S_={'F':[],'B':[]}; U_={'F':[],'B':[]}      # gold, silkscreen, copper under the mask
for n in Y.NAMES:
    for sd,k in(('front','F'),('back','B')):
        a=A.get(n,{}).get(sd,{})
        for t,o in(('gold',G_),('silk',S_),('cu',U_)):
            if t not in a: continue
            g=Y.poly(a[t])
            if n in('main','dial'): g=g.difference(unary_union([Y.circ(4.1,p) for p in Y.PIL]))      # the rings of the pillars are pads
            if n=='main' and t=='gold':                                   # the ring round the motor opens where wires cross it
                w=unary_union([LineString([q.uv(x0,y0),q.uv(x1,y1)]).buffer(w_/2+.3) for _,l,x0,y0,x1,y1,w_ in fx.SEG if l==(2 if k=='F' else 0)]+[LineString(Y.COIL['phases'][c]['track']).buffer(.38) for c in 'AB' if (Y.COIL['phases'][c]['layer']=='F.Cu')==(k=='F')]); g=g.difference(w)
            o[k].append(Y.put(n,g))
for o in(G_,S_,U_):
    for k in 'FB': o[k]=unary_union(o[k])
S_['F']=S_['F'].difference(G_['F'].buffer(.12)); S_['B']=S_['B'].difference(G_['B'].buffer(.12))
# ---- text, from the outlines of DejaVu Sans Bold
from matplotlib.textpath import TextPath; from matplotlib.font_manager import FontProperties
SAN=FontProperties(family='DejaVu Sans',weight='bold')
def text(s,h):                                                         # h = height of a capital; centred on 0,0; y up
    tp=TextPath((0,0),s,size=100,prop=SAN); g=Polygon()
    for r in sorted((Polygon(p).buffer(0) for p in tp.to_polygons() if len(p)>3),key=lambda p:-p.area): g=g.symmetric_difference(r)
    k=h/72.9; g=affinity.scale(g,k,k,origin=(0,0)); b=g.bounds; return affinity.translate(g,-(b[0]+b[2])/2,-h/2)
def onpanel(g,x,y,side='F',turn=0): return affinity.translate(affinity.rotate(affinity.scale(g,1 if side=='F' else -1,-1,origin=(0,0)),-turn,origin=(0,0)),x,y)
def rings(free,hit):                                                   # the grain of a watch plate: small circles, each made of two half rings so that the plane stays in one piece
    out=[]
    def half(c,r0,r1,a0,a1,m=9): t=np.radians(np.linspace(a0,a1,m)); return Polygon([(c[0]+r1*math.cos(a),c[1]+r1*math.sin(a)) for a in t]+[(c[0]+r0*math.cos(a),c[1]+r0*math.sin(a)) for a in t[::-1]])
    for j in range(-20,21):
        for i in range(-18,19):
            c=(i*4.6+(2.3 if j%2 else 0),j*3.98); p=Y.circ(2.05,c,12)
            if math.hypot(*c)<75 and free.contains(p) and not hit.intersects(p): out+=[half(c,1.0,1.65,-77,77),half(c,1.0,1.65,103,257)]
    return out
