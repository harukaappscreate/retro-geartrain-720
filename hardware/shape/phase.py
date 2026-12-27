"""Which way does the cage turn, and do the sensors see it where the current puts it? The firmware takes this for granted, so it is calculated here
from the drawn windings, the magnets and the places of the sensors.  python3 phase.py"""
import math, numpy as np
from coil import coils
from motor import field
MAG=dict(poles=10,rm=16.5,Rmag=4.0,h=2.5,z0=1.1,Br=1.17); c=coils()
def push(P,z,ang):                                     # turning force on the cage for 1 A that enters at pad 1 (the outer end)
    d=np.diff(P,axis=0); n=np.maximum(1,(np.hypot(*d.T)).astype(int)); q=np.vstack([P[i]+d[i]*(np.arange(n[i])/n[i])[:,None] for i in range(len(d))]+[P[-1:]])
    mid=(q[1:]+q[:-1])/2; dl=np.diff(q,axis=0); B=field(np.c_[mid,np.full(len(mid),z)],ang=ang,**MAG)[:,2]*1e-3
    return (mid[:,0]*dl[:,0]*B+mid[:,1]*dl[:,1]*B).sum()*1e-3
def wave(f,at): M=np.c_[np.cos(5*at),np.sin(5*at)]; return np.linalg.lstsq(M,np.array([f(t) for t in at]),rcond=None)[0]
at=np.radians(np.arange(0,72,6)); A=wave(lambda t:push(c['A']['main'],0,t),at); B=wave(lambda t:push(c['B']['main'],-1.6,t),at)
hall=lambda deg: wave(lambda t:-field(np.array([[20.5*math.cos(math.radians(deg)),20.5*math.sin(math.radians(deg)),-2.2]]),ang=t,**MAG)[0,2],at)      # DRV5055 on the back: field from the board to its marked side counts as positive
HA,HB=hall(236),hall(320); k=lambda w,t: w[0]*math.cos(5*t)+w[1]*math.sin(5*t)
print('push, mN m per A: front %.2f, back %.2f; sensors: %.0f mT'%(np.hypot(*A)*1e3,np.hypot(*B)*1e3,np.hypot(*HA)*1e3))
old=None; worst=0; way=[]
for u in range(0,256,16):                              # as in clock.rs: front = cos, back = -sin
    e=2*math.pi*u/256; f=lambda t:.12*math.cos(e)*k(A,t)-.22*math.sin(e)*k(B,t); T=np.linspace(0,math.radians(72),7201); F=np.array([f(t) for t in T]); i=next(i for i in range(1,len(T)) if F[i-1]>0>=F[i]); t=T[i]
    a,b=k(HA,t),k(HB,t); s=math.degrees(math.atan2(-(a+b)/math.sqrt(3),a-b))/360*256; worst=max(worst,abs((s-u+128)%256-128))
    if old is not None: way.append((math.degrees(t)-old+36)%72-36)
    old=math.degrees(t)
print('16 steps of the current turn the cage by %.1f to %.1f degrees each (minus = clockwise, 4.5 is even)'%(max(way),min(way))); print('what the sensors say and what the current wants: at most %.1f of 256 apart'%worst)
assert max(way)<0 and worst<8
