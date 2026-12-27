"""Do two routed gears turn together? Pure geometry, driver A -> driven B.
For every driver angle: how far can B move each way before it touches (the free play), where does it touch, and how much torque gets through with friction."""
import math, numpy as np
from gears import outline, machinable, TAU
from shapely.geometry import Polygon
from shapely import affinity

def dense(p, step=0.02):
    e=p.exterior; n=int(e.length/step); return np.array([e.interpolate(i/n,normalized=True).coords[0] for i in range(n)])

class Gear:
    """profile as gap half-width angle g(r); cut shape = nominal shape grown by e (mm per side) after the router"""
    def __init__(s,Z,poly,e=0.0):
        s.Z=Z; s.pitch=TAU/Z
        p=poly.buffer(e,join_style=1,quad_segs=6) if e else poly
        s.poly=p
        # one tooth is enough: cut a sector around tooth 0
        c=np.array(p.exterior.coords); r=np.hypot(*c.T); s.ra=r.max(); s.rr=r.min()
        wedge=Polygon([(0,0)]+[(60*math.cos(t),60*math.sin(t)) for t in np.linspace(-s.pitch/2,s.pitch/2,9)])
        one=p.intersection(wedge); 
        if one.geom_type!='Polygon': one=max(one.geoms,key=lambda g:g.area)
        q=dense(one,0.02); rr=np.hypot(*q.T); th=np.arctan2(q[:,1],q[:,0]); keep=(rr>s.rr-1e-3)&(np.abs(th)<s.pitch/2-1e-4)&(rr>s.ra*0.3)
        s.pts_r=rr[keep]; s.pts_t=th[keep]
        # half tooth angle as a function of radius
        s.R=np.linspace(s.rr,s.ra,400); h=np.zeros(400)
        idx=np.clip(np.round((s.pts_r-s.rr)/(s.ra-s.rr)*399).astype(int),0,399)
        for i,t in zip(idx,np.abs(s.pts_t)): h[i]=max(h[i],t)
        good=h>0; h=np.interp(s.R,s.R[good],h[good]); s.h=np.minimum(h,s.pitch/2); s.h[0]=s.pitch/2
    def gap(s,r):
        return np.where(r<=s.rr,0.0-(s.rr-r)*10,np.where(r>=s.ra,9.9,s.pitch/2-np.interp(r,s.R,s.h)))

def run(A,B,a,n=60,mu=0.3):
    """returns arrays over one driver pitch: lo, hi (allowed rotation of B, rad, driving direction = A ccw so B cw => contact at hi/lo), efficiency"""
    out=[]
    k=np.arange(-3,4)
    for i in range(n):
        ph=A.pitch*i/n
        t=(A.pts_t[None,:]+ph+k[:,None]*A.pitch).ravel(); r=np.tile(A.pts_r,len(k))
        x=r*np.cos(t); y=r*np.sin(t)
        X=x-a; Y=y; rb=np.hypot(X,Y); m=rb<B.ra
        X,Y,rb,x_,y_=X[m],Y[m],rb[m],x[m],y[m]
        if not len(X): out.append((-9,9,0,0)); continue
        # B nominal: tooth 0 of A at angle 0 faces a gap of B at angle pi. B turns -ph*Za/Zb
        base=math.pi-ph*A.Z/B.Z
        th=np.arctan2(Y,X); d=(th-base+B.pitch/2)%B.pitch-B.pitch/2
        g=B.gap(rb)
        hi_=g+d      # B may turn + until its lower wall reaches the point: wall at -g  -> psi<=d+g
        lo_=d-g      # and - until the upper wall does
        j=np.argmin(hi_); l=np.argmax(lo_)
        # A drives ccw => pushes B cw (negative). touching wall is at +side: B's position psi=min(hi_)
        def eff(j,sgn):
            Px,Py=x_[j],y_[j]; rbj=rb[j]; dr=0.05
            g1=B.gap(np.array([min(rbj+dr,B.ra-1e-3)]))[0]; g0=B.gap(np.array([max(rbj-dr,B.rr+1e-3)]))[0]
            rr1=min(rbj+dr,B.ra-1e-3); rr0=max(rbj-dr,B.rr+1e-3)
            slope=(g1-g0)*rbj/(max(rr1-rr0,1e-6))      # tangential move of the wall per radial move
            slope=max(min(slope,3),-3)
            er=np.array([Px-a,Py])/rbj; et=np.array([-er[1],er[0]])
            # push wall in -et (sgn=-1). wall at theta=-g(r): normal into material
            nrm=np.array([er*(-slope)*1.0 - et])[0]; nrm/=np.linalg.norm(nrm)
            tdir=np.array([-nrm[1],nrm[0]])
            wa=1.0; wb=-A.Z/B.Z
            va=np.array([-Py,Px])*wa; vb=np.array([-Py,Px-a])*wb; vs=float(np.dot(va-vb,tdir))
            F=nrm+mu*np.sign(vs)*tdir     # force on B
            tb=(Px-a)*F[1]-Py*F[0]; ta=-(Px*F[1]-Py*F[0])
            return (tb*wb)/(-(ta*wa)) if abs(ta)>1e-9 else 0
        out.append((lo_[l],hi_[j],eff(j,1),rb[j]))
    return np.array(out)

PAIRS=[('rotor pinion -> third wheel',10,75),('third pinion -> centre wheel',10,80),('cannon pinion -> minute wheel',12,36),('minute pinion -> hour wheel',10,40)]
def pair(za,zb,m=1.0,rc=0.5,slim=.12,**k):
    pa=dict(ha=1.0,hf=1.75); pb=dict(ha=1.25,hf=1.45); pa.update(k.get('a',{})); pb.update(k.get('b',{}))
    A=machinable(outline(za,m,zb,slim=slim,**pa),rc); B=machinable(outline(zb,m,za,slim=slim,**pb),rc); return A,B
if __name__=='__main__':
    for nm,za,zb in PAIRS:
        for slim in (.10,.15,.20):
            A,B=pair(za,zb,slim=slim); a=(za+zb)/2
            for e,da in ((0,0),(.1,-.3),(.1,.0),(-.1,.3),(-.1,0),(0,.4),(0,-.4)):
                o=run(Gear(za,A,e),Gear(zb,B,e),a+da); w=(o[:,1]-o[:,0])*zb/2; te=o[:,1]*zb/2
                print(f'{nm:32s} slim {slim} size {e:+.1f} dist {da:+.1f}  play {w.min():+.3f}..{w.max():.3f} mm  ripple {te.max()-te.min():.3f} mm  torque through min {o[:,2].min():.2f} mean {o[:,2].mean():.2f}')
