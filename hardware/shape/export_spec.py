"""Numbers for the design AI -> ../data : geometry.json, panel.json, panel.dxf, coil.json, coil.dxf, art.json, test_vectors.json"""
import json, ezdxf, os
from tabs import *
from hw import *
import coil as CO
D='../data/'; os.makedirs(D,exist_ok=True)
rr=lambda r: [[round(x,3),round(y,3)] for x,y in list(r.coords)[:-1]]
def poly(p,tol=.005): p=p.simplify(tol); return dict(outline=rr(p.exterior),holes=[rr(h_) for h_ in p.interiors])
f3=lambda t: [round(float(v),4) for v in t]
EN=dict(main='main board',dial='dial',rotor='magnet plate of the cage',spider='front of the cage, second hand',tbridge='bridge of the cage',w75='third wheel, 75 teeth',w80='centre wheel, 80 teeth',w36='minute wheel, 36 teeth',w40='hour wheel, 40 teeth',hour='hour hand',minute='minute hand',railR='strap, right side',railL='strap, left side',**{f'p{k}{i}':f'pinion of the {w}, {t} teeth, layer {i}' for k,w,t in(('R','cage',10),('T','third wheel',10),('C','centre axle',12),('M','minute wheel',10)) for i in(1,2)},**{f'crown{i}':f'crown, layer {i}' for i in(1,2,3)},**{f'planet{i}':f'small wheel {i} of the window' for i in(1,2,3)},**{f'slat{i}':f'strap, cross plate {i}' for i in range(1,12)})
holes=dict(main=[dict(what='F623ZZ bearing',d=10.1,at=[f3(C),f3(R),f3(TT)]),dict(what='pillar M3',d=3.1,at=[f3(p) for p in PIL])],
 dial=[dict(what='F623ZZ bearing',d=10.1,at=[f3(C),f3(TT)]),dict(what='pillar M3',d=3.1,at=[f3(p) for p in PIL]),dict(what='cage bridge M3',d=3.1,at=[f3(p) for p in TB]),dict(what='minute wheel stud M3',d=3.1,at=[f3(Mx)])])
geo=dict(unit='mm',thickness=T,name='RETRO GEARTRAIN 720',
 frame='body frame: x right, y up along the dial, z towards the viewer. z=0 is the front face of the main board, 0,0 the centre axle. The body leans back 18 degrees.',
 note='outline/holes are in the own 2D frame of a piece. origin, x_axis, y_axis say where local (0,0), local x and local y are in the body frame. The board fills z0..z0+1.6 along x_axis cross y_axis. Pieces on an axle turn with it.',
 lean_deg=LEAN,floor=FLOOR,axles=dict(centre=f3(C),third=f3(TT),cage=f3(R),minute_wheel=f3(Mx)),
 gears=dict(router_diameter=2*RC,extra_axle_distance=OPEN,flank_relief_each=SLIM,pairs=[dict(name=nm,driver=pa,z1=za,driven=pb,z2=zb,module=(MC if k=='CM' else M),axle_distance=round(DIST[k],3)) for k,nm,pa,za,pb,zb in MESH],window=dict(teeth=ZR,planet=ZP,module=MP,orbit=ORBIT)),
 hole_list=holes,rail_slots=dict(on='main',x=[-(RAILX+T/2),RAILX+T/2],y=list(TABY),length=round(TABH+1.3,2),width=SLOTW),
 strap_slots=[dict(y=round(y,3),z=round(z,3),dir=[round(float(ty),5),round(float(tz),5)],length=round(STAB+1.3,2),width=SLOTW,plate=f'slat{i+1}') for i,(y,z,ty,tz) in enumerate(SLATS)],
 crown=dict(axis_yz=CROWN),
 pieces={n:dict(what=EN[n],**poly(p['poly']),origin=f3(p['o']),x_axis=[round(float(v),6) for v in p['a']],y_axis=[round(float(v),6) for v in p['b']],z0=p['z0'],axle=p.get('axle')) for n,p in PIECES.items()},
 jig=poly(JIG),
 bought_parts=[dict(name=x['name'],material=x['mat'],z=[round(x['z0'],2),round(x['z1'],2)],axle=x['axle'],centre=f3((x['poly'].centroid.x,x['poly'].centroid.y)),size=round(max(x['poly'].bounds[2]-x['poly'].bounds[0],x['poly'].bounds[3]-x['poly'].bounds[1]),2)) for x in HW],
 back_parts=[dict(name=n,x=round(x,3),y=round(y,3),dx=dx,dy=dy,height=h_) for n,x,y,dx,dy,h_ in BACK],
 dial_back_parts=[dict(name='HALL_HOUR',x=round(pol(*HOUR_MAG)[0],3),y=0.0,dx=2.9,dy=2.4,height=1.1)])
json.dump(geo,open(D+'geometry.json','w'),ensure_ascii=False,indent=0)
# ---- panel
# A bridge must meet enough board. At the notched edge of a crown plate it reaches 1.2 mm in; at a tooth it reaches 0.35 mm below the tip, where the tooth is wider
def reach(t):
    a,b,l,p,q,br=t; p,q=np.array(p.coords[0]),np.array(q.coords[0]); v=(q-p)/np.hypot(*(q-p)); w=br.area/l; e=lambda n: 1.2 if n.startswith('crown') else .35 if n in GEAR and w<1.6 else 0.
    return LineString([p-v*e(a),q+v*(e(b) if w>1.6 else 0)]).buffer(w/2,cap_style=2)
solid=unary_union([q.buffer(.004) for q in N.values()]+[t[5].buffer(.02) for t in TAB]+[reach(t) for t in TAB]).buffer(-.004); assert solid.geom_type=='Polygon',solid.geom_type
# slits thinner than 0.6 mm beside the bridges: no cutter gets in, so they are board
slits=[]
for rg in solid.interiors:
    v=Polygon(rg); o=v.buffer(-.3,join_style=2,mitre_limit=3).buffer(.3,join_style=2,mitre_limit=3); d_=v.difference(o.buffer(.002)); slits+=[k.buffer(.004) for k in(d_.geoms if hasattr(d_,'geoms') else [d_]) if k.area>.002]
solid=unary_union([solid]+slits); solid=Polygon(solid.exterior,[r for r in solid.interiors if Polygon(r).area>.15]); print('slits filled',len(slits),round(sum(k.area for k in slits),2),'mm2')
def newdoc(layers): d=ezdxf.new(units=4); [d.layers.add(l,color=c) for l,c in layers]; return d,d.modelspace()
doc,ms=newdoc((('EDGE',7),('DRILL',6),('PIECES',3),('BRIDGE',1),('BITES',5)))
R2=lambda ring_: [(round(x,4),round(y,4)) for x,y in ring_.simplify(.004).coords][:-1]
loops=0; drills=0
for rg in [solid.exterior]+list(solid.interiors):
    q=Polygon(rg); w=q.bounds; d_=w[2]-w[0]; rnd=abs(d_-(w[3]-w[1]))<.02 and abs(q.area-math.pi*d_*d_/4)<.03*q.area
    if rnd and d_<6.3 and rg is not solid.exterior: ms.add_circle(((w[0]+w[2])/2,(w[1]+w[3])/2),round(d_/2,3),dxfattribs=dict(layer='DRILL')); drills+=1
    else: ms.add_lwpolyline(R2(rg),close=True,dxfattribs=dict(layer='EDGE')); loops+=1
for n,q in P_.items(): ms.add_lwpolyline(R2(q.exterior),close=True,dxfattribs=dict(layer='PIECES'))
T2=[]; nb=0
for a,b,d_,p,q,br in TAB:
    ms.add_lwpolyline(R2(br.exterior),close=True,dxfattribs=dict(layer='BRIDGE')); v=np.array([q.x-p.x,q.y-p.y]); v/=np.hypot(*v); w=np.array([-v[1],v[0]]); hs=[]; tip=br.area/d_<1.6
    if not tip:
        for e,nm,s_ in((p,a,1),(q,b,-1)):
            if nm.startswith('frame'): continue
            for k in(-1,0,1): h_=np.array([e.x,e.y])+v*s_*.25+w*.85*k; ms.add_circle(h_,.25,dxfattribs=dict(layer='BITES')); hs.append(f3(h_)); nb+=1
    T2.append(dict(between=[a,b],kind='tooth tip, 1.0 wide, cut with nippers' if tip else '2.4 wide, snap',holes=hs,line=[f3((p.x,p.y)),f3((q.x,q.y))]))
doc.saveas(D+'panel.dxf')
json.dump(dict(unit='mm',size=[W_,H_],up='all pieces lie with their front side up: front = F.Cu. All parts sit on the other side (B.Cu) of main and dial.',place={n:dict(rotate_deg=J['place'][n][0],dx=round(J['place'][n][1],4),dy=round(J['place'][n][2],4)) for n in P_},place_note='panel point = rotate(local point) + (dx,dy)',bridges=T2,pieces={n:dict(bbox=f3(q.bounds),**poly(q)) for n,q in P_.items()}),open(D+'panel.json','w'),ensure_ascii=False,indent=0)
# ---- winding
c=CO.coils(); F_,K_=CO.shapes(c); mvp=lambda P: [[round(float(x+R[0]),4),round(float(y+R[1]),4)] for x,y in P]
cj=dict(unit='mm',frame='main board, local coordinates (0,0 = centre axle), seen from the front on both layers',track=CO.TRACK,pitch=CO.PITCH,turns=CO.NT,poles=CO.POLES,via=dict(pad=CO.VIA[0],drill=CO.VIA[1]),copper_um=35,ohm_each=round(1.72e-5*F_[0][1].length/(CO.TRACK*.035),1),
 phases={k:dict(layer=c[k]['layer'],track=mvp(np.vstack([c[k]['start'][::-1],c[k]['main'][1:],c[k]['end'][1:]])),via_at=mvp([c[k]['end'][-1]])[0],lead_other_layer=dict(layer=c[k]['cross_layer'],track=mvp(c[k]['cross']))) for k in 'AB'},
 sensors=dict(HALL_A=dict(at=f3(HA),radial_deg=236),HALL_B=dict(at=f3(HB),radial_deg=320),note='on B.Cu, long side of the SOT-23 along the radius, 60 electrical degrees apart'))
json.dump(cj,open(D+'coil.json','w'),indent=0)
doc,ms=newdoc((('F_CU',1),('B_CU',5),('VIA',3)))
for k in 'AB':
    for ly,tr in((c[k]['layer'],cj['phases'][k]['track']),(c[k]['cross_layer'],cj['phases'][k]['lead_other_layer']['track'])): ms.add_lwpolyline(tr,dxfattribs=dict(layer=ly.upper().replace('.','_'),const_width=CO.TRACK))
    ms.add_circle(cj['phases'][k]['via_at'],CO.VIA[0]/2,dxfattribs=dict(layer='VIA'))
doc.saveas(D+'coil.dxf')
# ---- printing and plating
from art import ART, perl, coilF, coilB, free as FREE, gf
A_={}
for (n,sd),v in ART.items():
    e={}
    for k in('cu','gold','silk'):
        g=v[k]
        if g is None or g.is_empty: continue
        if n=='main' and k=='cu': continue
        e[k]=[poly(q,.01) for q in(g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='Polygon' and q.area>.02]
    A_.setdefault(n,{})[{'f':'front','b':'back'}[sd]]=e
json.dump(dict(unit='mm',layers='gold = copper + open mask (ENIG). cu = copper under the mask, only decoration, tie it to nothing or to GND. silk = white print. back art is drawn as seen from the front, so mirror it when you look at the back.',main_front_perlage=dict(note='copper rings under the mask, r 1.35-1.75 and 0.6-0.95, on this grid, only where the board is free (25.6 mm clear of the cage axle, 0.5 mm clear of gold, not under the title box x -19..19, y 37.6..58)',centres=[f3(q.centroid.coords[0]) for q in perl[::2]]),pieces=A_),open(D+'art.json','w'),ensure_ascii=False,separators=(',',':'))
print('edge loops',loops,'drills',drills,'bridges',len(TAB),'bite holes',nb,'panel',W_,H_); [print(f,os.path.getsize(D+f)//1024,'KB') for f in('geometry.json','panel.json','panel.dxf','coil.json','coil.dxf','art.json')]
