# Builds the KiCad 7 board: one panel of 250 x 445 mm, two layers, 39 pieces, held by 125 bridges
import sys, json, math, os, pcbnew
from pcbnew import ToMM, VECTOR2I
import design as d, place as q, layout as Y, fixed as fx
import route_prep                                                        # adds the short ends of the rule-drawn wires to fixed.SEG
import art, numpy as np
from shapely.geometry import Polygon, box, Point, LineString
from shapely.ops import unary_union
OUT='../'; NAME=d.NAME; rec=json.load(open(OUT+'symbol_records.json')); MM=lambda v:pcbnew.FromMM(float(v)); OX,OY=20.0,20.0
def V(x,y): return VECTOR2I(MM(round(float(OX+x),4)),MM(round(float(OY+y),4)))
F,B=pcbnew.F_Cu,pcbnew.B_Cu; FS,BS,FM,BM=pcbnew.F_SilkS,pcbnew.B_SilkS,pcbnew.F_Mask,pcbnew.B_Mask; E=pcbnew.Edge_Cuts
b=pcbnew.BOARD(); b.SetCopperLayerCount(2)
ds=b.GetDesignSettings(); ds.SetBoardThickness(MM(1.6)); ds.SetAuxOrigin(V(0,Y.H)); ds.SetGridOrigin(V(0,Y.H)); ds.m_TrackMinWidth=MM(.15); ds.m_ViasMinSize=MM(.6); ds.m_MinThroughDrill=MM(.2); ds.m_MinClearance=MM(.13); ds.m_CopperEdgeClearance=MM(.25); ds.m_HoleToHoleMin=MM(.25); ds.m_SilkClearance=0; ds.m_NetSettings.m_DefaultNetClass.SetClearance(MM(.15)); ds.m_HoleClearance=MM(.18); ds.m_MinResolvedSpokes=1
nets={}
def net(n):
    if n not in nets: i=pcbnew.NETINFO_ITEM(b,n); b.Add(i); nets[n]=i
    return nets[n]
LIB=OUT+'lib/GearParts.pretty'
def fpt(name,pos,rot=0,side='F',ref='',art_=False):
    f=pcbnew.FootprintLoad(LIB,name); f.SetFPID(pcbnew.LIB_ID('GearParts',name)); f.SetReference(ref); b.Add(f); f.SetPosition(V(*pos))
    if rot: f.SetOrientationDegrees(rot)
    if side=='B': f.Flip(V(*pos),False)
    f.Reference().SetVisible(False); f.Value().SetVisible(False)
    if art_: f.SetAttributes(f.GetAttributes()|pcbnew.FP_BOARD_ONLY|pcbnew.FP_EXCLUDE_FROM_BOM|pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    return f
for p in d.PARTS:
    f=fpt(p['fp'].split(':')[1],p['pos'],p['rot'],p['side'],p['ref']); f.SetValue(p['value']); r=rec[p['ref']]; f.SetPath(pcbnew.KIID_PATH('/'+r['sheet']+'/'+r['sym'])); f.SetProperty('Sheetname',r['sheetname']); f.SetProperty('Sheetfile',r['sheetfile'])
    if p['mpn']: f.SetProperty('MPN',p['mpn'])
    if p['nobom']: f.SetAttributes(f.GetAttributes()|pcbnew.FP_EXCLUDE_FROM_BOM|pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    for a in f.Pads():
        n=p['pins'].get(a.GetNumber())
        if n: a.SetNet(net(n))
nh=0
for n in('main','dial'):
    for p in Y.PIL[3:]: fpt('Pillar_free',Y.at(n,*p),ref=f'HOLE{(nh:=nh+1)}',art_=True)
# ---- the outline: the cut lines of the DXF, corner by corner. Round holes become drill holes
import ezdxf
D_=ezdxf.readfile('../data/panel.dxf').modelspace(); nl=0; PILP=[Y.at(n,*p) for n in('main','dial') for p in Y.PIL]
def ring(pts,layer=E,w=.05):
    p=[]
    for q_ in (V(*z) for z in pts):
        if not p or math.hypot(q_.x-p[-1].x,q_.y-p[-1].y)>=MM(.008): p.append(q_)
    while math.hypot(p[0].x-p[-1].x,p[0].y-p[-1].y)<MM(.008): p.pop()
    for a,c in zip(p,p[1:]+p[:1]): s=pcbnew.PCB_SHAPE(b); s.SetLayer(layer); s.SetWidth(MM(w)); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(a); s.SetEnd(c); b.Add(s)
for e in D_:
    if e.dxf.layer=='EDGE': ring([(p[0],Y.H-p[1]) for p in e.get_points()]); nl+=1
    elif e.dxf.layer=='DRILL':
        x,y,dia=e.dxf.center.x,Y.H-e.dxf.center.y,2*e.dxf.radius
        if min(math.dist((x,y),p) for p in PILP)>.05: fpt(f'Hole_{round(dia,1):g}mm',(x,y),ref=f'HOLE{(nh:=nh+1)}',art_=True)
fpt('Bites',(0,0),ref='BITES',art_=True); print('cut lines',nl,'round holes',nh)
# ---- wires and vias
J=json.load(open('route_best.json')); names=J['names']; LY={0:B,2:F}; ox,oy=J['ox'],J['oy']; cnt=0; vias=[]; TR=[]
def track(n,l,x0,y0,x1,y1,w):
    global cnt
    if math.dist((x0,y0),(x1,y1))<.004: return
    t=pcbnew.PCB_TRACK(b); t.SetStart(V(x0,y0)); t.SetEnd(V(x1,y1)); t.SetWidth(MM(w)); t.SetLayer(LY[l]); t.SetNet(net(n)); b.Add(t); cnt+=1; TR.append((x0,y0,x1,y1,w,l))
for l in open('route_best.txt'):
    a=l.split(); n=names[int(a[1])]
    if a[0]=='S': x0,y0,x1,y1,w=map(float,a[2:7]); track(n,int(a[7]),x0+ox,y0+oy,x1+ox,y1+oy,w)
    else: vias.append((float(a[2])+ox,float(a[3])+oy,n))
for n,l,x0,y0,x1,y1,w in fx.SEG: track(n,l,x0,y0,x1,y1,w)
for n,l,x0,y0,x1,y1,w in route_prep.OUTS:                                # the short ends: only as long as the router used them
    L=math.dist((x0,y0),(x1,y1)); u=((x1-x0)/L,(y1-y0)/L); far=0
    for a in open('route_best.txt'):
        a=a.split()
        if names[int(a[1])]!=n: continue
        for i in ((2,4) if a[0]=='S' else (2,)):
            if a[0]=='S' and int(a[7])!=l: continue
            dx,dy=float(a[i])+ox-x0,float(a[i+1])+oy-y0; t=dx*u[0]+dy*u[1]
            if abs(dx*u[1]-dy*u[0])<.2 and -.1<t<L+.2: far=max(far,t); hitp=(x0+dx,y0+dy)
    assert far>0,('not used',n); e=(x0+u[0]*far,y0+u[1]*far); track(n,l,x0,y0,*e,w); track(n,l,*e,*hitp,w)
M_=Y.shape('main'); inner=M_.buffer(-3).difference(Y.circ(27.5,Y.CAGE)).difference(Y.circ(8.5)).difference(Y.circ(8.5,Y.THIRD)).difference(unary_union([box(sx*31.8-3.4,min(y0,y1),sx*31.8+3.4,max(y0,y1)) for sx in(-1,1) for y0,y1 in((54,73),(-73,-54))]+[Y.circ(4.6,p) for p in Y.PIL]))
EN=np.array([(t_[i],t_[i+1]) for t_ in TR for i in(0,2)]); seen=[]; nv=0; VP=[]
for x,y,n in sorted(vias,key=lambda v:np.abs(EN-(v[0],v[1])).max(1).min()>.02):       # first the vias that end a wire, then loose ones that stitch the two planes, not closer than 14 mm
    loose=np.abs(EN-(x,y)).max(1).min()>.02
    if loose and not inner.contains(Point(q.uv(x,y))): continue
    if any(math.dist((x,y),s)<(14 if loose else .02) for s in seen): continue
    seen.append((x,y)); v=pcbnew.PCB_VIA(b); v.SetPosition(V(x,y)); v.SetDrill(MM(.3)); v.SetWidth(MM(.6)); v.SetNet(net(n)); b.Add(v); nv+=1; VP.append((x,y,n))
print('tracks',cnt,'vias',nv)
# ---- GND planes of the main board: the back between the parts, the front with the pattern
M_=Y.shape('main'); body=M_.buffer(-1.6).difference(Y.circ(26.3,Y.CAGE)).difference(Y.circ(7.25)).difference(Y.circ(7.25,Y.THIRD))
for sx in(-1,1):
    for y0,y1 in((55,72.4),(-72.4,-55)): body=body.difference(box(sx*31.8-2.6,y0,sx*31.8+2.6,y1))
goldF=Y.poly(Y.ART['pieces']['main']['front']['gold']); hit=unary_union([goldF.buffer(.5)]+[LineString([q.uv(x0,y0),q.uv(x1,y1)]).buffer(w/2+.45) for x0,y0,x1,y1,w,l in TR if l==2]+[Point(q.uv(x,y)).buffer(.75) for x,y,n in VP]+[Y.circ(4.3,p) for p in Y.PIL]+[Polygon([q.uv(*z) for z in k['poly'].exterior.coords]).buffer(.6) for p in d.PARTS if p['on']=='main' for k in p['pads'] if k['t']!='smd']+[box(-19,37.4,19,58)])
RG=art.rings(body.buffer(-.4),hit)
def zone(layer,n,g,holes=(),clr=.2):
    z=pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(net(n)); o=z.Outline(); o.NewOutline()
    for x,y in list(g.exterior.coords)[:-1]: c=V(x,y); o.Append(c.x,c.y)
    for h in list(g.interiors)+[h.exterior for h in holes]:
        hi=o.NewHole()
        for x,y in list(h.coords)[:-1]: c=V(x,y); o.Append(c.x,c.y,0,hi)
    z.SetLocalClearance(MM(clr)); z.SetMinThickness(MM(.2)); z.SetThermalReliefGap(MM(.2)); z.SetThermalReliefSpokeWidth(MM(.4)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z)
assert body.geom_type=='Polygon'; BP=Y.put('main',body.simplify(.01)); zone(B,'GND',BP); zone(F,'GND',BP,[Y.put('main',h) for h in RG]); print('pattern',len(RG)//2)
# ---- gold, copper under the mask, print
def shp(layer,w,kind): s=pcbnew.PCB_SHAPE(b); s.SetLayer(layer); s.SetWidth(MM(w)); s.SetShape(kind); return s
def geo(g,layer):
    n=0
    for g_ in (g.geoms if hasattr(g,'geoms') else [g]):
        if g_.is_empty or g_.geom_type!='Polygon' or g_.area<.004: continue
        ps=pcbnew.SHAPE_POLY_SET(); ps.NewOutline(); [ps.Append(MM(round(OX+x,4)),MM(round(OY+y,4))) for x,y in list(g_.exterior.coords)[:-1]]
        for h in g_.interiors: hi=ps.NewHole(0); [ps.Append(MM(round(OX+x,4)),MM(round(OY+y,4)),0,hi) for x,y in list(h.coords)[:-1]]
        ps.Fracture(pcbnew.SHAPE_POLY_SET.PM_FAST)
        for i in range(ps.OutlineCount()): one=pcbnew.SHAPE_POLY_SET(); one.AddOutline(ps.Outline(i)); s=shp(layer,0,pcbnew.SHAPE_T_POLY); s.SetFilled(True); s.SetPolyShape(one); b.Add(s); n+=1
    return n
sm=lambda g:g.simplify(.006); op=lambda g,r=.075:g.buffer(-r).buffer(r,4)
CU={k:op(unary_union([sm(art.G_[k]),sm(art.U_[k])]) if not art.U_[k].is_empty else sm(art.G_[k])) for k in 'FB'}       # one copper shape a side, without points that are too thin to etch
_h=unary_union([Point(x,Y.H-y).buffer(.25+.21) for b_ in Y.P['bridges'] for x,y in b_['holes']]); CU={k:op(g.difference(_h)) for k,g in CU.items()}      # copper stays 0.2 mm away from the breaking holes
GO={k:op(sm(art.G_[k]).intersection(CU[k])) for k in 'FB'}
print('copper',geo(sm(CU['F']),F),geo(sm(CU['B']),B),'gold',geo(sm(GO['F'].buffer(.04)),FM),geo(sm(GO['B'].buffer(.04)),BM),'print',geo(sm(art.S_['F']),FS))
exec(open('words.py').read())
b.Save(OUT+NAME+'.kicad_pcb'); print('saved')
