"""Is the coil strong enough? Friction and unbalance of everything that turns, seen from the cage, against the torque of the coils."""
import numpy as np
from hw import *
from motor import field, disc_pts
g=9.81; mu=(.15,.40)
KA,KB=4.5e-3,2.45e-3                 # N·m/A, from coil.py (N35 magnets, Br 1.17 T, 1.1 mm gap)
IA,IB=.12,.22; RA=11.2
FR4=1.85e-3; dens=dict(steel=7.8e-3,bearing=7.8e-3,brass=8.4e-3,magnet=7.5e-3,red=2.7e-3)
def mass(ax,boards): return sum(x['poly'].area*(x['z1']-x['z0'])*dens[x['mat']] for x in HW if x['axle'] in ax)+sum(PIECES[n]['poly'].area*T*FR4 for n in boards)
mR=mass(['R'],['rotor','spider','pR1','pR2','planet1','planet2','planet3']); mT=mass(['T'],['w75','pT1','pT2']); mC=mass(['C','MH'],['w80','pC1','pC2','minute']); mH=mass(['H','HH'],['w40','hour']); mM=mass(['M'],['w36','pM1','pM2'])
def unbalance(names,axles,c=(0,0)):
    v=np.zeros(2)
    for n in names: p=PIECES[n]['poly']; v+=np.array([p.centroid.x,p.centroid.y])*p.area*T*FR4
    for x in HW:
        if x['axle'] in axles: v+=np.array([x['poly'].centroid.x-c[0],x['poly'].centroid.y-c[1]])*x['poly'].area*(x['z1']-x['z0'])*dens[x['mat']]
    return np.hypot(*v)*1e-6*g*math.cos(A(LEAN))
uM=unbalance(['w80','minute'],['MH']); uH=unbalance(['w40','hour'],['HH'])
print('masses g: cage',round(mR,1),'third',round(mT,1),'centre+minute hand',round(mC,1),'hour',round(mH,1),'minute wheel',round(mM,1)); print('unbalance mN·m: minute hand',round(uM*1e3,3),'hour hand',round(uH*1e3,3))
rng=np.random.default_rng(0); N=100000; U=lambda a,b: rng.uniform(a,b,N)
def ball(): return U(.01e-3,.08e-3)          # one greased 623 bearing, N·m: SKF's formula gives .009, the range allows for stiff grease
eff=U(.6,.9)
hour=ball()+uH; minutew=mM*1e-3*g*U(*mu)*1.5e-3
cen=2*ball()+uM+(minutew+hour/4/eff)/3/eff
third=2*ball()+cen/8/eff
plan=3*3*(1.6e-3*g*U(*mu)*1.0e-3)              # three planets on M2 screws, three turns for one of the cage
cage=2*ball()+plan+U(0,.05e-3)+third/7.5/eff   # .05: magnets not quite equal
need=cage*1e3; have=min(KA*IA,KB*IB)*1e3
print('needed at the cage mN·m: middle',round(np.median(need),3),' worst of 100000',round(need.max(),3),'| from the train alone',round(np.median(third/7.5/eff)*1e3,4)); print('coils give',round(have,2),'at',IA,'/',IB,'A -> margin middle x',round(have/np.median(need),1),'worst x',round(have/need.max(),1))
print('heat W average',round(.5*(IA**2+IB**2)*RA,2),' volts peak',round(IA*RA,2),round(IB*RA,2),' limit at 3.3 V: ',round(3.3/RA*KA*1e3,2),round(3.3/RA*KB*1e3,2),'mN·m')
# sensors
mag=dict(poles=10,rm=16.5,Rmag=4.0,h=2.5,z0=1.1,Br=1.17)
def bz(r,a,ang): return field(np.array([[r*math.cos(a),r*math.sin(a),-T-.6]]),ang=ang,**mag)[0,2]*1e3
s=[bz(20.5,0,A(t)) for t in range(0,72,6)]; print('cage sensor swing mT',round(min(s),1),round(max(s),1))
def one(d,R_=4.0,h=2.5,Br=1.17): return Br/2*((d+h)/math.hypot(d+h,R_)-d/math.hypot(d,R_))*1e3
print('minute index: magnet bottom 8.0, chip at -2.2 ->',round(one(10.2),1),'mT ; hour index: 24.2 to 14.4 ->',round(one(9.8),1),'mT')
