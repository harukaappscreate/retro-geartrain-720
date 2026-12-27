"""Every board piece of the clock: 2D outline (mm) and where it sits. Used by the picture, the collision check, the panel and the page.
Body frame: x right, y up along the dial, z towards the viewer, z=0 is the front face of the main board, the centre axle is 0,0.
The whole body leans back by LEAN degrees; the strap loop is the stand."""
import math, numpy as np
from shapely.geometry import Polygon, Point, LineString, box, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity
from spec_gears import *
T=1.6; LEAN=18.0
A=lambda d: math.radians(d)
pol=lambda r,d,c=(0,0): (c[0]+r*math.cos(A(d)),c[1]+r*math.sin(A(d)))
# ---------------------------------------------------------------- axles
C=(0.0,0.0); RD=46.0; R=(0.0,-RD)
_y=-(DIST['TC']**2-DIST['RT']**2+RD**2)/(2*RD); TT=(math.sqrt(DIST['TC']**2-_y**2),_y)
Mx=pol(DIST['CM'],205)
# ---------------------------------------------------------------- heights (bottom of each 1.6 mm board)
ZL=dict(main=-T,rotor=1.5,w75=5.0,w80=8.0,dial=15.0,planet=14.9,spider=18.3,tbridge=22.6,w36=19.6,w40=24.2,hour=30.8,minute=35.2,
        pR=4.1,pT=7.6,pC=19.0,pM=23.2)
PIL=[pol(74,a) for a in(90,22,158,-58,-122)]           # pillars between main board and dial
MAIN_R=78.0; DIAL_R=80.0; DIAL_IN=59.0
BORE=1.55                                              # M3 through
BRG=5.05                                               # F623ZZ, 10 mm outside
MAG_N=10; MAG_R=16.5; MAG_D=8.0; MAG_H=2.5; ROT_R=22.0
RAILX=31.0
circ=lambda r,c=(0,0),q=48: Point(c).buffer(r,q)
def ring(ro,ri,c=(0,0)): return circ(ro,c,96).difference(circ(ri,c,96))
def soft(p,r=1.2): return p.buffer(r,quad_segs=8).buffer(-2*r,quad_segs=8).buffer(r,quad_segs=8)
PIECES={}
def piece(name,poly,o=(0,0,0),a=(1,0,0),b=(0,1,0),z0=0.0,**k): PIECES[name]=dict(poly=poly,o=tuple(o),a=tuple(a),b=tuple(b),z0=z0,**k)
def windows(rin,rout,n,w,curve=.35,r=1.6,turn=0):
    """curved crossings like the watch: n openings between hub rin and rim rout, spokes w wide"""
    out=[]
    for i in range(n):
        a0=360/n*i+turn; 
        sp=[]
        for s in(0,1):
            L=[]
            for k in range(13):
                rr=rin-2+(rout-rin+4)*k/12; L.append(pol(rr,a0+360/n*s+curve*360/n*(k/12)))
            sp.append(LineString(L).buffer(w/2))
        L0=[pol(200,a0+curve*180/n+360/n*k/12) for k in range(13)]
        sec=ring(rout,rin)
        # sector between two spokes
        inner=[pol(rin-2+(rout-rin+4)*k/12,a0+curve*360/n*(k/12)) for k in range(13)]; outer=[pol(rin-2+(rout-rin+4)*k/12,a0+360/n+curve*360/n*(k/12)) for k in range(12,-1,-1)]
        arc=[pol(rout+2,a0+curve*360/n+360/n*k/16) for k in range(1,16)]; arc2=[pol(rin-2,a0+360/n-360/n*k/8) for k in range(1,8)]
        q=Polygon(inner+arc+outer+arc2).buffer(0).intersection(sec).difference(unary_union(sp)).buffer(-r).buffer(r,quad_segs=10)
        if not q.is_empty: out.append(q if q.geom_type=='Polygon' else max(q.geoms,key=lambda g:g.area))
    return unary_union(out)
# ---------------------------------------------------------------- how everything turns. t = seconds since midnight. angles in rad, seen from the front, ccw +
def angles(t):
    r=-TAU*(t/60)                                         # the cage: one turn a minute, clockwise
    def nxt(ph,za,zb,p,q):
        th=math.atan2(q[1]-p[1],q[0]-p[0]); return th+math.pi+math.pi/zb-(ph-th)*za/zb
    ph={'R':r+math.pi/2}
    ph['T']=nxt(ph['R'],10,75,R,TT); ph['C']=nxt(ph['T'],10,80,TT,C)
    ph['M']=nxt(ph['C'],12,36,C,Mx); ph['H']=nxt(ph['M'],10,40,Mx,C)
    ph['MH']=-TAU*(t/3600); ph['HH']=-TAU*(t/43200); ph['K']=0
    for k in range(3): ph[f'P{k}']=0
    return ph
G=gears(); _p0=angles(0)
G['w80']=affinity.rotate(G['w80'],math.degrees(_p0['C']),origin=(0,0)); G['w40']=affinity.rotate(G['w40'],math.degrees(_p0['H']),origin=(0,0))
bore=circ(BORE,q=16)
# ---------------------------------------------------------------- wheels
MGC=30.0                                                 # radius of the little index magnet in the centre wheel
piece('w75',G['w75'].difference(windows(8.5,28.6,5,4.0,turn=10)).difference(bore),o=(*TT,0),z0=ZL['w75'],axle='T')
w80=G['w80'].difference(windows(9.5,30.6,5,4.4,curve=.35)); MIN_MAG=(27.6,18)
w80=unary_union([w80,circ(5.7,pol(*MIN_MAG))]).buffer(.8).buffer(-.8).intersection(G['w80']).difference(circ(4.05,pol(*MIN_MAG))).difference(bore)
piece('w80',w80,z0=ZL['w80'],axle='MH')
piece('w36',G['w36'].difference(windows(5.6,12.3,4,3.0,r=1.0)).difference(bore),o=(*Mx,0),z0=ZL['w36'],axle='M')
HOUR_MAG=(11.2,180); HS=[pol(8.3,90*k) for k in(1,3)]          # two M2 screws carry the hour hand
w40=G['w40'].difference(circ(BRG)).difference(circ(4.05,pol(*HOUR_MAG))).difference(unary_union([circ(1.1,p,12) for p in HS])).difference(circ(4.05,pol(11.2,0)))
piece('w40',w40,z0=ZL['w40'],axle='HH')
for i in(0,1):
    piece(f'pR{i+1}',G['p10'].difference(bore),o=(*R,0),z0=ZL['pR']+i*T,axle='R'); piece(f'pT{i+1}',G['p10'].difference(bore),o=(*TT,0),z0=ZL['pT']+i*T,axle='T')
    piece(f'pC{i+1}',G['p12'].difference(bore),z0=ZL['pC']+i*T,axle='C'); piece(f'pM{i+1}',G['p10'].difference(bore),o=(*Mx,0),z0=ZL['pM']+i*T,axle='M')
# ---------------------------------------------------------------- the turning cage
mags=[pol(MAG_R,360/MAG_N*i) for i in range(MAG_N)]
rot=circ(ROT_R,q=96).difference(unary_union([circ(MAG_D/2+.05,m,24) for m in mags])).difference(windows(5.8,11.2,5,2.6,curve=0,r=1.0,turn=18)).difference(bore)
piece('rotor',rot,o=(*R,0),z0=ZL['rotor'],axle='R')
sp=circ(5.0)
for k in range(3): sp=unary_union([sp,LineString([(0,0),pol(ORBIT,90+120*k)]).buffer(1.9),circ(3.6,pol(ORBIT,90+120*k))])
sp=unary_union([sp,Polygon([pol(ORBIT,78),pol(25.2,90),pol(ORBIT,102)]),ring(ORBIT+1.3,ORBIT-1.3).intersection(Polygon([(0,0),pol(60,90),pol(60,150),pol(60,210),pol(60,270),pol(60,330),pol(60,450-.01)]))])
sp=soft(sp,.8).difference(bore).difference(unary_union([circ(1.05,pol(ORBIT,90+120*k),12) for k in range(3)]))
piece('spider',sp,o=(*R,0),z0=ZL['spider'],axle='R')
PL=planet().difference(circ(1.1,q=12)).difference(unary_union([circ(1.15,pol(3.9,60*k),12) for k in range(6)]))
for k in range(3): piece(f'planet{k+1}',PL,o=(*pol(ORBIT,90+120*k,R),0),z0=ZL['planet'],axle=f'P{k}')
# ---------------------------------------------------------------- dial
RH=affinity.translate(ring_hole(),*R)
arm=lambda p,q,w: LineString([p,q]).buffer(w/2)
def curve_arm(r0,a0,r1,a1,w): return LineString([pol(r0+(r1-r0)*k/14,a0+(a1-a0)*(k/14)**1.3) for k in range(15)]).buffer(w/2)
WALL=28.6
d=unary_union([ring(DIAL_R,DIAL_IN),circ(16.0),circ(WALL,R,96),circ(6.4,Mx),circ(9.0,TT),
   curve_arm(12,42,64,66,6.5),curve_arm(12,138,64,114,6.5),
   arm(Mx,pol(64,200),7.0),arm(C,Mx,9.0),arm(TT,pol(64,-33),8.0),arm(TT,pol(20,-20,R),8.0),circ(4.7,(-30.0,-RD)),circ(4.7,(30.0,-RD))])
d=d.buffer(2.2,quad_segs=8).buffer(-2.2,quad_segs=8).intersection(circ(DIAL_R,q=128))
TB=[(-30.0,-RD),(30.0,-RD)]
d=d.difference(RH).difference(circ(BRG)).difference(circ(BRG,TT)).difference(unary_union([circ(BORE,p,16) for p in PIL+TB+[Mx]]))
piece('dial',d,z0=ZL['dial'])
tb=unary_union([LineString([TB[0],R]).buffer(2.6),LineString([R,TB[1]]).buffer(2.6),circ(8.2,R),circ(4.4,TB[0]),circ(4.4,TB[1])]).buffer(3).buffer(-3)
piece('tbridge',tb.difference(circ(BRG,R)).difference(unary_union([circ(BORE,p,16) for p in TB])),z0=ZL['tbridge'])
# ---------------------------------------------------------------- hands: the leaf shape of the watch
def bz(p0,p1,p2,p3,n=24): return [((1-t)**3*p0[0]+3*(1-t)**2*t*p1[0]+3*(1-t)*t*t*p2[0]+t**3*p3[0],(1-t)**3*p0[1]+3*(1-t)**2*t*p1[1]+3*(1-t)*t*t*p2[1]+t**3*p3[1]) for t in np.linspace(0,1,n)]
def leaf(L,w,tail,hub,hole):
    r=bz((w*.42,0),(w,L*.25),(w*.75,L*.7),(.35,L)); l=[(-x,y) for x,y in reversed(r)]
    p=unary_union([Polygon(r+l+[(-w*.5,-tail*.5),(-1.3,-tail),(1.3,-tail),(w*.5,-tail*.5)]).buffer(0),circ(hub),circ(3.4,(0,-tail))])
    k=bz((0,L*.30),(-w*.5,L*.42),(-w*.36,L*.62),(0,L*.80))+bz((0,L*.80),(w*.36,L*.62),(w*.5,L*.42),(0,L*.30))[1:-1]
    return soft(p,.6).difference(Polygon(k).buffer(0).buffer(-.55).buffer(.55)).difference(circ(hole,q=24))
hh=leaf(39.5,8.6,15.0,10.9,3.6); hh=hh.difference(unary_union([circ(1.1,p,12) for p in HS]))
piece('hour',hh,z0=ZL['hour'],axle='HH'); piece('minute',leaf(70.0,7.2,19.0,6.2,BORE),z0=ZL['minute'],axle='MH')
# ---------------------------------------------------------------- main board
SLOTW=1.9; TABH=8.0; TABY=(66.0,-66.0)
mb=circ(MAIN_R,q=128).difference(unary_union([circ(BRG),circ(BRG,R),circ(BRG,TT)]+[circ(BORE,p,16) for p in PIL]))
for s in(-1,1):
    for y in TABY: mb=mb.difference(LineString([(s*(RAILX+T/2),y-(TABH+1.3-SLOTW)/2),(s*(RAILX+T/2),y+(TABH+1.3-SLOTW)/2)]).buffer(SLOTW/2,12))
piece('main',mb,z0=-T)
# ---------------------------------------------------------------- the strap: two rails and cross plates, a closed loop that stands on the table
S,Co=math.sin(A(LEAN)),math.cos(A(LEAN))
def w2l(Y,Zw): return (Y*S+Zw*Co, -Y*Co+Zw*S)      # world (back, up) -> body (y,z)
def l2w(y,z): return (y*S-z*Co, y*Co+z*S)
FLOOR=-92.0; BW=13.0; mid=FLOOR+BW/2
lo=l2w(-80,-6); hi=l2w(80,-6)
path=[lo]+bz((lo[0]-1.5,lo[1]-5),(lo[0]-2.5,mid),(lo[0]+3,mid),(lo[0]+12,mid),16)+[(x,mid) for x in np.linspace(lo[0]+14,44,20)]+bz((46,mid),(92,mid),(104,10),(84,46),40)+bz((84,46),(72,68),(50,82),hi,30)[1:]
PATH=LineString(path)
def loc(line): return [w2l(*p) for p in line]
band=LineString(loc(PATH.coords)).buffer(BW/2,quad_segs=16)
def lug(s):
    # block behind the main board, a tab through it, and a horn that shows outside the round boards
    q=unary_union([Polygon([(s*56,-T),(s*70.9,-T),(s*70.9,-T),(s*72.2,-.2),(s*72.2,5.0),(s*83,7.0),(s*87,2),(s*87,-10),(s*80,-13),(s*66,-9)]),box(min(s*62,s*70),-3,max(s*62,s*70),.6)])
    return q
rail=unary_union([band,lug(1),lug(-1)])
rail=rail.buffer(1.0,quad_segs=8).buffer(-1.0,quad_segs=8)
rail=unary_union([rail.difference(box(-71.8,-T,71.8,30)),box(62,-3,70,.6),box(-70,-3,-62,.6)])
# cross plates
SLATS=[]; NS=11; L0=11.0; pitch=(PATH.length-2*L0)/(NS-1); SW=17.0; STAB=9.0
for i in range(NS):
    s=L0+pitch*i; p=np.array(PATH.interpolate(s).coords[0]); q=np.array(PATH.interpolate(s+.5).coords[0])-np.array(PATH.interpolate(s-.5).coords[0]); q/=np.hypot(*q)
    y,z=w2l(*p); ty,tz=w2l(*q); SLATS.append((y,z,ty,tz))
    d_=(STAB+1.3-SLOTW)/2; rail=rail.difference(LineString([(y-ty*d_,z-tz*d_),(y+ty*d_,z+tz*d_)]).buffer(SLOTW/2,12))
rail=rail if rail.geom_type=='Polygon' else max(rail.geoms,key=lambda g:g.area)
piece('railR',rail,o=(RAILX,0,0),a=(0,1,0),b=(0,0,1),z0=0.0); piece('railL',rail,o=(-RAILX,0,0),a=(0,1,0),b=(0,0,1),z0=-T)
W2=RAILX-.1
for i,(y,z,ty,tz) in enumerate(SLATS):
    pl=unary_union([box(-W2,-SW/2,W2,SW/2).buffer(-1.5).buffer(1.5),box(-RAILX-T-.8,-STAB/2,RAILX+T+.8,STAB/2)])
    piece(f'slat{i+1}',pl,o=(0,y,z),a=(1,0,0),b=(0,ty,tz),z0=-T/2)
# ---------------------------------------------------------------- crown
CROWN=(0.0,-1.6-10.0)                                    # y,z of the encoder's shaft (PEC12R-2217F); it points to +x
def cog(r,n=28): return circ(r).difference(unary_union([circ(.85,pol(r+.3,360/n*k),8) for k in range(n)]))
dh=circ(3.05,q=24).difference(box(1.55,-5,5,5))
for i,rr in enumerate((12.0,13.0,12.0)): piece(f'crown{i+1}',cog(rr).difference(dh),o=(79.6+i*T,*CROWN),a=(0,1,0),b=(0,0,1),z0=0.0,axle='K')
# ---------------------------------------------------------------- tooth jig: two holes that hold both layers of a pinion in line
jig=box(-11,-10.5,19,10.5).buffer(-2).buffer(2)
def hole_for(p,c,g=.09): return affinity.translate(p.buffer(g,quad_segs=6).buffer(-RC,quad_segs=8).buffer(RC,quad_segs=8),*c)
jig=jig.difference(hole_for(G['p10'],(-2.5,0))).difference(hole_for(G['p12'],(11,0)))
JIG=jig
def frame(o,a,b):
    a=np.array(a,float); b=np.array(b,float); n=np.cross(a,b); M_=np.eye(4); M_[:3,0]=a; M_[:3,1]=b; M_[:3,2]=n; M_[:3,3]=o; return M_
def place(name,t=0):
    """4x4 of a piece at time t"""
    p=PIECES[name]; M_=frame(p['o'],p['a'],p['b']); ax=p.get('axle')
    if not ax: return M_
    ph=angles(t); Z=np.eye(4)
    if ax.startswith('P'):
        k=int(ax[1]); c=TAU*(-t/60); base=A(90+120*k)+c; ctr=pol(ORBIT,math.degrees(base),R); M_=np.eye(4); M_[:3,3]=(*ctr,0)
        w=base-base*ZR/ZP                                  # rolls inside the ring; at base=0 tooth 0 points into a tooth space
        Z[:2,:2]=[[math.cos(w),-math.sin(w)],[math.sin(w),math.cos(w)]]; return M_@Z
    w=ph[ax]-(math.pi/2 if ax=='R' and name in('spider','rotor') else 0)
    Z[:2,:2]=[[math.cos(w),-math.sin(w)],[math.sin(w),math.cos(w)]]; return M_@Z
if __name__=='__main__':
    for n,p in PIECES.items(): b=p['poly'].bounds; print(f"{n:9s} {p['poly'].geom_type:8s} {b[2]-b[0]:6.1f} x {b[3]-b[1]:6.1f}  area {p['poly'].area/100:6.1f} cm2")
    print(len(PIECES),'pieces, total',round(sum(p['poly'].area for p in PIECES.values())/100),'cm2; T',[round(v,2) for v in TT],'M',[round(v,2) for v in Mx],'slat pitch',round(pitch,1))
