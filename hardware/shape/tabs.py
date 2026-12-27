"""Bridges that hold the pieces in the panel. Ordinary pieces: 2.4 mm wide with a row of small holes. Gears: only the very tip of a tooth, 1 mm wide, no holes, cut with nippers."""
from parts import *
import json
from shapely.strtree import STRtree
J=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'nest.json'))) if 0 else json.load(open('nest.json'))
W_,H_=J['W'],math.ceil(J['H']); GAPR=1.6; RAIL=5.0
SRC=dict((n,p['poly']) for n,p in PIECES.items()); SRC['jig']=JIG
def onpanel(n,g): r,dx,dy=J['place'][n]; return affinity.translate(affinity.rotate(g,r,origin=(0,0)),dx,dy)
P_={n:onpanel(n,p) for n,p in SRC.items()}
GEAR={n:z for n,z in [('w75',75),('w80',80),('w36',36),('w40',40),('pR1',10),('pR2',10),('pT1',10),('pT2',10),('pM1',10),('pM2',10),('pC1',12),('pC2',12),('planet1',16),('planet2',16),('planet3',16)]}
TURNED={'w80':math.degrees(_p0['C']) if '_p0' in globals() else 0,'w40':0}
rect=box(0,0,W_,H_); free=rect.difference(unary_union([q.buffer(GAPR,join_style=1) for q in P_.values()])).difference(onpanel('dial',Point(R).buffer(27)))
fr=free.buffer(-1.3).buffer(1.3); fr=[f for f in(fr.geoms if fr.geom_type=='MultiPolygon' else [fr]) if f.area>14]
# a loose scrap inside a hole that holds nothing else simply drops out: no bridge
holes_=[Polygon(r) for q in P_.values() for r in q.interiors]; reps=[q.representative_point() for q in P_.values()]
fr=[f for f in fr if not any(h_.contains(f) and not any(h_.contains(k) for k in reps) for h_ in holes_)]
N=dict(P_)
for i,f in enumerate(sorted(fr,key=lambda f:-f.area)): N[f'frame{i}']=f
def keep(n):
    s=SRC.get(n)
    if s is None: return None
    b=s.bounds
    if n.startswith('slat'): k=unary_union([box(b[0]-2,-9.5,b[0]+4.5,9.5),box(b[2]-4.5,-9.5,b[2]+2,9.5)])
    elif n.startswith('rail'): k=unary_union([box(58,-9,76,3),box(-76,-9,-58,3)])
    elif n=='dial': k=unary_union([Point(R).buffer(27)]+[Point(p).buffer(4) for p in PIL])
    elif n=='main': k=unary_union([box(s_*31.8-4,y-9,s_*31.8+4,y+9) for s_ in(-1,1) for y in TABY]+[Point(p).buffer(4) for p in PIL])
    elif n in('minute','hour'): k=box(-9,b[3]-14,9,b[3]+2)
    elif n=='spider': k=Polygon([pol(12,75),pol(30,75),pol(30,105),pol(12,105)])
    else: return None
    return onpanel(n,k)
KP={n:keep(n) for n in N}; names=list(N); cand=[]
def add(a,b,p,q,w):
    c=LineString([p,q]); br=LineString([p,q]).buffer(w/2,cap_style=2)
    if c.length<.4 or c.length>3.6: return
    for o in names:
        if o in(a,b): continue
        if N[o].distance(p)<4 and N[o].intersects(br): return
    cand.append((a,b,round(c.length,2),p,q,br))
tree=STRtree([N[n] for n in names])
for i,a in enumerate(names):
    for b in names[:i]:
        A_,B_=N[a],N[b]
        if a.startswith('frame') and b.startswith('frame') or A_.distance(B_)>3.4: continue
        inside=lambda x,y: x in SRC and any(Polygon(r).contains(N[y].representative_point()) for r in N[x].interiors)
        ia,ib=inside(a,b),inside(b,a)              # one lies in a window of the other: the window edge is an ordinary edge
        if a in GEAR and b in GEAR and not(ia or ib): continue
        big=a if ia else b if ib else None; g=None
        for k_ in(a,b):
            if k_ in GEAR and k_!=big: g=k_
        if g:
            o=b if g==a else a; r,dx,dy=J['place'][g]; c=np.array([dx,dy]); s=SRC[g]; Z=GEAR[g]
            rad=np.array([math.hypot(*k) for k in s.exterior.coords]); th=np.array([math.atan2(k[1],k[0]) for k in s.exterior.coords]); tip=rad>rad.max()-.12
            ph=np.angle(np.exp(1j*th[tip]*Z).mean())/Z; ro=rad.max()
            for k in range(Z):
                an=ph+TAU*k/Z+math.radians(r); u=np.array([math.cos(an),math.sin(an)]); p=Point(c+u*(ro-.05)); far=LineString([c+u*(ro+.3),c+u*(ro+3.6)]).intersection(N[o])
                if far.is_empty: continue
                q=min((Point(k_) for k_ in (far.coords if far.geom_type=='LineString' else [z for l in far.geoms for z in l.coords])),key=lambda z:z.distance(p))
                if KP[o] is not None and KP[o].contains(q): continue
                add(g,o,p,q,1.0)
            continue
        step=1.5; pts=[]
        for L_ in([A_.exterior] if a not in GEAR else [])+[r for r in A_.interiors if r.length>60]:
            for k in range(int(L_.length/step)):
                p=L_.interpolate(k*step); d_=B_.distance(p)
                if d_>3.4: continue
                q=B_.boundary.interpolate(B_.boundary.project(p))
                if any(z is not None and (z.contains(p) or z.contains(q)) for z in(KP[a],KP[b])): continue
                add(a,b,p,q,2.4)
deg={n:0 for n in N}; comp={n:n for n in N}
def rt(n):
    while comp[n]!=n: n=comp[n]
    return n
TAB=[]
far=lambda p,n,m: all(t[3].distance(p)>m for t in TAB if n in t[:2])
def take(t): TAB.append(t); a,b=t[:2]; deg[a]+=1; deg[b]+=1; comp[rt(a)]=rt(b)
cand.sort(key=lambda t:(t[2]+(0 if t[0] in GEAR or not(t[0].startswith('frame') or t[1].startswith('frame')) else -.5)))
for t in cand:
    if rt(t[0])!=rt(t[1]): take(t)
WANT=lambda n: 5 if n in('dial','main','railL','railR') else 4 if n in('w75','w80') else 4 if n.startswith('slat') else 3 if n in('w36','w40','rotor','tbridge','minute','spider') or n.startswith(('planet','crown')) else 2
def spread(t,n):
    c=N[n].centroid; return math.atan2(t[3].y-c.y,t[3].x-c.x)
for n in P_:
    while deg[n]<WANT(n):
        have=[spread(t,n) for t in TAB if n in t[:2]]; best=None
        for t in cand:
            if n not in t[:2] or t in TAB: continue
            a=spread(t,n); s=min([abs((a-h+math.pi)%(2*math.pi)-math.pi) for h in have] or [9]); 
            if not far(t[3],n,3.0): continue
            sc=s-.02*t[2]-(.25 if (t[0] if t[1]==n else t[1]) in GEAR else 0)
            if best is None or sc>best[0]: best=(sc,t)
        if best is None: break
        take(best[1])
if __name__=='__main__':
    print('panel',W_,'x',H_,'bridges',len(TAB),'groups',len({rt(n) for n in N}),'short of bridges',[ (n,deg[n],WANT(n)) for n in P_ if deg[n]<WANT(n)],'least',min(deg[n] for n in P_))
