"""Corners and Monte Carlo for the four pairs. usage: check_mesh.py [router radius]"""
import sys, numpy as np
from multiprocessing import Pool
from spec_gears import *
from mesh import Gear, run
rc=float(sys.argv[1]) if len(sys.argv)>1 else RC
G=gears(rc); MOD={'RT':M,'TC':M,'CM':MC,'MH':M}
def one(a):
    k,pa,za,pb,zb,ea,eb,d,n=a
    o=run(Gear(za,G[pa],ea),Gear(zb,G[pb],eb),DIST[k]+d,n=n); R=zb*MOD[k]/2; w=(o[:,1]-o[:,0])*R
    return w.min(),w.max(),o[:,2].min(),(o[:,1].max()-o[:,1].min())*R
if __name__=='__main__':
    rng=np.random.default_rng(1); print('axle distances',{k:round(v,3) for k,v in DIST.items()},'router radius',rc)
    with Pool(4) as p:
        for k,nm,pa,za,pb,zb in MESH:
            C=[(k,pa,za,pb,zb,e,e,d,40) for e in(-.1,0,.1) for d in(-.45,-.3,0,.3,.45)]
            r=np.array(p.map(one,C)); nom=r[7]
            N=600
            # size of each gear +-0.1 per side (uniform); axle distance: two holes +-0.075, two gears' run-out up to 0.1 each, two shafts in bores 0.06
            D=rng.uniform(-.075,.075,(N,2)).sum(1)+rng.uniform(-.1,.1,(N,2)).sum(1)+rng.uniform(-.06,.06,(N,2)).sum(1)
            E=rng.uniform(-.1,.1,(N,2)); q=np.array(p.map(one,[(k,pa,za,pb,zb,E[i,0],E[i,1],D[i],16) for i in range(N)],chunksize=20))
            print(f'{nm:36s} nominal play {nom[0]:.2f} ripple {nom[3]:.3f} torque {nom[2]:.2f} | corners: play {r[:,0].min():+.2f}..{r[:,1].max():.2f} torque {r[:,2].min():.2f} ripple {r[:,3].max():.2f} | {N} random: jam {(q[:,0]<=0).sum()} least play {q[:,0].min():+.2f} least torque {q[:,2].min():.2f}')
            F=[(k,pa,za,pb,zb,e,e,d,40) for e in(-.2,.2) for d in(-.2,0,.2)]; f=np.array(p.map(one,F))
            print(' '*36,f'both gears off by the full 0.2 mm on every edge, axles off by 0 / 0.2: play {f[1::3,0].min():+.2f} / {f[:,0].min():+.2f}, torque {f[:,2].min():.2f}')
