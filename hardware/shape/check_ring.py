from spec_gears import *
import numpy as np
H=ring_hole(); p=planet(); r=[math.hypot(*c) for c in H.exterior.coords]; q=[math.hypot(*c) for c in p.exterior.coords]
print('ring hole r',round(min(r),2),round(max(r),2),'planet r',round(min(q),2),round(max(q),2),'orbit',ORBIT, H.geom_type,len(H.interiors))
def win(e,dx,n=9):
    """free turning of a planet at several carrier angles: rotate until it touches"""
    PP=p.buffer(e); HH=H.buffer(-e); best=9; big=0
    for t in np.linspace(0,TAU/ZR,n,endpoint=False):
        c=(ORBIT*math.cos(t)+dx,ORBIT*math.sin(t)); base=t-t*ZR/ZP
        def ok(d): return HH.contains(affinity.translate(affinity.rotate(PP,math.degrees(base+d),origin=(0,0)),*c))
        ds=np.linspace(-.25,.25,101); w=[d for d in ds if ok(d)]
        if not w: return -1,0
        best=min(best,(w[-1]-w[0])*RP); big=max(big,(w[-1]-w[0])*RP)
    return best,big
for e in(-.1,0,.1): print('size %+.1f'%e,[(d,tuple(round(x,2) for x in win(e,d))) for d in(-.45,-.3,0,.3,.45)])
# second method for the four pairs: overlap area of the full shapes over one tooth, at the middle of the free play
from mesh import Gear,run
G=gears(); MOD={'RT':M,'TC':M,'CM':MC,'MH':M}
for k,nm,pa,za,pb,zb in MESH:
    o=run(Gear(za,G[pa]),Gear(zb,G[pb]),DIST[k],n=24); bad=0; ed=[]
    for i in range(24):
        ph=TAU/za*i/24; A=affinity.rotate(G[pa],math.degrees(ph),origin=(0,0))
        def B(psi): return affinity.translate(affinity.rotate(G[pb],math.degrees(math.pi/1-math.pi/zb-ph*za/zb+psi),origin=(0,0)),DIST[k],0)
        bad+=A.intersection(B((o[i,0]+o[i,1])/2)).area>1e-6
        ed.append(A.intersection(B(o[i,1]+.03/(zb*MOD[k]/2))).area>1e-6 and A.intersection(B(o[i,1]-.03/(zb*MOD[k]/2))).area<1e-6)
    print(nm,'overlap at mid play:',bad,'of 24; touch point agrees within 0.03 mm:',sum(ed),'of 24')
