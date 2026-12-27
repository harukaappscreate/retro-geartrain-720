"""All pieces on one panel, by trying every place on a 0.5 mm grid (lowest free place first)."""
import sys, json, numpy as np
from scipy.signal import fftconvolve
from parts import *
from PIL import Image, ImageDraw
W_=250.0; RAIL=5.0; GAP=2.0; g=.5; Hmax=520
P=dict((n,p['poly']) for n,p in PIECES.items()); P['jig']=JIG
WIN=Point(R).buffer(26)             # nothing goes into the toothed window
def grid(poly,grow):
    q=poly.buffer(grow,quad_segs=6); b=q.bounds; w=int((b[2]-b[0])/g)+3; h=int((b[3]-b[1])/g)+3; im=Image.new('1',(w,h),0); d=ImageDraw.Draw(im); f=lambda r:[((x-b[0])/g+1,(y-b[1])/g+1) for x,y in r.coords]
    for s in(q.geoms if hasattr(q,'geoms') else [q]):
        d.polygon(f(s.exterior),fill=1)
        for r in s.interiors: d.polygon(f(r),fill=0)
    return np.array(im,dtype=np.float32),b
def run(order,rots,verbose=False):
    occ=np.zeros((int(Hmax/g),int(W_/g)),np.float32); m=int((RAIL+GAP-GAP/2)/g); occ[:m]=1; occ[:,:m]=1; occ[:,-m:]=1
    PL={}; top=0
    for n in order:
        best=None
        for r in rots(n):
            src=P[n]
            if n=='dial': src=src.union(Point(R).buffer(23.5))
            q=affinity.rotate(src,r,origin=(0,0)); k,b=grid(q,GAP/2)
            if k.shape[1]>occ.shape[1]: continue
            lim=int((top+140)/g)+k.shape[0]; O=occ[:min(lim,occ.shape[0])]
            c=fftconvolve(O,k[::-1,::-1],mode='valid'); ys,xs=np.nonzero(c<.5)
            if not len(ys): continue
            i=np.lexsort((xs,ys+k.shape[0]))[0]; sc=(ys[i]+k.shape[0],xs[i])
            if best is None or sc<best[0]: best=(sc,r,ys[i],xs[i],k,b)
        if best is None: return None,999
        sc,r,y,x,k,b=best; occ[y:y+k.shape[0],x:x+k.shape[1]]=np.maximum(occ[y:y+k.shape[0],x:x+k.shape[1]],k)
        dx,dy=(x+1)*g-b[0],(y+1)*g-b[1]; PL[n]=(r,dx,dy); top=max(top,affinity.rotate(P[n],r,origin=(0,0)).bounds[3]+dy)
    return PL,top+GAP+RAIL
small=[n for n in P if n not in('main','dial','railL','railR')]
def rots(n):
    if n in('main','dial'): return DR if n=='dial' else (0,)
    if n.startswith('rail'): return (0,90,180,270)
    if n in('w75','w80','w36','w40','rotor') or n[:2] in('pR','pT','pC','pM') or n.startswith(('planet','crown')): return (0,)
    if n in('minute','hour','tbridge'): return tuple(range(0,180,15))
    return (0,90)
DR=(0,90,180,270)
def job(seed):
    rng=np.random.default_rng(seed); big=['dial','main','railR','railL']; rng.shuffle(big)
    s=sorted(small,key=lambda n:-P[n].envelope.area*rng.uniform(.6,1.5)); 
    k=rng.integers(0,3); o=big+s if k==0 else big[:2]+[n for n in('w80','w75')]+big[2:]+[n for n in s if n not in('w80','w75')] if k==1 else [n for n in big[:3]]+[n for n in s if n.startswith('slat')][:6]+[big[3]]+[n for n in s if n not in [q for q in s if q.startswith('slat')][:6]]
    PL,h=run(o,rots); return h,seed,PL
if __name__=='__main__':
    from multiprocessing import Pool; import time; t=time.time(); best=(999,)
    s0=int(sys.argv[1]) if len(sys.argv)>1 else 0
    with Pool(4) as p:
        for r in p.imap_unordered(job,range(s0,s0+400)):
            if r[2] and r[0]<best[0]: best=r; print('height',round(r[0],1),'seed',r[1],flush=True); json.dump(dict(W=W_,H=r[0],place=r[2]),open('nest.json','w'))
            if time.time()-t>50: break
