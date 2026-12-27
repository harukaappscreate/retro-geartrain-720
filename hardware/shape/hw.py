"""Bought parts as prisms along z (body frame): name, outline, z0, z1, axle it turns with, material."""
from parts import *
HW=[]
def h(name,poly,z0,z1,axle=None,mat='steel'): HW.append(dict(name=name,poly=poly,z0=z0,z1=z1,axle=axle,mat=mat))
hexa=lambda af,c: Polygon([pol(af/math.sqrt(3),60*k,c) for k in range(6)])
tube=lambda ro,ri,c: circ(ro,c,24).difference(circ(ri,c,24))
def bearing(n,c,zf,out,ax):                           # flange 1 mm, body 3 mm; zf = board face the flange lies on; out = -1 body goes to -z, +1 to +z
    if out<0: h(n+'_fl',tube(5.75,2.6,c),zf,zf+1,None,'bearing'); h(n+'_bd',tube(5.0,2.6,c),zf-3,zf,None,'bearing'); h(n+'_in',tube(2.6,1.5,c),zf-3,zf+1,ax,'steel')
    else: h(n+'_fl',tube(5.75,2.6,c),zf-1,zf,None,'bearing'); h(n+'_bd',tube(5.0,2.6,c),zf,zf+3,None,'bearing'); h(n+'_in',tube(2.6,1.5,c),zf-1,zf+3,ax,'steel')
def sp(n,c,z,L,ax): h(n,tube(2.5,1.6,c),z,z+L,ax,'brass')
def screw(n,c,z,L,ax,d=3.0,head=(2.85,1.65),up=True):  # z = under the head
    if up: h(n+'_hd',circ(head[0],c,24),z-head[1],z,ax,'steel'); h(n,circ(d/2-.04,c,16),z,z+L,ax,'steel')
    else: h(n+'_hd',circ(head[0],c,24),z,z+head[1],ax,'steel'); h(n,circ(d/2-.04,c,16),z-L,z,ax,'steel')
def nut(n,c,z,ax,af=5.5,t=2.4,d=1.5): h(n,hexa(af,c).difference(circ(d,c,16)),z,z+t,ax,'steel')
def cap(n,c,z,ax): h(n+'_a',hexa(5.5,c).difference(circ(1.5,c,16)),z,z+2.4,ax,'brass'); h(n+'_b',circ(2.5,c,24).difference(circ(1.5,c,16)),z+2.4,z+4.2,ax,'brass'); h(n+'_c',circ(1.7,c,24),z+4.2,z+5.6,ax,'brass')
# centre
bearing('bC1',C,0,-1,'C'); bearing('bC2',C,15.0,+1,'C'); screw('sC',C,-3.5,45,'C'); sp('shC0',C,-3.5,.5,'C'); sp('spC1',C,1,7,'C'); sp('spC2',C,9.6,4,'C'); sp('spC3',C,18,1,'C'); sp('spC4',C,22.2,1,'C')
h('bH_fl',tube(5.75,2.6,C),23.2,24.2,'H','bearing'); h('bH_bd',tube(5.0,2.6,C),24.2,27.2,'H','bearing'); h('bH_in',tube(2.6,1.5,C),23.2,27.2,'C','steel')
sp('spC5',C,27.2,8,'C'); h('redC',tube(4.0,1.6,C),36.8,37.8,'MH','red'); cap('capC',C,37.8,'MH')
# third
bearing('bT1',TT,0,-1,'T'); bearing('bT2',TT,15.0,+1,'T'); screw('sT',TT,-3.5,25,'T'); sp('shT0',TT,-3.5,.5,'T'); sp('spT1',TT,1,4,'T'); sp('spT2',TT,6.6,1,'T'); sp('spT3',TT,10.8,3,'T'); sp('shT4',TT,18,.5,'T'); h('redT',tube(4.0,1.6,TT),18.5,19.5,'T','red'); cap('capT',TT,19.5,'T')
# cage
bearing('bR1',R,0,-1,'R'); h('bR2_fl',tube(5.75,2.6,R),21.6,22.6,None,'bearing'); h('bR2_bd',tube(5.0,2.6,R),22.6,25.6,None,'bearing'); h('bR2_in',tube(2.6,1.5,R),21.6,25.6,'R','steel')
screw('sR',R,-5.0,35,'R'); sp('spR0',R,-5,2,'R'); sp('shR1',R,1,.5,'R'); sp('spR2',R,3.1,1,'R'); sp('spR3',R,7.3,11,'R'); sp('spR4',R,19.9,1.5,'R'); sp('shR5',R,25.6,.5,'R'); h('redR',tube(4.0,1.6,R),26.1,27.1,'R','red'); cap('capR',R,27.1,'R')
for i,m in enumerate(mags): c=(R[0]+m[0],R[1]+m[1]); h(f'mag{i}',circ(MAG_D/2,c,32),1.1,1.1+MAG_H,'R','magnet')
for k in range(3):
    c=pol(ORBIT,90+120*k,R); screw(f'sP{k}',c,19.9,8,'R',d=2.0,head=(1.9,1.3),up=False); nut(f'nP{k}a',c,16.7,'R',4,1.6,1.0); nut(f'nP{k}b',c,13.0,'R',4,1.6,1.0)
# minute wheel stud
screw('sM',Mx,15.0,14,None); nut('nM1',Mx,16.6,None); sp('shM',Mx,19.0,.5,None); sp('spM',Mx,21.2,2,'M'); nut('nM2',Mx,26.9,None,t=2.4)
# hour hand
for i,p in enumerate(HS): h(f'spH{i}',tube(2.0,1.1,p),25.8,30.8,'HH','brass'); screw(f'sH{i}',p,32.4,10,'HH',d=2.0,head=(1.9,1.3),up=False); nut(f'nH{i}',p,22.6,'HH',4,1.6,1.0)
h('magC',circ(4.0,pol(*MIN_MAG),24),8.0,10.5,'MH','magnet'); h('magH',circ(4.0,pol(*HOUR_MAG),24),24.2,26.7,'HH','magnet')
# pillars, bridge
for i,p in enumerate(PIL): h(f'pil{i}',hexa(5.5,p),0,15,None,'brass'); h(f'pilf{i}',circ(2.75,p,24),16.6,18.6,None,'steel'); h(f'pilb{i}',circ(2.75,p,24),-T-2,-T,None,'steel')
for i,p in enumerate(TB): h(f'tbs{i}',tube(2.75,1.6,p),16.6,22.6,None,'brass'); screw(f'sB{i}',p,24.2,12,None,up=False); nut(f'nB{i}',p,12.6,None)
# parts on the back of the main board: name,x,y,dx,dy,height
HA=pol(20.5,236,R); HB=pol(20.5,320,R)          # two sensors in the empty outer gaps of the back winding, 60 electrical degrees apart
BACK=[('ESP32-S3',-24.0,37.0,18.0,25.5,3.2),('USB-C',22.0,22.0,9.4,5.6,7.46),('DRV8833',-34.0,-22.0,6.4,5.0,1.2),('RTC',-40.0,8.0,3.2,1.5,.8),('SUPERCAP',-54.0,-4.0,11.5,11.5,5.0),('LDO1',24.0,38.0,2.9,2.8,1.45),('LDO2',34.0,38.0,2.9,2.8,1.45),('ENCODER',69.8,0.0,6.0,12.5,16.7),('BOOT',-50.0,24.0,6.0,3.6,2.5),('EN',-50.0,32.0,6.0,3.6,2.5),('HALL_A',*HA,2.5,2.9,1.1),('HALL_B',*HB,2.5,2.9,1.1),('HALL_MIN',*pol(*MIN_MAG),2.9,2.4,1.1)]
