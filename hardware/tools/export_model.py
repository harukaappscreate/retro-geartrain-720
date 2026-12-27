# The numbers for the 3D clock on the browser page: the shapes, where each piece lies on the panel, the bought parts, the electronics
import json, math, sys, ezdxf, pcbnew
import design as d, layout as Y, place
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
sys.path.insert(0,'../shape'); import hw
r=lambda c,k=2:[round(float(v),k) for p in c for v in p]
def shape(g,e=.02): g=g.simplify(e); return dict(e=r(list(g.exterior.coords)[:-1]),h=[r(list(h.coords)[:-1]) for h in g.interiors])
P={}
for n in Y.NAMES:
    p=Y.G['pieces'][n]; c,s,dx,dy=Y._rot(n); q=dict(**shape(Y.shape(n)),m=[round(c,6),round(s,6),round(dx,3),round(dy,3)])
    if 'origin' in p: q.update(o=[round(v,4) for v in p['origin']],a=p['x_axis'],b=p['y_axis'],z=p['z0'],x=p['axle'])
    P[n]=q
D_=ezdxf.readfile('../data/panel.dxf').modelspace(); outer=box(0,0,Y.W,Y.H); cuts=[Polygon([(p[0],p[1]) for p in e.get_points()]) for e in D_.query('LWPOLYLINE[layer=="EDGE"]')]; cuts=[c for c in cuts if c.area<9e4]
from shapely.affinity import affine_transform
flip=lambda g:affine_transform(g,[1,0,0,-1,0,Y.H]); pieces=unary_union([flip(Y.put(n,Polygon(Y.shape(n).exterior))).buffer(.01) for n in Y.NAMES]); scrap=outer.difference(unary_union(cuts)).difference(pieces).buffer(-.02).buffer(.02); scrap=[shape(g,.04) for g in scrap.geoms if g.area>.3]
cen=dict(C=hw.C,H=hw.C,MH=hw.C,HH=hw.C,T=hw.TT,R=hw.R,M=hw.Mx); H=[]
for x in hw.HW:
    q=x['poly']; c=cen.get(x['axle'],(q.centroid.x,q.centroid.y)); H.append(dict(n=x['name'],m=x['mat'],x=x['axle'],c=[round(float(v),3) for v in c],z=round(x['z0'],2),t=round(x['z1']-x['z0'],2),**shape(affine_transform(q,[1,0,0,1,-c[0],-c[1]]),.03)))
# electronics: kind, board, centre x y, size along its own axes, height, turn (deg, seen from the front). All stand on the back
HI=dict(R=.5,C=.85,IC=1.1,HALL=1.1,F=.8,DP=1.1,TACT=2.0); parts=[]; pads=[]
for p in d.PARTS:
    k=p['kind']; o=p['on']; x,y=p['xy']; org=(lambda a,b:(a-85.0,245.0-b)) if o=='main' else (lambda a,b:Y_dial(a,b))
    def Y_dial(a,b,c0=Y.at('dial',0,0)): return a-c0[0],c0[1]-b
    if k in HI:
        f=pcbnew.FootprintLoad(place.LIBP,p['fp'].split(':')[1]); q=[(place.T(g.GetStart0().x),place.T(g.GetStart0().y)) for g in f.GraphicalItems() if g.GetLayer()==pcbnew.F_Fab and hasattr(g,'GetStart0')]; w=max(a for a,_ in q)-min(a for a,_ in q); h=max(a for _,a in q)-min(a for _,a in q)
        parts.append([k,o,round(x,3),round(y,3),round(w,2),round(h,2),HI[k],p['rot']%360])
    if k in('COIL','PIL','TP'): continue
    for a in p['pads']:
        if a['t']=='smd' and a['mask']&1 and k!='S3': u,v=org(a['x'],a['y']); pads.append([o,round(u,2),round(v,2),round(a['w'],2),round(a['h'],2),round(a['a'],1)])
enc=[p for p in d.PARTS if p['kind']=='ENC'][0]; cx=sum(place.uv(a['x'],a['y'])[0] for a in enc['pads'] if a['n'] in('A','B','C'))/3
J=dict(T=1.6,panel=[Y.W,Y.H],lean=hw.LEAN,floor=hw.FLOOR,axles=dict(C=hw.C,T=[round(v,5) for v in hw.TT],R=hw.R,M=[round(v,5) for v in hw.Mx]),orbit=round(hw.ORBIT,3),zr=hw.ZR,zp=hw.ZP,pieces=P,scrap=scrap,hw=H,parts=parts,pads=pads,s3=[-24.0,37.0],usb=[22.0,22.0],cap=[-54.0,-4.0],enc=[round(cx,3),0.0])
s=json.dumps(J,separators=(',',':')); open(sys.argv[1],'w').write(s); print(len(s)//1024,'KB',len(P),'pieces',len(H),'bought',len(parts),'parts',len(pads),'pads',len(scrap),'scrap')
