# Wires drawn by rule, without the router: the ends of the windings, the two sensors inside the motor, and everything on the dial
import math
import place as q, design as d, layout as Y
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
SEG=[]; VIA=[]                    # (net, layer, x0,y0, x1,y1, width) on the panel; layer 0 = back (the parts), 2 = front.  (net, x, y)
def line(net,ly,pts,w,at=d.M):
    P=[at(*p) for p in pts]; SEG.extend((net,ly,*a,*b,w) for a,b in zip(P,P[1:]) if math.dist(a,b)>.003)
part={p['ref']:p for p in d.PARTS}
# ---- the inner ends of the windings leave on the other side, in the free lane between the turns
C=Y.COIL['phases']; LY={'F.Cu':2,'B.Cu':0}
for k,n in(('A','MOT_A2'),('B','MOT_B2')): l=C[k]['lead_other_layer']; line(n,LY[l['layer']],l['track'],.15)
# ---- sensors A and B: straight out of the motor, away from the axle
R0=26.6; DONE=set(); ENDS=[]
for p in d.PARTS:
    if p['kind']!='HALL' or p['on']!='main' or math.dist(p['xy'],Y.CAGE)>26: continue
    a=math.atan2(p['xy'][1]-Y.CAGE[1],p['xy'][0]-Y.CAGE[0]); u=(math.cos(a),math.sin(a)); t=(-u[1],u[0]); X=lambda r,s:(Y.CAGE[0]+u[0]*r+t[0]*s,Y.CAGE[1]+u[1]*r+t[1]*s)
    P={}
    for k in p['pads']: x,y=q.uv(k['x'],k['y']); dx,dy=x-Y.CAGE[0],y-Y.CAGE[1]; P[k['n']]=(dx*u[0]+dy*u[1],dx*t[0]+dy*t[1])
    pair=sorted(('1','2'),key=lambda n:-P[n][0]); one='3'; sg=1 if P[pair[0]][1]>0 else -1
    for n,out in((pair[0],None),(pair[1],2.05*sg),(one,None)):
        r,s=P[n]; net=p['pins'][n]
        if out is None: pts=[X(r,s),X(R0,s)]
        else: pts=[X(r,s),X(r,out-.4*sg),X(r+.4,out),X(R0,out)]
        line(net,0,pts,.25); DONE.add((p['ref'],n)); ENDS.append((net,*d.M(*pts[-1])))
# ---- the dial: three wires from the pillars to the sensor, along the rim and down one arm, on the back
def arm(rr,off): # the arm between 138 and 114 degrees, as the shape scripts draw it
    L=[(( 12+(64-12)*k/14),138+(114-138)*(k/14)**1.3) for k in range(15)]; g=LineString([(r*math.cos(math.radians(a)),r*math.sin(math.radians(a))) for r,a in L]); o=g.offset_curve(off) if hasattr(g,'offset_curve') else g.parallel_offset(abs(off),'left' if off>0 else 'right'); return list(o.coords)
arc=lambda r,a0,a1,n=40:[(r*math.cos(math.radians(a0+(a1-a0)*i/n)),r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
dial={(p['ref'],k['n']):(k['x']-d.DL(0,0)[0],d.DL(0,0)[1]-k['y']) for p in d.PARTS if p['on']=='dial' for k in p['pads']}
h=next(p['ref'] for p in d.PARTS if p['on']=='dial' and p['kind']=='HALL'); c_=next(p['ref'] for p in d.PARTS if p['on']=='dial' and p['kind']=='C'); V1,O2,G3=dial[h,'1'],dial[h,'2'],dial[h,'3']; CV,CG=dial[c_,'1'],dial[c_,'2']
al,am,ar=arm(0,1.4),arm(0,0),arm(0,-1.4); ang=lambda p:math.degrees(math.atan2(p[1],p[0])); W=.3
cut=lambda L,r:[p for p in L if math.hypot(*p)<r]
A=[p for p in cut(al,66) if math.hypot(*p)>15.0]; line('HOUR_DIAL',0,[Y.PIL[2],*arc(66,157,ang(A[-1])),*A[::-1],(O2[0]-1.2,7.0),(O2[0]-1.2,1.2),O2],W,d.DL)
A=cut(am,70); line('GND_DIAL',0,[Y.PIL[0],*arc(70,93,ang(A[-1])),*A[::-1],(G3[0],6.0),(G3[0],CG[1]),G3],W,d.DL); line('GND_DIAL',0,[(G3[0],CG[1]),CG],W,d.DL)
A=cut(ar,63.5); line('3V3_DIAL',0,[Y.PIL[1],*arc(63.5,24,ang(A[-1])),*A[::-1],(CV[0],6.4),CV,(CV[0],.4),V1],W,d.DL)
