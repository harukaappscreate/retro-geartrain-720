"""Does anything touch? Body: every part is a prism along z, so touching = heights overlap and outlines overlap. Checked at many moments. The strap is checked in 3D."""
import sys, itertools, numpy as np, trimesh
from hw import *
def items(t):
    out=[]
    ph=angles(t)
    for n,p in PIECES.items():
        if n.startswith(('rail','slat','crown')): continue
        M_=place(n,t); out.append((n,affinity.affine_transform(p['poly'],[M_[0,0],M_[0,1],M_[1,0],M_[1,1],M_[0,3],M_[1,3]]),p['z0'],p['z0']+T))
    ctr=dict(C=C,H=C,MH=C,HH=C,T=TT,R=R,M=Mx)
    for x in HW:
        q=x['poly']; a=x['axle']
        if a: 
            base=-TAU*t/60 if a=='R' else ph[a]-(0 if a!='H' else 0)
            q=affinity.rotate(q,math.degrees(base),origin=ctr[a])
        out.append((x['name'],q,x['z0'],x['z1']))
    return out
# the hour hand rides on wheel 40: draw it at the wheel's angle for this check
OK=lambda a,b: False
def check(t,tol=.05):
    I=items(t); I=[(n,q,z0+1e-3,z1-1e-3) for n,q,z0,z1 in I]; bad=[]
    for (a,p,a0,a1),(b,q,b0,b1) in itertools.combinations(I,2):
        if a1<=b0 or b1<=a0: continue
        if p.distance(q)>0: continue
        v=p.intersection(q).area*(min(a1,b1)-max(a0,b0))
        if v>tol: bad.append((a,b,round(v,2)))
    return bad
def near(t):
    """smallest gaps between moving and fixed parts (mm) sideways, for heights that overlap"""
if __name__=='__main__':
    import random; random.seed(3); allb={}
    ts=[0,10*3600+9*60+34]+[random.uniform(0,43200) for _ in range(40)]
    for t in ts:
        for a,b,v in check(t): allb.setdefault((a,b),[]).append(v)
    print('moments',len(ts),'touching pairs',len(allb)); [print('  ',k,len(v),max(v)) for k,v in sorted(allb.items())]
    # ---- strap, crown and the parts on the back, as real solids
    def pris(q,z0,z1):
        qs=[q] if q.geom_type=='Polygon' else list(q.geoms); m=trimesh.util.concatenate([trimesh.creation.extrude_polygon(k,z1-z0) for k in qs]); m.apply_translation((0,0,z0)); return m
    def pc(n): p=PIECES[n]; m=pris(p['poly'],p['z0'],p['z0']+T); m.apply_transform(frame(p['o'],p['a'],p['b'])); return m
    S={n:pc(n) for n in PIECES if n.startswith(('rail','slat','crown'))}
    B={n:pris(q,z0+.002,z1-.002) for n,q,z0,z1 in items(0) if n in('main','dial') or n.startswith(('pil','bC1','bT1','bR1','sC','sT','sR','spR0','nB','sB'))}
    for n,x,y,dx,dy,hh_ in BACK:
        if n.startswith('HALL'): continue
        B['back:'+n]=pris(box(x-dx/2,y-dy/2,x+dx/2,y+dy/2),-T-.02-hh_,-T-.02)
    allS={**S,**B}; hits=0
    for a,b in itertools.combinations(allS,2):
        if a in B and b in B and not(a.startswith('back') or b.startswith('back')): continue
        A_,B_=allS[a],allS[b]
        if (A_.bounds[0]>B_.bounds[1]).any() or (B_.bounds[0]>A_.bounds[1]).any(): continue
        v=trimesh.boolean.intersection([A_,B_],engine='manifold').volume
        if v>.05: hits+=1; print('   3D HIT',a,b,round(v,2))
    print('strap, crown, back parts: hits',hits)
    # ---- weight and balance
    FR4=1.85e-3; W=[]
    for n in PIECES:
        m=S.get(n) or pc(n) if n in S else None
        if m is None: p=PIECES[n]; M_=place(n,0); c=p['poly'].centroid; W.append((p['poly'].area*T*FR4,(M_@np.array([c.x,c.y,p['z0']+T/2,1]))[:3]))
        else: W.append((m.volume*FR4,m.center_mass))
    dens=dict(steel=7.8e-3,bearing=7.8e-3,brass=8.4e-3,magnet=7.5e-3,red=2.7e-3)
    for x in HW: c=x['poly'].centroid; W.append((x['poly'].area*(x['z1']-x['z0'])*dens[x['mat']],np.array([c.x,c.y,(x['z0']+x['z1'])/2])))
    W.append((28,np.array([-20,20,-5]))) # electronics, rough
    m=sum(w for w,_ in W); cm=sum(w*c for w,c in W)/m; Y,Z_=l2w(cm[1],cm[2])
    foot=[l2w(*c)[0] for c in PIECES['railR']['poly'].exterior.coords if l2w(*c)[1]<FLOOR+.15]
    print('weight',round(m),'g  boards',round(sum(w for w,_ in W[:len(PIECES)])),'g; centre of mass: back',round(Y,1),'height',round(Z_-FLOOR,1),' feet from',round(min(foot),1),'to',round(max(foot),1),' tips forward beyond',round(math.degrees(math.atan2(Y-min(foot),Z_-FLOOR)),1),'deg')
    rw=sum(x['poly'].area*(x['z1']-x['z0'])*dens[x['mat']] for x in HW if x['axle']=='R')+sum(PIECES[n]['poly'].area*T*FR4 for n in PIECES if PIECES[n].get('axle') in('R','P0','P1','P2')); print('turning cage weighs',round(rw,1),'g')
