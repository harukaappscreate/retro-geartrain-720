"""The gears that are really used. One source of truth for teeth. Teeth counts are Watch3D's calibre HA-01."""
import math, numpy as np
from gears import outline, machinable, TAU
from shapely.geometry import Polygon
from shapely import affinity
from shapely.ops import unary_union
OPEN=0.2                       # every pair sits this much further apart than the pitch circles say
M=0.9; MC=0.9375               # module: train and hour pair / cannon pair (same axle distance)
SLIM=0.20                      # every tooth flank this much thinner: room for a board edge that is off by the full 0.2 mm
RC=0.5                         # router radius: 1.0 mm cutter
P=dict(ha=1.15,hf=1.9); W=dict(ha=.5,hf=1.6)
def gears(rc=RC):
    g={}
    g['p10']=machinable(outline(10,M,75,slim=SLIM,**P),rc)      # rotor, third and minute pinion: the same piece
    g['p12']=machinable(outline(12,MC,36,slim=SLIM,ha=1.0,hf=1.9),rc)
    g['w75']=machinable(outline(75,M,10,slim=SLIM,**W),rc)
    g['w80']=machinable(outline(80,M,10,slim=SLIM,**W),rc)
    g['w36']=machinable(outline(36,MC,12,slim=SLIM,ha=.5,hf=1.85),rc)
    g['w40']=machinable(outline(40,M,10,slim=SLIM,**W),rc)
    return g
DIST={'RT':(10+75)/2*M+OPEN,'TC':(10+80)/2*M+OPEN,'CM':(12+36)/2*MC+OPEN,'MH':(10+40)/2*M+OPEN}
MESH=[('RT','rotor pinion 10 > third wheel 75','p10',10,'w75',75),('TC','third pinion 10 > centre wheel 80','p10',10,'w80',80),('CM','cannon pinion 12 > minute wheel 36','p12',12,'w36',36),('MH','minute pinion 10 > hour wheel 40','p10',10,'w40',40)]

# ---- the little window: three planets roll round teeth cut into the dial board itself
ZR=48; ZP=16; MP=0.95; RP=ZP*MP/2; RR=ZR*MP/2; ORBIT=RR-RP
def planet(rc=RC): return machinable(outline(ZP,MP,ZP,slim=.12,ha=.8,hf=1.3,tip=.5),rc)
def ring_hole(rc=RC,clear=.68):
    """hole in the dial = everything a planet sweeps while it rolls round inside, plus clearance. One tooth, copied 48 times."""
    p=planet(rc); parts=[]
    for t in np.linspace(-.16,.16,97):               # carrier angle near one tooth space
        q=affinity.rotate(p,math.degrees(t-t*ZR/ZP),origin=(0,0)); parts.append(affinity.translate(q,0,0).buffer(0) if 0 else affinity.translate(q,ORBIT*math.cos(t),ORBIT*math.sin(t)))
    u=unary_union(parts).buffer(clear,quad_segs=6)
    s=TAU/ZR; wedge=Polygon([(0,0),(60*math.cos(s/2+1e-6),-60*math.sin(s/2+1e-6)),(60,0),(60*math.cos(s/2+1e-6),60*math.sin(s/2+1e-6))])
    one=u.intersection(wedge); core=Polygon([((RR-1.2)*math.cos(a),(RR-1.2)*math.sin(a)) for a in np.linspace(0,TAU,193)[:-1]])
    h=unary_union([affinity.rotate(one,360/ZR*i,origin=(0,0)) for i in range(ZR)]+[core]).buffer(.01).buffer(-.01)
    return h.buffer(-rc,quad_segs=8).buffer(rc,quad_segs=8).simplify(.004)
