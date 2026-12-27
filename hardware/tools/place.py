# Puts every part in its place (with KiCad itself), so that pads, courtyards and overlaps are the real ones
import pcbnew, math, sys
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
import design as d, layout as Y
MM=lambda v:pcbnew.FromMM(float(v)); T=pcbnew.ToMM; LIBP='../lib/GearParts.pretty'
V=lambda x,y:pcbnew.VECTOR2I(MM(round(float(x),4)),MM(round(float(y),4)))
_b=pcbnew.BOARD(); _b.SetCopperLayerCount(2)
def poly(ps): return unary_union([Polygon([(T(ps.Outline(i).CPoint(k).x),T(ps.Outline(i).CPoint(k).y)) for k in range(ps.Outline(i).PointCount())]).buffer(0) for i in range(ps.OutlineCount())])
def load(name,pos,rot=0,side='F'):
    f=pcbnew.FootprintLoad(LIBP,name); _b.Add(f); f.SetPosition(V(*pos)); 
    if rot: f.SetOrientationDegrees(rot)
    if side=='B': f.Flip(V(*pos),False)
    return f
def pads(f):
    o=[]
    for a in f.Pads():
        ps=pcbnew.SHAPE_POLY_SET(); a.TransformShapeToPolygon(ps,pcbnew.F_Cu if a.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu,0,MM(.005))
        m=(1 if a.IsOnLayer(pcbnew.B_Cu) else 0)|(4 if a.IsOnLayer(pcbnew.F_Cu) else 0); p=a.GetPosition(); dr=a.GetDrillSize()
        k={pcbnew.PAD_ATTRIB_SMD:'smd',pcbnew.PAD_ATTRIB_PTH:'pth',pcbnew.PAD_ATTRIB_NPTH:'npth'}[a.GetAttribute()]
        o.append(dict(n=a.GetNumber(),t=k,mask=m,x=T(p.x),y=T(p.y),w=T(a.GetSize().x),h=T(a.GetSize().y),a=a.GetOrientation().AsDegrees(),shape=a.GetShape(),poly=poly(ps),drill=(T(dr.x),T(dr.y)),paste=a.IsOnLayer(pcbnew.F_Paste)))
    return o
def court(f,side='F'):
    f.BuildCourtyardCaches() if hasattr(f,'BuildCourtyardCaches') else None
    ps=f.GetPolyCourtyard(pcbnew.F_CrtYd if side=='F' else pcbnew.B_CrtYd) if hasattr(f,'GetPolyCourtyard') else f.GetCourtyard(pcbnew.F_CrtYd if side=='F' else pcbnew.B_CrtYd)
    return poly(ps) if ps.OutlineCount() else None
for p in d.PARTS:
    f=load(p['fp'].split(':')[1],p['pos'],p['rot'],p['side']); p['pads']=pads(f); c=court(f,p['side']) if p['kind']!='COIL' else None
    if p['kind']=='S3': u,v=d.S3; q=[d.M(u-9.8,v-13.4),d.M(u+9.8,v+13.1)]; c=box(min(q[0][0],q[1][0]),min(q[0][1],q[1][1]),max(q[0][0],q[1][0]),max(q[0][1],q[1][1]))   # no radio: only the body and the pads
    p['court']=c if c is not None else unary_union([a['poly'] for a in p['pads']])
def uv(x,y): return x-85.0,245.0-y
MAIN=Y.put('main',Y.shape('main')); DIAL=Y.put('dial',Y.shape('dial'))
if __name__=='__main__':
    err=[]; keep=[Y.put('main',g) for g in [Y.circ(25.95,Y.CAGE),Y.circ(7.2),Y.circ(7.2,Y.THIRD)]+[box(sx*31.8-3.3,min(y0,y1),sx*31.8+3.3,max(y0,y1)) for sx in(-1,1) for y0,y1 in((54.5,72.5),(-54.5,-72.5))]]
    for i,a in enumerate(d.PARTS):
        if a['kind'] in('COIL','PIL'): continue
        if a['kind']=='ENC': a['court']=unary_union([box(*d.M(66.3,6.6),*d.M(73.0,-6.6))]+[k['poly'] for k in a['pads']])       # body and pins; the shaft leaves the board
        bd=MAIN if a['on']=='main' else DIAL; c=a['court']; ctr=a['xy']
        if not bd.buffer(-.5).contains(c): err.append(('edge or hole',a['ref'],a['value'],ctr,round(c.difference(bd.buffer(-.5)).area,2)))
        if a['on']=='main' and a['kind']!='HALL':
            for k in keep:
                if k.intersection(c).area>.01: err.append(('kept free',a['ref'],a['value'],ctr,[round(v,1) for v in k.centroid.coords[0]]))
        for b in d.PARTS[i+1:]:
            if b['kind']=='COIL': continue
            if (a['side']==b['side'] or b['kind']=='PIL') and c.intersection(b['court']).area>.002: err.append(('overlap',a['ref'],a['value'],ctr,b['ref'],b['value'],b['xy'],[round(v,2) for v in c.intersection(b['court']).bounds]))
    print('parts',len(d.PARTS),'problems',len(err)); [print('  ',e) for e in err[:50]]
