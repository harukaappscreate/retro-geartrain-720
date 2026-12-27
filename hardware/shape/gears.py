"""Watch-style (cycloidal) gears for a routed circuit board, plus a contact simulator.
Units mm. Tooth form: radial flank below the pitch circle, epicycloidal head above it.
machinable(): what is left after a router of radius rc has gone round the outline."""
import math, numpy as np
from shapely.geometry import Polygon, Point
from shapely import affinity
TAU=2*math.pi

def epi_head(rp, rg, half, ha, n=14):
    """points (r,theta) of an epicycloidal flank starting at angle +half on the pitch circle, bending inward"""
    pts=[]; k=(rp+rg)/rg
    for i in range(1,400):
        t=i*0.01*rg/rp*0.9+0
        x=(rp+rg)*math.cos(t)-rg*math.cos(k*t); y=(rp+rg)*math.sin(t)-rg*math.sin(k*t)
        r=math.hypot(x,y); th=math.atan2(y,x)
        pts.append((r,half-th))
        if r>=rp+ha or half-th<=0: break
    return pts

def outline(Z, m, mate, slim=0.0, ha=None, hf=None, tip=0.35, root_n=3):
    """slim = amount taken off EACH flank (mm), ha/hf in modules. rolling circle = half the mate's pitch radius."""
    rp=m*Z/2; rg=m*mate/4; half=(TAU/Z)/4 - slim/rp
    ha=(ha if ha is not None else 1.25)*m; hf=(hf if hf is not None else 1.5)*m
    head=epi_head(rp,rg,half,ha)
    # cut the point so the tip land stays >= tip mm
    H=[(rp,half)]
    for r,th in head:
        if th*r*2<tip: break
        H.append((r,th))
    rr=rp-hf; rf=rr
    tooth=[(rf,half)]+H
    P=[]
    for i in range(Z):
        a=TAU*i/Z
        for r,th in [(rf,-half)]+[(r,-th) for r,th in H]: P.append((r,a+th))
        for r,th in reversed(H): P.append((r,a+th))
        P.append((rf,a+half))
        g0=a+half; g1=a+TAU/Z-half
        for k in range(1,root_n+1): P.append((rf,g0+(g1-g0)*k/(root_n+1)))
    return Polygon([(r*math.cos(t),r*math.sin(t)) for r,t in P])

def machinable(p, rc=0.5):
    q=p.buffer(rc,quad_segs=8).buffer(-rc,quad_segs=8)      # inner corners get the cutter radius
    q=q.buffer(-0.1,quad_segs=4).buffer(0.1,quad_segs=4)     # tips lose their burr
    return q.simplify(0.004)
if __name__=='__main__':
    for (a,b) in ((10,75),(10,80),(12,36),(10,40)):
        for m in (1.0,):
            A=outline(a,m,b,slim=.12,ha=1.0,hf=1.75); B=outline(b,m,a,slim=.12,ha=1.25,hf=1.45)
            for P,Z in ((A,a),(B,b)):
                M=machinable(P); print(a,b,'Z',Z,'tip r',round(max(math.hypot(*c) for c in M.exterior.coords),2),'root r',round(min(math.hypot(*c) for c in M.exterior.coords),2),'filled by cutter',round((M.area-P.area)/Z,3),'mm2/tooth')
