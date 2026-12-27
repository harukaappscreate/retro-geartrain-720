# print on the back of the main board and on the frame, marks and holes for the factory
PADB=unary_union([k['poly'].buffer(.25) for p in d.PARTS if p['on']=='main' for k in p['pads'] if k['mask']&1 and p['kind']!='COIL'])
SB=[art.S_['B']]
def back(t,x,y,h,turn=0): SB.append(art.onpanel(art.text(t,h),*d.M(x,y),'B',turn))
for i,t in enumerate(('5V','3V3','3V3 MOTOR','GND','TX','RX')): back(t,-12.5+5*i,60.4 if i!=2 else 65.4,1.0)
back('BOOT',-50,28.2,1.2); back('EN',-50,36.2,1.2); back('USB-C 5V',22,16.6,1.3); back('CROWN',61.5,-10.8,1.2)
back('HALL A',-20,-72.4,1.0); back('HALL B',23.4,-70.2,1.0); back('MINUTE MARK',27.5,5.2,1.0); back('0.22 F',-54,-11.4,1.2); back('+',-46.6,-1.2,1.6)
back('MOTOR DRIVER',-37,-33.2,1.1); back('NO RADIO IS USED',-24,20.8,1.0); back('github.com/harukaappscreate',0,-14.2+34,1.2)
B1=unary_union(SB).difference(PADB); print('back print',geo(sm(B1),BS))
free=box(0,0,Y.W,Y.H).difference(unary_union([Polygon([(p[0],Y.H-p[1]) for p in e.get_points()]) for e in D_ if e.dxf.layer=='EDGE' and Polygon([(p[0],p[1]) for p in e.get_points()]).area<9e4])).difference(unary_union([Y.put(n,Y.shape(n)).buffer(1.7) for n in Y.NAMES]))
TOOL=[(3.4,3.4),(246.6,3.4),(3.4,Y.H-3.4),(246.6,Y.H-3.4)]
for x,y in TOOL: assert free.contains(Point(x,y).buffer(1.5+.8)),('tooling',x,y); fpt('Tooling_3mm',(x,y),ref=f'TOOL{(nh:=nh+1)}',art_=True)
FI=[(9.0,3.0),(241.0,3.0),(9.0,Y.H-3.0)]
for i,(x,y) in enumerate(FI): assert free.contains(Point(x,y).buffer(1.6)),('mark',x,y); fpt('Fiducial_1mm_Mask2mm',(x,y),side='B',ref=f'FID{i+1}',art_=True)
for i,p in enumerate(d.FID): fpt('Fiducial_1mm_Mask2mm',d.M(*p),side='B',ref=f'FID{i+4}',art_=True)
FT=[]; ORDERNO=(125,3.0)
def ftext(t,x,y,h,turn=0):
    g=art.onpanel(art.text(t,h),x,y,'F',turn); bad=g.difference(free.buffer(-.35)).area
    if bad>0: print('text off the frame',t,round(bad,2),[round(v,1) for v in g.bounds])
    FT.append(g)
exec(open('frame_words.py').read())
print('frame print',geo(unary_union(FT),FS))
t=pcbnew.PCB_TEXT(b); t.SetText('WayWayWay'); t.SetLayer(FS); t.SetTextSize(VECTOR2I(MM(1.5),MM(1.5))); t.SetTextThickness(MM(.2)); t.SetPosition(V(*ORDERNO)); b.Add(t)
