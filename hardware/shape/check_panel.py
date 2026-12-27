"""Read ../data/panel.dxf back and ask: can a 1.0 mm cutter make it, is everything one piece, does it match geometry.json?"""
import ezdxf, json, math, sys, os
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from shapely import affinity
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data',''); d=ezdxf.readfile(D+'panel.dxf'); ms=d.modelspace()
E=[Polygon([(p[0],p[1]) for p in e.get_points()]) for e in ms.query('LWPOLYLINE[layer=="EDGE"]')]; E.sort(key=lambda q:-q.area); out,voids=E[0],E[1:]
dr=[(e.dxf.center.x,e.dxf.center.y,2*e.dxf.radius) for e in ms.query('CIRCLE[layer=="DRILL"]')]; bites=[(e.dxf.center.x,e.dxf.center.y,2*e.dxf.radius) for e in ms.query('CIRCLE[layer=="BITES"]')]
board=out
for v in voids: board=board.difference(v)
print('outline',[round(v,1) for v in out.bounds],'voids',len(voids),'one piece',board.geom_type=='Polygon','drills',{round(k,2):sum(abs(x[2]-k)<.01 for x in dr) for k in sorted({round(x[2],2) for x in dr})},'bites',len(bites))
BR=unary_union([Polygon([(p[0],p[1]) for p in e.get_points()]) for e in ms.query('LWPOLYLINE[layer=="BRIDGE"]')]).buffer(.6)
for dia in(1.0,1.2):
    blobs=[]
    for v in voids:
        l=v.difference(v.buffer(-dia/2,quad_segs=12).buffer(dia/2+.004,quad_segs=12)); blobs+= [g for g in(l.geoms if hasattr(l,'geoms') else [l]) if g.area>.004]
    away=[g for g in blobs if not g.intersects(BR)]
    print(f'cutter {dia} mm: corners left round at the bridges',len(blobs)-len(away),'(largest',round(max([g.area for g in blobs if g.intersects(BR)] or [0]),3),'mm2), anywhere else',len(away),[(round(g.area,3),[round(k,1) for k in g.centroid.coords[0]]) for g in sorted(away,key=lambda g:-g.area)[:5]])
G=json.load(open(D+'geometry.json')); J=json.load(open(D+'panel.json')); worst=0
pieces=[Polygon([(p[0],p[1]) for p in e.get_points()]) for e in ms.query('LWPOLYLINE[layer=="PIECES"]')]
for (n,pl) in J['place'].items():
    s=G['jig'] if n=='jig' else G['pieces'][n]; q=affinity.translate(affinity.rotate(Polygon(s['outline']),pl['rotate_deg'],origin=(0,0)),pl['dx'],pl['dy']); m=min(pieces,key=lambda k:k.symmetric_difference(q).area if k.distance(q.centroid)<40 else 1e9); worst=max(worst,m.hausdorff_distance(q))
print('pieces',len(pieces),'largest difference to geometry.json',round(worst,4),'mm')
print('distance between pieces, least',round(min(a.distance(b) for i,a in enumerate(pieces) for b in pieces[:i] if a.distance(b)>0 or not(a.contains(b) or b.contains(a))),2),'mm; least to the panel edge',round(min(out.exterior.distance(p) for p in pieces),2))
