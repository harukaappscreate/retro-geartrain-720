"""Coils drawn in the main board, magnets in the rotor board: torque by the Lorentz force, no iron anywhere.
Wave winding: every phase is a serpentine of N nested turns, one phase per layer (2-layer board)."""
import math, numpy as np
MU0=4e-7*math.pi
def disc_pts(R,n=9):
    P=[];W=[]
    for i in range(n):
        r=(i+.5)*R/n; k=max(6,int(round(2*math.pi*(i+.5)))); 
        for j in range(k): P.append((r*math.cos(2*math.pi*j/k),r*math.sin(2*math.pi*j/k))); W.append(math.pi*((i+1)**2-i**2)*(R/n)**2/k)
    return np.array(P),np.array(W)
def field(pts,poles,rm,Rmag,h,z0,Br,ang=0.0):
    """B (T) at pts (mm) from alternating disc magnets, bottom face z0, top z0+h"""
    d,w=disc_pts(Rmag); B=np.zeros_like(pts)
    for i in range(poles):
        a=ang+2*math.pi*i/poles; c=np.array([rm*math.cos(a),rm*math.sin(a)]); s=1 if i%2==0 else -1
        for z,q in((z0+h,+1),(z0,-1)):
            src=np.c_[d+c,np.full(len(d),z)]
            v=pts[:,None,:]-src[None,:,:]; r3=(v**2).sum(2)**1.5
            B+=s*q*Br/(4*math.pi)*(v*(w[None,:,None]/r3[:,:,None])).sum(1)
    return B
def serpentine(poles,ri,ro,N,pitch,phase=0.0,n_rad=14,n_arc=10):
    """N parallel serpentines in series: spokes at pole pitch, shifted sideways by the track pitch"""
    segs=[]; pp=2*math.pi/poles
    for t in range(N):
        off=(t-(N-1)/2)*pitch
        path=[]
        for i in range(poles):
            a=phase+i*pp; up=(i%2==0)
            # spoke keeps a constant side offset; sign alternates so the turns nest
            s=off if up else -off
            rs=np.linspace(ri+ (abs(s) if 0 else 0),ro,n_rad); rs=rs if up else rs[::-1]
            nest=(s if up else -s)
            for r in rs:
                rr=r
                path.append((rr*math.cos(a)-s*math.sin(a), rr*math.sin(a)+s*math.cos(a)))
        path.append(path[0]); segs.append(np.array(path))
    return segs
def torque_const(paths,z,**mag):
    """N·m per A about the axis"""
    T=0;L=0
    for p in paths:
        # refine
        q=[]
        for a,b in zip(p[:-1],p[1:]):
            n=max(1,int(np.hypot(*(b-a))/0.8)); q+= [a+(b-a)*k/n for k in range(n)]
        q=np.array(q+[p[-1]]); mid=(q[1:]+q[:-1])/2; dl=(q[1:]-q[:-1])
        B=field(np.c_[mid,np.full(len(mid),z)],**mag)
        dF=np.cross(np.c_[dl,np.zeros(len(dl))],B)*1e-3   # per A, dl in m
        T+=(mid[:,0]*dF[:,1]-mid[:,1]*dF[:,0]).sum()*1e-3; L+=np.hypot(*dl.T).sum()
    return T,L
if __name__=='__main__':
    for poles,Rm,rm,ri,ro in ((12,3,16,11,21),(12,4,17,11,22),(10,4,16,10,21),(16,3,18,13,22)):
        for gap in(1.0,):
            pp=2*math.pi/poles
            N=int((pp*ri*0.92)/0.4)     # 0.2 track 0.2 space at the inner radius
            for z,name in((0,'front'),(-1.6,'back')):
                ks=[]
                for f in np.linspace(0,1,7):
                    pa=serpentine(poles,ri,ro,N,0.4); T,L=torque_const(pa,z,poles=poles,rm=rm,Rmag=Rm,h=2,z0=gap,Br=1.3,ang=pp*f); ks.append(T)
                R=0.0172e-3*L/(0.2*0.035)  # ohm: rho[ohm mm]=1.72e-5
                R=1.72e-5*L/(0.2*0.035)
                print(poles,'mag d',2*Rm,'r',rm,name,'N',N,'len m',round(L/1e3,2),'R',round(R,1),'ohm  kT peak',round(max(np.abs(ks))*1e3,2),'mNm/A  at 0.15A ->',round(max(np.abs(ks))*150,3),'mNm  heat W',round(.15**2*R,2))
