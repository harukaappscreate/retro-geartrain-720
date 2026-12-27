# Puts the parts where KiCad has them behind the standing clock and looks for things that touch: strap, screws, crown, a USB plug
# The wheels, the hands and the cage are checked by ../shape/collide.py (all parts are on the back, no wheel comes near them)
import sys, math, itertools, numpy as np, trimesh, pcbnew
import design as d, place, layout as Y
from shapely.geometry import Point, Polygon, box
from shapely import affinity
sys.path.insert(0,'../shape')
from hw import PIECES, HW, frame
T=1.6; b=pcbnew.LoadBoard('../'+d.NAME+'.kicad_pcb'); mm=pcbnew.ToMM; F={f.GetReference():f for f in b.GetFootprints()}
def pris(q,z0,z1): m=trimesh.util.concatenate([trimesh.creation.extrude_polygon(k,z1-z0) for k in getattr(q,'geoms',[q])]); m.apply_translation((0,0,z0)); return m
S={}
for n in PIECES:
    if n.startswith(('rail','slat','crown')): p=PIECES[n]; m=pris(p['poly'],p['z0'],p['z0']+T); m.apply_transform(frame(p['o'],p['a'],p['b'])); S[n]=m
S['main']=pris(PIECES['main']['poly'],-T,0)
for x in HW:
    if x['z0']<-T-.01: S[x['name']]=pris(x['poly'],x['z0'],min(x['z1'],-T-.001) if x['name'].startswith('b') else x['z1'])
BACK={}; back=lambda q,h,h0=0: pris(q,-T-h,-T-h0-.02)                     # h = how far it stands out behind the board
HI=dict(R=.55,C=.9,IC=1.45,HALL=1.12,F=.9,DP=1.1,TACT=2.0,S3=3.2,SCAP=5.05); uvp=lambda g: affinity.affine_transform(g,[1,0,0,-1,-85,245])
for p in d.PARTS:
    if p['on']!='main' or p['side']!='B' or p['kind'] in('TP',): continue
    f=F[p['ref']]; x,y=place.uv(mm(f.GetPosition().x)-20,mm(f.GetPosition().y)-20); assert math.dist((x,y),p['xy'])<.01,p['ref']
    if p['kind'] in HI: BACK[p['ref']]=back(uvp(p['court']).buffer(-.2),HI[p['kind']])
    elif p['ref'].startswith('J'):
        BACK[p['ref']]=back(box(x-4.47,y-1.58,x+4.47,y+1.58),7.46); BACK['plug (12.35 x 6.5 x 35 mm)']=back(box(x-6.2,y-3.25,x+6.2,y+3.25),7.46+35-6.2,7.5)
    elif p['kind']=='ENC':
        q=np.mean([place.uv(mm(a.GetPosition().x)-20,mm(a.GetPosition().y)-20) for a in f.Pads() if a.GetNumber()=='C'],0); X=q[0]                       # shaft along +x, 10.0 mm behind the face of the board
        BACK['crown body']=pris(box(X-3.6,q[1]-6.25,X+2.4,q[1]+6.25),-T-16.7,-T-3.3); BACK['crown pins']=pris(box(X-3.9,q[1]-6.6,X+.5,q[1]+6.6),-T-3.3,-T-.02)
        for r,x0,x1 in((3.5,2.4,7.4),(2.98,7.4,9.0)): c=trimesh.creation.cylinder(r,x1-x0,sections=40); c.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2,(0,1,0))); c.apply_translation((X+(x0+x1)/2,q[1],-T-10)); BACK[f'crown shaft {r}']=c
p=PIECES['crown1']; h=p['poly'].interiors[0]; e=np.array(Polygon(h).centroid.coords[0]); u=-e/np.hypot(*e); w=np.array([-u[1],u[0]])
D=Point(0,0).buffer(2.98,48).intersection(Polygon([tuple(u*1.48+w*9),tuple(u*1.48-w*9),tuple(-u*9-w*9),tuple(-u*9+w*9)]))        # the end of the shaft: 6.0 mm round, 4.5 mm over the flat
fr=frame(p['o'],p['a'],p['b']); ax=fr[:3,2]; m=pris(D,0,5.0); m.apply_transform(fr); m.apply_translation([X+9.0-m.bounds[0][0],0,0]); BACK['crown shaft D']=m
S.update(BACK); bad=0
for a,c in itertools.combinations(S,2):
    if a not in BACK and c not in BACK: continue
    if a.startswith('crown ') and c.startswith('crown '): continue
    A,C=S[a],S[c]
    if (A.bounds[0]>C.bounds[1]).any() or (C.bounds[0]>A.bounds[1]).any(): continue
    v=trimesh.boolean.intersection([A,C],engine='manifold').volume
    if v>.02: bad+=1; print('HIT',a,'|',c,round(v,2),'mm3')
hs=[S[f'crown{i}'] for i in(1,2,3)]; sh=S['crown shaft D']; z=[(m.bounds[0]+m.bounds[1])/2 for m in hs]; X=[(m.bounds[0][0],m.bounds[1][0]) for m in hs]
print('crown: its three plates at x %.1f to %.1f, centre height %.2f; the shaft ends at %.1f, centre %.2f'%(min(a for a,_ in X),max(a for _,a in X),z[0][2],sh.bounds[1][0],(sh.bounds[0][2]+sh.bounds[1][2])/2))
in_=min(sh.bounds[1][0],max(a for _,a in X))-max(sh.bounds[1][0]-5.0,min(a for a,_ in X)); print('the D-shaped 5 mm of the shaft are %.1f mm deep in the crown (4.8 mm thick)'%in_); bad+=in_<3.2 or abs(z[0][2]-(sh.bounds[0][2]+sh.bounds[1][2])/2)>.05
print('solids',len(S),'parts',len(BACK),'touching',bad); raise SystemExit(bad>0)
