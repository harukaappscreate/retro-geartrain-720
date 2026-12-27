"""How much air is there? Least gap along the axles between things that sweep over each other, and least sideways gap at the same height."""
import itertools, random
from collide import *
AXL={}
for n,p in PIECES.items():
    if not n.startswith(('rail','slat','crown')): AXL[n]=p.get('axle')
for x in HW: AXL[x['name']]=x['axle']
grp=lambda a: {'H':'C','HH':'C','MH':'C','P0':'R','P1':'R','P2':'R'}.get(a,a)
MESHED={frozenset(k) for k in(('pR1','w75'),('pR2','w75'),('pT1','w80'),('pT2','w80'),('pC1','w36'),('pC2','w36'),('pM1','w40'),('pM2','w40'),('planet1','dial'),('planet2','dial'),('planet3','dial'))}
ctr=dict(C=C,T=TT,R=R,M=Mx)
def swept(n,q):
    g=grp(AXL[n]) 
    if g is None: return q
    c=ctr[g]; d=[math.hypot(a-c[0],b-c[1]) for k in(q.geoms if hasattr(q,'geoms') else [q]) for a,b in k.exterior.coords]
    lo=0 if q.contains(Point(c)) else Point(c).distance(q); lo=min(lo,min(d)); return circ(max(d),c,64).difference(circ(max(lo-.01,0),c,64)) if lo>.02 else circ(max(d),c,64)
def pairs(I): 
    for (a,p,a0,a1),(b,q,b0,b1) in itertools.combinations(I,2):
        A_,B_=AXL[a],AXL[b]
        if A_ is None and B_ is None: continue
        if A_==B_ and A_ is not None: continue                       # turn together
        if own(a,b): continue
        if ('bearing' in(MATS.get(a),MATS.get(b))) and grp(A_)==grp(B_): continue
        yield a,p,a0,a1,b,q,b0,b1
MATS={x['name']:x['mat'] for x in HW}
HOME={}                                                          # which axle a thing sits round, turning or not
for x in HW:
    c=x['poly'].centroid
    for k,v in ctr.items():
        if math.hypot(c.x-v[0],c.y-v[1])<.05: HOME[x['name']]=k
for n,a in AXL.items():
    if a: HOME[n]=grp(a)
HOME['tbridge']='R'
own=lambda a,b: HOME.get(a) is not None and HOME.get(a)==HOME.get(b) and (a in PIECES)+(b in PIECES)<2 or (HOME.get(a)==HOME.get(b)=='R' and ('planet' in a+b))
I=items(0); SW={n:swept(n,q) for n,q,_,_ in I}; Z=[]
for a,p,a0,a1,b,q,b0,b1 in pairs(I):
    gap=max(a0,b0)-min(a1,b1)
    if gap<=0 or gap>3: continue
    if grp(AXL[a])==grp(AXL[b]) and AXL[a] and AXL[b]: 
        pass
    if SW[a].intersection(SW[b]).area>.5: Z.append((round(gap,2),a,b))
Z.sort(); print('along the axles:',[z for z in Z if z[0]<1.45][:14])
random.seed(5); S={}
for t in [0]+[random.uniform(0,43200) for _ in range(25)]:
    for a,p,a0,a1,b,q,b0,b1 in pairs(items(t)):
        if min(a1,b1)-max(a0,b0)<=.02 or frozenset((a,b)) in MESHED: continue
        d=p.distance(q); k=(a,b); S[k]=min(S.get(k,9),d)
print('sideways:',sorted((round(v,2),)+k for k,v in S.items() if v<1.2)[:16])
