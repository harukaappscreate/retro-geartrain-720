# Reads the finished board file and checks what would make the clock fail: shapes, teeth, bridges, the cutter, the windings, the sensors, directions of the parts
import pcbnew, math, json, collections, numpy as np, ezdxf
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union, polygonize, linemerge
from shapely.strtree import STRtree
import design as d, layout as Y, place
b=pcbnew.LoadBoard('../'+d.NAME+'.kicad_pcb'); T=pcbnew.ToMM; O=20.0; ng=0
def ok(s,c,x=''):
    global ng; ng+=not c; print('OK ' if c else 'NG ',s,x)
xy=lambda p:(T(p.x)-O,T(p.y)-O); F={f.GetReference():f for f in b.GetFootprints()}; uv=place.uv
# ---- shape: the cut lines and the drilled holes against panel.dxf
E=[LineString([xy(s.GetStart()),xy(s.GetEnd())]) for s in b.GetDrawings() if s.GetLayer()==pcbnew.Edge_Cuts]; rings=sorted(polygonize(unary_union(E)),key=lambda p:-p.area); outer=Polygon(rings[0].exterior); cut=[Polygon(r.exterior) for r in rings[1:]]
npt=[(f.GetReference(),xy(a.GetPosition()),T(a.GetDrillSize().x)) for f in F.values() for a in f.Pads() if a.GetDrillSize().x and a.GetDrillSize().x==a.GetDrillSize().y and f.GetReference().startswith(('HOLE','BITES','H'))]
M=ezdxf.readfile('../data/panel.dxf').modelspace(); want=[Polygon([(p[0],Y.H-p[1]) for p in e.get_points()]) for e in M.query('LWPOLYLINE[layer=="EDGE"]')]; have=cut+[outer]; tr=STRtree(have); worst=0
for w in want: worst=max(worst,min((max(w.exterior.hausdorff_distance(have[i].exterior),have[i].exterior.hausdorff_distance(w.exterior)) for i in tr.query(w)),default=99))
ok('shape: %d cut lines of panel.dxf are in the board, largest difference %.4f mm (limit 0.02)'%(len(want),worst),worst<=.02 and len(have)==len(want),(len(have),len(want)))
w=0
for l,n in(('DRILL','round holes'),('BITES','breaking holes')):
    q=[((e.dxf.center.x,Y.H-e.dxf.center.y),2*e.dxf.radius) for e in M.query(f'CIRCLE[layer=="{l}"]')]; h=[(p,x) for r,p,x in npt if r.startswith('BITES')==(l=='BITES')]; e=[min(max(math.dist(p,a),abs(x-y)/2) for a,y in h) for p,x in q]
    ok('%d %s, largest difference %.4f mm in place or radius'%(len(q),n,max(e)),max(e)<=.03 and len(h)==len(q),(len(h),len(q)))
bt=[p for r,p,x in npt if r=='BITES']; gap=min(math.dist(p,q)-.5 for i,p in enumerate(bt) for q in bt[:i]); ok('between two breaking holes at least 0.25 mm',gap>=.25,'%.3f'%gap)
cutU=unary_union(cut); mat=outer.difference(cutU); ok('the panel is one piece',mat.geom_type=='Polygon')
# ---- teeth, counted again on the finished board
def teeth(n,c,r,inner=False):                                              # how often a circle through the middle of the teeth goes in and out of the board
    p=Point(Y.at(n,*c)).buffer(r,2000).exterior; g=p.intersection(mat); g=[q for q in getattr(g,'geoms',[g]) if q.length>1e-3]; k=len(g)
    a,z=p.coords[0],p.coords[-2]; return k-(1 if mat.contains(Point(a)) and mat.contains(Point(z)) else 0)
G=Y.G['gears']; res={}
for n in('w75','w80','w36','w40','pR1','pR2','pT1','pT2','pM1','pM2','pC1','pC2','planet1','planet2','planet3'):
    s=Y.shape(n); R=[math.hypot(*q) for q in s.exterior.coords]; z=75 if n=='w75' else 80 if n=='w80' else 36 if n=='w36' else 40 if n=='w40' else 16 if n[:2]=='pl' else 12 if n[:2]=='pC' else 10; res[n]=(teeth(n,(0,0),(max(R)+min(R))/2-(.25 if z>30 else .0)),z)
res['window']=(teeth('dial',Y.CAGE,(48*.95/2)),48); ok('teeth, counted on the finished board: '+' '.join(f'{k} {v[0]}' for k,v in res.items()),all(a==z for a,z in res.values()))
# ---- pieces and bridges
n=collections.Counter(x for q in Y.P['bridges'] for x in q['between']); ok('39 pieces, each hangs on at least two bridges',len(Y.NAMES)==39 and min(n[k] for k in Y.NAMES)>=2,min(n[k] for k in Y.NAMES))
solid=mat.difference(unary_union([Point(p).buffer(.25,32) for p in bt])); snap=[]; tooth=[]
for q in Y.P['bridges']:
    if q['holes']:
        for e in range(0,len(q['holes']),3):
            h=np.array([(x,Y.H-y) for x,y in q['holes'][e:e+3]]); t=(h[2]-h[0])/np.hypot(*(h[2]-h[0])); m=np.array([-t[1],t[0]]); snap.append((min(solid.intersection(LineString([h[1]+m*o-t*1.15,h[1]+m*o+t*1.15])).length for o in np.arange(-.6,.61,.05)),q['between']))
    else:
        a,c=[np.array((x,Y.H-y)) for x,y in q['line']]; L=np.hypot(*(c-a)); t=(c-a)/L; m=np.array([-t[1],t[0]]); w=[]
        for s in np.arange(-.3,L+.31,.05): p=a+t*s; g=solid.intersection(LineString([p-m*1.4,p+m*1.4])); w.append(sum(x.length for x in getattr(g,'geoms',[g]) if x.distance(Point(p))<.02))
        tooth.append((min(w),q['between']))
ok('%d ends of snap bridges: at least 0.75 mm of board between the holes'%len(snap),min(snap)[0]>=.75,'%.2f %s'%min(snap)); ok('%d bridges at tooth tips: at least 0.95 mm wide'%len(tooth),min(tooth)[0]>=.95,'%.2f %s'%min(tooth))
core=mat.buffer(-.3); ok('no piece hangs on a neck of less than 0.6 mm',core.geom_type=='Polygon' or sum(g.area>5 for g in core.geoms)==1)
# ---- the cutter of 1.0 mm
BR=unary_union([LineString([(x,Y.H-y) for x,y in q['line']]).buffer(2.2) for q in Y.P['bridges']]); left=[]
for v in cut: l=v.difference(v.buffer(-.5,quad_segs=16).buffer(.504,quad_segs=16)); left+=[g for g in getattr(l,'geoms',[l]) if g.area>.004]
away=[g for g in left if not g.intersects(BR)]; tg=unary_union([Point(Y.at(n,0,0)).buffer(max(math.hypot(*q) for q in Y.shape(n).exterior.coords)-.6) for n in res if n!='window'])
ok('a 1.0 mm cutter reaches every cut line; what stays is at %d roots of bridges (largest %.2f mm2) and %d other corners (largest %.3f mm2), none of them in the teeth'%(len(left)-len(away),max(g.area for g in left if g.intersects(BR)),len(away),max([g.area for g in away] or [0])),max([g.area for g in away] or [0])<.06 and not [g for g in away if g.intersects(tg)])
ok('slots and cuts are at least 1.0 mm wide everywhere',all(v.buffer(-.499).area>0 for v in cut))
# ---- the motor in the board
TR=[t for t in b.GetTracks() if t.Type()!=pcbnew.PCB_VIA_T]; VI=[v for v in b.GetTracks() if v.Type()==pcbnew.PCB_VIA_T]; wind={}
for r,l in(('L1',pcbnew.F_Cu),('L2',pcbnew.B_Cu)):
    f=F[r]; S=[s for s in f.GraphicalItems() if s.IsOnLayer(l) and s.GetShape()==pcbnew.SHAPE_T_SEGMENT]; seg=[(xy(s.GetStart()),xy(s.GetEnd())) for s in S]; L=sum(math.dist(*s) for s in seg); wind[r]=[*seg]; c=np.array(Y.COIL['phases']['A' if r=='L1' else 'B']['track']); w=float(np.hypot(*(c[1:]-c[:-1]).T).sum())
    k=linemerge([LineString([[round(v,3) for v in p] for p in q]) for q in seg]); un=k.geom_type=='LineString'; k=k if un else k.geoms[0]; P=[LineString(list(k.coords)[i:i+6]) for i in range(0,len(k.coords)-5,5)]; t=STRtree(P); m=9; at=np.cumsum([0]+[math.dist(p,q) for p,q in zip(k.coords,k.coords[1:])])
    for i,p in enumerate(P):
        for j in t.query(p.buffer(.4)):
            if at[5*j]-at[5*i+5 if 5*i+5<len(at) else -1]>1: m=min(m,p.distance(P[j])-.15)
    ok('winding %s: one unbroken line of %d pieces, %.3f m (3.41 m, 1 %%), %.1f ohm at 20 C, closest to itself %.3f mm'%('AB'[r=='L2'],len(seg),L/1000,L/1000*1.724e-8/(.15e-3*35e-6),m),un and abs(L-3410)<34.1 and abs(L-w)<3 and m>=.125 and {round(T(s.GetWidth()),3) for s in S}=={.15})
CC=Y.at('main',*Y.CAGE); ring=Point(CC).buffer(25.3,64); own={'MOT_A1','MOT_A2','MOT_B1','MOT_B2','HALL_A','HALL_B'}; bad=[]; G_=[]
for s in b.GetDrawings():
    if s.GetLayer() in(pcbnew.F_Cu,pcbnew.B_Cu) and s.GetShape()==pcbnew.SHAPE_T_POLY:
        q=place.poly(s.GetPolyShape()); q=__import__('shapely').affinity.translate(q,-O,-O)
        if q.intersects(ring.difference(Point(CC).buffer(7.05,64))): bad.append(('gold or pattern',[round(v,1) for v in q.bounds]))
for z in b.Zones():
    q=__import__('shapely').affinity.translate(place.poly(z.GetFilledPolysList(z.GetLayer())),-O,-O)
    if q.intersects(ring): bad.append(('GND plane',b.GetLayerName(z.GetLayer())))
for t in TR:
    if LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(T(t.GetWidth())/2).intersects(ring) and t.GetNetname() not in own|{'3V3','GND'}: bad.append((t.GetNetname(),xy(t.GetStart())))
ok('within 25.3 mm of the cage axle only the windings, the two sensors and their wires',not bad,bad[:4])
rg=[__import__('shapely').affinity.translate(place.poly(s.GetPolyShape()),-O,-O) for s in b.GetDrawings() if s.GetLayer()==pcbnew.B_Cu and s.GetShape()==pcbnew.SHAPE_T_POLY]; u=unary_union(rg); fr=unary_union([__import__('shapely').affinity.translate(place.poly(s.GetPolyShape()),-O,-O) for s in b.GetDrawings() if s.GetLayer()==pcbnew.F_Cu and s.GetShape()==pcbnew.SHAPE_T_POLY])
circ=Point(CC).buffer(25.65,256).exterior; o=[circ.difference(g.buffer(.001)).length for g in(fr,u)]; ok('the gold ring round the motor is open on both sides, so that no current can turn in it',min(o)>.5,'open front %.1f mm, back %.1f mm'%tuple(o))
# ---- sensors
S=Y.COIL['sensors']; HP={p['value']:p for p in d.PARTS if p['kind']=='HALL'}; ctr=lambda r:xy(F[r].GetPosition())
for v,k in(('cage A, DRV5055A3','HALL_A'),('cage B, DRV5055A3','HALL_B')):
    p=HP[v]; e=math.dist(uv(*ctr(p['ref'])),S[k]['at']); pc=uv(*np.mean([xy(a.GetPosition()) for a in F[p['ref']].Pads()],0)); a=[uv(*xy(q.GetPosition())) for q in F[p['ref']].Pads() if q.GetNumber() in '12']; dr=math.degrees(math.atan2(a[1][1]-a[0][1],a[1][0]-a[0][0]))%180; w=S[k]['radial_deg']%180
    near=min(LineString(c).distance(unary_union([q['poly'] for q in p['pads']]))-.075 for c in wind['L2']); ok('%s: %.3f mm from its place (limit 0.1), long side along the radius (%.1f, wanted %d), %.2f mm from the winding'%(k,e,dr,w,near),e<=.1 and min(abs(dr-w),180-abs(dr-w))<1 and near>=.2)
nb={x['name']:(x['x'],x['y']) for x in Y.G['back_parts']+Y.G['dial_back_parts']}; e1=math.dist(uv(*ctr(HP['minute mark, DRV5055A1']['ref'])),nb['HALL_MIN']); q=HP['hour mark, DRV5055A1']; e2=math.dist(q['xy'],nb['HALL_HOUR']); ok('HALL_MIN %.3f mm and HALL_HOUR %.3f mm from their places'%(e1,e2),max(e1,e2)<=.1)
# ---- parts
front=[p['ref'] for p in d.PARTS if p['side']!='B' and p['kind'] not in('PIL','COIL')]; ok('every part is on the back',not front and all(F[p['ref']].GetLayer()==pcbnew.B_Cu for p in d.PARTS if p['kind'] not in('PIL','COIL')),front)
P=lambda r,k:[a.GetNetname() for a in F[r].Pads() if a.GetNumber()==str(k)]; N=lambda r,*k:[P(r,q)[0] for q in k]; ref=lambda k,m='':[p['ref'] for p in d.PARTS if p['mpn'].startswith(k) and m in p['value']]
u=ref('DRV8833')[0]; ok('DRV8833: 2 4 = A2 A1, 5 7 = B2 B1, sense pins to GND, VM = 3V3M',N(u,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16)==['MOT_SLEEP','MOT_A2','GND','MOT_A1','MOT_B2','GND','MOT_B1','MOT_FAULT','MOT_BIN1','MOT_BIN2','VCP','3V3M','GND','VINT','MOT_AIN2','MOT_AIN1'])
ok('DRV5055: 1 supply, 2 out, 3 GND, on all four',[N(p['ref'],1,2,3) for p in d.PARTS if p['kind']=='HALL']==[['3V3','HALL_A','GND'],['3V3','HALL_B','GND'],['3V3','HALL_MIN','GND'],['3V3_DIAL','HOUR_DIAL','GND_DIAL']])
u=ref('RV-3032')[0]; ok('RV-3032-C7: 1 capacitor, 2 SDA, 3 INT, 4 5 GND, 6 supply, 7 free, 8 SCL',N(u,1,2,3,4,5,6,8)==['VBACKUP','I2C_SDA','RTC_INT','GND','GND','3V3','I2C_SCL'])
a=[ [*N(r,1,2,3,5)] for r in ref('AP2112K')]; ok('two regulators: one for the brain, one only for the motor',a==[['5V0','GND','5V0','3V3'],['5V0','GND','5V0','3V3M']])
ok('USB-C: D+ on A6 B6, D- on A7 B7, 5.1k on each CC',set(P('J1','A6')+P('J1','B6'))=={'USB_DP'} and set(P('J1','A7')+P('J1','B7'))=={'USB_DM'} and {tuple(N(p['ref'],1,2)) for p in d.PARTS if p['value']=='5.1k'}=={('CC1','GND'),('CC2','GND')})
ok('SMF5.0A: cathode (1) on 5V0',N('D1',1,2)==['5V0','GND']); s3=[p['ref'] for p in d.PARTS if p['kind']=='S3'][0]; ok('ESP32-S3: every pin as in design.py',all((P(s3,p)[0] or None)==d.GPIO[x] for p,x in d.S3PIN.items()))
rs=collections.defaultdict(list); [rs[frozenset(N(p['ref'],1,2))].append(p['value']) for p in d.PARTS if p['kind']=='R']; ok('motor asleep at power-on (100k to GND), I2C 4.7k, 100 ohm and 1k before the pillars',rs[frozenset(('MOT_SLEEP','GND'))]==['100k'] and rs[frozenset(('I2C_SDA','3V3'))]==rs[frozenset(('I2C_SCL','3V3'))]==['4.7k'] and rs[frozenset(('3V3','3V3_PIL'))]==['100R'] and rs[frozenset(('HOUR_PIL','HALL_HOUR'))]==['1k'])
pil=[[(p['value'],p['xy']) for p in d.PARTS if p['kind']=='PIL' and p['on']==o] for o in('main','dial')]; ok('the pillars with wires stand at the same places on both boards: '+', '.join(a for a,_ in pil[0]),[x for _,x in pil[0]]==[x for _,x in pil[1]])
adc={'HALL_A','HALL_B','HALL_MIN','HALL_HOUR'}; ok('the four sensors are on ADC1 (GPIO 1-10)',adc=={d.GPIO[g] for g in range(1,11) if d.GPIO[g] in adc})
wd=collections.defaultdict(collections.Counter); [wd[t.GetNetname()].update({round(T(t.GetWidth()),2):T(t.GetLength())}) for t in TR]
for n in('VBUS','5V0','3V3','3V3M','MOT_A1','MOT_A2','MOT_B1','MOT_B2','VBACKUP','USB_DP','USB_DM'): print('   ',n,{k:round(v,1) for k,v in sorted(wd[n].items())},'vias',sum(v.GetNetname()==n for v in VI))
print('NG',ng); raise SystemExit(ng>0)
