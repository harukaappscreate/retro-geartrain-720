"""The motor winding: two serpentines, phase A on the front copper, phase B on the back copper, half a pole apart.
All 2 x 16 turns are one continuous track each. Coordinates are relative to the cage axle R."""
import math, numpy as np
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
POLES=10; NT=16; PITCH=.30; TRACK=.15; RI=10.6; RO=21.6; ALPHA=170.0; VIA=(.6,.3); ROUT=26.0
PPD=360/POLES
def pr(r,deg): return np.array([r*math.cos(math.radians(deg)),r*math.sin(math.radians(deg))])
def on_spoke(ang,s,r):
    """point at distance r from the axle on a line parallel to the spoke, s mm to its ccw side"""
    a=math.radians(ang); u=math.sqrt(max(r*r-s*s,0)); return np.array([u*math.cos(a)-s*math.sin(a),u*math.sin(a)+s*math.cos(a)])
def arc(p,q,n=14):
    """arc round the axle from p to q, short way, radius blends"""
    a0,a1=math.atan2(p[1],p[0]),math.atan2(q[1],q[0]); d=(a1-a0+math.pi)%(2*math.pi)-math.pi; r0,r1=np.hypot(*p),np.hypot(*q)
    return [np.array([(r0+(r1-r0)*t)*math.cos(a0+d*t),(r0+(r1-r0)*t)*math.sin(a0+d*t)]) for t in np.linspace(0,1,n)]
def winding(alpha):
    P=[]; 
    for k in range(NT):
        sg=(k-(NT-1)/2)*PITCH; ro=RO-sg; ri=RI-sg
        for i in range(POLES):
            ang=alpha+i*PPD; s=sg if i%2==0 else -sg
            a,b=on_spoke(ang,s,ri),on_spoke(ang,s,ro); seq=[a,b] if i%2==0 else [b,a]
            if P: P+=arc(P[-1],seq[0])[1:]
            else: P.append(seq[0])
            P.append(seq[1])
    return np.array(P)
def coils():
    A=winding(ALPHA); B=winding(ALPHA+PPD/2)
    half=(NT-1)/2*PITCH; lane=2.95
    def start(alpha): # leaves outward through the open gap beside spoke 0
        s=-half-.55; return [on_spoke(alpha,-half,RI+half),on_spoke(alpha,s,RI+half+.6),on_spoke(alpha,s,ROUT)]
    def end(alpha,side):  # last turn: into the gap 8-9, out along its middle, via, under the outer bends on the other layer
        g=alpha+8*PPD+PPD/2; p0=on_spoke(alpha+9*PPD,-half,RI-half)
        a=[p0]+arc(p0,on_spoke(g,0,RI-half),6)[1:]+[on_spoke(g,0,14.2),on_spoke(g,side*lane,17.6),on_spoke(g,side*lane,18.75)]
        return a,[a[-1],on_spoke(g,side*lane,ROUT)]
    ea,xa=end(ALPHA,-1); eb,xb=end(ALPHA+PPD/2,+1)
    return dict(A=dict(layer='F.Cu',main=A,start=np.array(start(ALPHA)),end=np.array(ea),cross=np.array(xa),cross_layer='B.Cu'),
                B=dict(layer='B.Cu',main=B,start=np.array(start(ALPHA+PPD/2)),end=np.array(eb),cross=np.array(xb),cross_layer='F.Cu'))
def shapes(c):
    F=[('A',LineString(np.vstack([c['A']['start'][::-1],c['A']['main'][1:],c['A']['end'][1:]]))),('Bx',LineString(c['B']['cross']))]
    K=[('B',LineString(np.vstack([c['B']['start'][::-1],c['B']['main'][1:],c['B']['end'][1:]]))),('Ax',LineString(c['A']['cross']))]
    return F,K
def gaps(line):
    """smallest copper gap of a long track to itself"""
    P=np.array(line.coords); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; n=int(L[-1]/.12); s=np.linspace(0,L[-1],n); X=np.c_[np.interp(s,L,P[:,0]),np.interp(s,L,P[:,1])]
    from scipy.spatial import cKDTree
    m=9
    for i,j in cKDTree(X).query_pairs(.45,output_type='ndarray'):
        if abs(s[i]-s[j])>1.2: m=min(m,math.hypot(*(X[i]-X[j])))
    return m-TRACK
if __name__=='__main__':
    from motor import field
    c=coils(); F,K=shapes(c)
    for nm,l in F+K: print(nm,'length',round(l.length/1000,2),'m  ohm',round(1.72e-5*l.length/(TRACK*.035),1),'closest to itself',round(gaps(l),3) if l.length>100 else '')
    print('A to B-lead on the front',round(F[0][1].distance(F[1][1])-TRACK,3),' B to A-lead on the back',round(K[0][1].distance(K[1][1])-TRACK,3))
    for own,oth,nm in((c['A'],K[0][1],'A'),(c['B'],F[0][1],'B')): v=Point(own['end'][-1]); print('via of',nm,'to the other layer',round(v.distance(oth)-TRACK/2-VIA[0]/2,3),'to its own turns',round(LineString(own['main']).distance(v)-TRACK/2-VIA[0]/2,3))
    print('radii',round(min(np.hypot(*c['A']['main'].T)),2),round(max(np.hypot(*c['A']['main'].T)),2))
    mag=dict(poles=10,rm=16.5,Rmag=4.0,h=2.5,z0=1.1,Br=1.17)
    def kt(P,z,ang):
        d=np.diff(P,axis=0); n=np.maximum(1,(np.hypot(*d.T)/1.0).astype(int)); q=np.vstack([P[i]+d[i]*(np.arange(n[i])/n[i])[:,None] for i in range(len(d))]+[P[-1:]])
        mid=(q[1:]+q[:-1])/2; dl=np.diff(q,axis=0); B=field(np.c_[mid,np.full(len(mid),z)],ang=ang,**mag)
        # only Bz matters for the torque about the axle; force on the wire, the rotor feels the opposite
        Fx=dl[:,1]*B[:,2]*1e-3; Fy=-dl[:,0]*B[:,2]*1e-3; return -(mid[:,0]*Fy-mid[:,1]*Fx).sum()*1e-3
    import sys
    A,B=c['A']['main'],c['B']['main']; th=np.arange(0,72,9.0)
    KA=np.array([kt(A,0,math.radians(t)) for t in th])*1e3; KB=np.array([kt(B,-1.6,math.radians(t)) for t in th])*1e3
    print('turn deg',th.tolist()); print('A mNm/A',KA.round(2).tolist()); print('B mNm/A',KB.round(2).tolist())
    np.save('/tmp/kt.npy',np.c_[th,KA,KB])
    for r in(25.5,26.5,27.5):
        b=field(np.array([[*pr(r,a),-2.2] for a in(0,9,18,36)]),ang=0,**mag)[:,2]*1e3; print('hall at r',r,'Bz mT',b.round(1).tolist())
