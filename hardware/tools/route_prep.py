# Input for the router: everything on the main board that is not drawn by rule. The parts are on the back; the front is the GND plane, and it is what one sees
import json, math
import place as q, fixed as fx, design as d, layout as Y
from collections import defaultdict
from shapely.geometry import LineString, Point, Polygon, box
PARTS=[p for p in d.PARTS if p['on']=='main']; OX,OY,BW,BH=6.0,166.0,158.0,158.0; PLANE={'GND'}
CL={'VBUS':3,'5V0':3,'3V3':2,'3V3M':3,'GND':2,'MOT_A1':2,'MOT_A2':2,'MOT_B1':2,'MOT_B2':2,'VBACKUP':1,'3V3_PIL':1}
names=sorted({n for p in PARTS for n in p['pins'].values() if n}); nid={n:i for i,n in enumerate(names)}
K=[]                                                                     # things in the way: kind a b c d r mask tr vi clr net
def obj(kind,a,b,c,e,r,mask,tr,vi,clr,net=-1): K.append((kind,a-OX,b-OY,(c-OX) if kind!=1 else 0,(e-OY) if kind!=1 else 0,r,mask,int(tr),int(vi),clr,net))
at=d.M
def disc(c,r,mask,tr=1,vi=1,clr=0.): x,y=at(*c); obj(1,x,y,0,0,r,mask,tr,vi,clr)
for i in range(180):                                                     # the rim: nothing beyond 76.6 mm, there is a gold ring
    a,b=[at(82.6*math.cos(math.radians(2*k)),82.6*math.sin(math.radians(2*k))) for k in(i,i+1)]; obj(2,*a,*b,6.0,7,1,1,0)
disc((0,0),7.3,7); disc(Y.THIRD,7.3,7)                                   # bearings and their gold rings
disc(Y.CAGE,26.2,7)                                                      # the motor: only the windings and the two sensors
for sx in(-1,1):
    for y0,y1 in((54.8,72.6),(-72.6,-54.8)): a,b=at(sx*31.8-3.0,y1),at(sx*31.8+3.0,y0); obj(0,*a,*b,0,7,1,1,.2)      # the strap stands here
for p in Y.PIL[3:]: disc(p,3.6,7,clr=.25)
for g in(Y.poly(Y.ART['pieces']['main']['front']['gold']),):             # the gold letters on the front
    b=[k for k in g.geoms if k.bounds[1]>36 and abs(k.centroid.x)<20 and k.bounds[3]<58]
    for w in((36,45),(45,50),(50,58)):
        h=[k for k in b if w[0]<k.centroid.y<w[1]]
        if h: x0=min(k.bounds[0] for k in h); x1=max(k.bounds[2] for k in h); y0=min(k.bounds[1] for k in h); y1=max(k.bounds[3] for k in h); obj(0,*at(x0,y1),*at(x1,y0),0,4,1,1,.5)
for x,y in d.FID: disc((x,y),1.0,1,clr=.2)
pads=[]; units=[]; bynet=defaultdict(list); grp=defaultdict(list)
def pad(n,mask,s,cx,cy,md,smd,cl):
    k,a,b,c,e,r=s; pads.append((nid[n] if n else -1,mask,k,a-OX,b-OY,(c-OX) if k!=1 else 0,(e-OY) if k!=1 else 0,r,cx-OX,cy-OY,md,smd,cl)); return len(pads)-1
# the ends of the rule-drawn wires are where the router starts: a short piece outside the motor
C=at(*Y.CAGE)
OUTS=[]
def out(n,l,x,y,w):                                                      # x,y: end of the wire at the motor's edge; go on 0.9 mm outwards
    u=(x-C[0],y-C[1]); h=math.hypot(*u); e=(C[0]+u[0]/h*27.3,C[1]+u[1]/h*27.3); OUTS.append((n,l,x,y,*e,w)); s=(C[0]+u[0]/h*26.7,C[1]+u[1]/h*26.7); return pad(n,1<<l,(2,*s,*e,w/2),*e,w,0,1)
P=Y.COIL['phases']; LY={'F.Cu':2,'B.Cu':0}
for n,pt,l in(('MOT_A1',P['A']['track'][0],P['A']['layer']),('MOT_B1',P['B']['track'][0],P['B']['layer']),('MOT_A2',P['A']['lead_other_layer']['track'][-1],P['A']['lead_other_layer']['layer']),('MOT_B2',P['B']['lead_other_layer']['track'][-1],P['B']['lead_other_layer']['layer'])): bynet[n].append(out(n,LY[l],*at(*pt),.3))
for n,x,y in fx.ENDS:
    i=out(n,0,x,y,.25)
    if n=='GND': units.append((nid[n],1,2,0,[i],[]))
    else: bynet[n].append(i)
def shape(a):
    x,y,w,h,r=a['x'],a['y'],a['w'],a['h'],a['a']%180; md=min(w,h)
    if a['shape']==0 or abs(w-h)<1e-6 and a['shape']==2: return (1,x,y,0,0,w/2)
    if min(r,180-r)<.01 or abs(r-90)<.01:
        if abs(r-90)<.01: w,h=h,w
        if a['shape']==2: k=md/2; return (2,x-(w/2-k),y-(h/2-k),x+(w/2-k),y+(h/2-k),k)
        return (0,x-w/2,y-h/2,x+w/2,y+h/2,0)
    t=math.radians(r); L=max(w,h)/2-md/2; ux,uy=(math.cos(t),-math.sin(t)) if w>=h else (math.sin(t),math.cos(t)); return (2,x-ux*L,y-uy*L,x+ux*L,y+uy*L,md/2)
for p in PARTS:
    if p['kind']=='COIL' or p['kind']=='HALL' and (p['ref'],'1') in fx.DONE: continue
    for a in p['pads']:
        mask=7 if a['t']!='smd' else a['mask']; md=min(a['w'],a['h'])
        if a['t']=='npth': obj(1,a['x'],a['y'],0,0,max(a['drill'])/2,7,1,1,.3); continue
        n=p['pins'].get(a['n']); cl=3 if md>=.95 else 2 if md>=.45 else 1 if md>=.29 else 0
        if p['kind'] in('R','USB') and n not in('5V0','3V3','3V3M','VBUS'): cl=min(cl,1)
        i=pad(n,mask,shape(a),a['x'],a['y'],md,int(a['t']=='smd'),cl)
        if not n: continue
        if n in PLANE:
            if a['t']!='smd' or p['kind']=='S3' and a['n']=='41' : continue
            units.append((nid[n],1,CL[n],0 if p['kind'] in('IC','USB','S3') else 5,[i],[]))
        else: bynet[n].append(i)
crit={'USB_DP':-8,'USB_DM':-8,'VBUS':-6,'CC1':-7,'CC2':-7,'MOT_A1':-9,'MOT_A2':-9,'MOT_B1':-9,'MOT_B2':-9,'5V0':-3,'3V3M':-4,'3V3':20}
one=[]
for n in sorted(bynet):
    v=bynet[n]
    if len(v)<2: one.append(n); continue
    pts=[pads[i][8:10] for i in v]; L=max(a[0] for a in pts)-min(a[0] for a in pts)+max(a[1] for a in pts)-min(a[1] for a in pts)
    units.append((nid[n],0,CL.get(n,0),crit.get(n,10+L/10),v,[]))
with open('/tmp/route.in','w') as f:
    f.write(f'{BW} {BH} {len(names)}\n{len(K)}\n'); [f.write(' '.join(f'{x:g}' for x in k)+'\n') for k in K]
    f.write(f'{len(pads)}\n'); [f.write(' '.join(f'{x:.6g}' for x in k)+'\n') for k in pads]
    f.write(f'{len(units)}\n'); [f.write(f'{a} {b} {c} {e:g} {len(v)} '+' '.join(map(str,v))+f' {len(g)} '+' '.join(map(str,g))+'\n') for a,b,c,e,v,g in units]
    f.write(f"0\n{nid['CC1']} {nid['CC2']}\n0\n")
json.dump(dict(names=names,ox=OX,oy=OY,bus=[]),open('/tmp/route.json','w'))
if __name__=='__main__': print('things',len(K),'pads',len(pads),'units',len(units),'single',one)
