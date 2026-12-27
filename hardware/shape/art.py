"""What is printed and plated on every piece. Layers are shapely shapes in the piece's own coordinates:
cu   = copper left under the blue mask (reads as a lighter blue)
gold = mask open over copper, gold plated
silk = white print. A piece may have front ('f') and back ('b') art. Back art is drawn as seen from the front (x not mirrored)."""
from hw import *
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import coil as CO
SER=FontProperties(family='DejaVu Serif',weight='bold'); SAN=FontProperties(family='DejaVu Sans',weight='bold')
def text(s,h,fp=SAN,track=0.0):
    """capital height h mm, centred on 0,0"""
    out=[]; x=0
    for ch in s:
        if ch==' ': x+=h*.45; continue
        tp=TextPath((0,0),ch,size=100,prop=fp); ps=[Polygon(q) for q in tp.to_polygons() if len(q)>3]; ps.sort(key=lambda q:-q.area); g=Polygon()
        for q in ps: q=q.buffer(0); g=g.symmetric_difference(q)
        k=h/72.9; b=g.bounds; out.append(affinity.translate(affinity.scale(g,k,k,origin=(0,0)),x-b[0]*k,0)); x+=(b[2]-b[0])*k+h*(.16+track)
    g=unary_union(out); b=g.bounds; return affinity.translate(g,-(b[0]+b[2])/2,-h/2)
def bend(s,h,r,deg,fp=SAN,track=.05,inside=False):
    """text along a circle, centred at angle deg; inside=True reads from the bottom"""
    parts=[]; x=0; gl=[]
    for ch in s:
        if ch==' ': x+=h*.5; continue
        g=text(ch,h,fp); b=g.bounds; w=b[2]-b[0]; dy=0
        if ch in '·-': dy=0
        gl.append((affinity.translate(g,0,0),x+w/2)); x+=w+h*(.18+track)
    tot=x-h*(.18+track)
    for g,c in gl:
        a=(c-tot/2)/r
        if not inside: parts.append(affinity.rotate(affinity.translate(g,0,r),math.degrees(-a)+deg-90,origin=(0,0)))
        else: parts.append(affinity.rotate(affinity.translate(g,0,-r),math.degrees(a)+deg+90,origin=(0,0)))
    return unary_union(parts)
dot_fix=0.3
ART={}
def art(n,side='f',cu=None,gold=None,silk=None): ART[(n,side)]=dict(cu=cu,gold=gold,silk=silk)
def inset(p,d=.3): return p.buffer(-d,join_style=1)
# ---- wheels: gold both sides, tooth count left in blue
def wheel(n,label,r,h,rep=1,keep=0):
    p=PIECES[n]['poly']; t=unary_union([bend(label,h,r,90+360/rep*i) for i in range(rep)]) if label else Polygon()
    g=inset(p).difference(t); art(n,'f',gold=g); art(n,'b',gold=inset(p))
wheel('w75','75 TEETH · 8 TURNS AN HOUR',29.9,1.9,2); wheel('w80','80 TEETH · 1 TURN AN HOUR',32.0,1.9,2)
wheel('w36','36 · 3 HOURS',13.2,1.4,2); wheel('w40','40 TEETH · 12 HOURS',14.4,1.6,1)
for n in PIECES:
    if n[0]=='p' and n[1] in 'RTCM': wheel(n,'',0,0)
    if n.startswith('planet'): wheel(n,'',0,0)
def magring():
    p=PIECES['rotor']['poly']; g=inset(p).difference(ring(12.0,11.55)); return g
art('rotor','f',gold=magring()); art('rotor','b',gold=None,silk=unary_union([text('N' if i%2==0 else 'S',1.6).buffer(0) and affinity.translate(text('N' if i%2==0 else 'S',1.5),*pol(20.9,18+36*i)) for i in range(0)]) if 0 else None)
p=PIECES['spider']['poly']; tipb=Polygon([pol(17.6,86),pol(24.6,90),pol(17.6,94)])
art('spider','f',gold=inset(p).difference(tipb.buffer(.25)),silk=tipb.intersection(inset(p,.35))); art('spider','b',gold=inset(p))
# ---- hands
for n,L,w in(('hour',39.5,8.6),('minute',70,7.2)):
    p=PIECES[n]['poly']; art(n,'f',gold=inset(p)); art(n,'b',gold=inset(p))
# ---- dial
d=PIECES['dial']['poly']; safe=inset(d,.35)
def ray(r0,r1,a,w): return LineString([pol(r0,a),pol(r1,a)]).buffer(w/2,cap_style=2)
screws=unary_union([circ(3.6,p) for p in PIL+TB]+[circ(4.4,Mx),circ(6.8),circ(6.8,TT)])
rays=unary_union([ray(60.2,75.0,a,.55) for a in np.arange(0,360,1.5)])
gold=[ring(80-.4,80-1.2),ring(76.2,75.8),ring(59.9,59.4)]
for hr in range(12):
    a=90-30*hr
    if hr in(0,3,9): 
        t=text({0:'XII',3:'III',9:'IX'}[hr],7.4,SER); gold.append(affinity.translate(t,*pol({0:65.9,3:68.2,9:68.2}[hr],a)))
    elif hr==6: pass
    else:
        r0,r1=(62.2,69.4) if hr in(5,7) else (62.6,73.2)
        gold.append(Polygon([pol(r0,a-.55*70/r0*.7),pol(r1,a-1.25*70/r1),pol(r1,a+1.25*70/r1),pol(r0,a+.55*70/r0*.7)]))
gold.append(ring(25.55,25.0,R)); 
for s5 in range(12): gold.append(LineString([pol(26.0,90+30*s5,R),pol(28.0,90+30*s5,R)]).buffer(.42,cap_style=2))
gold+= [ring(6.7,6.2,TT),ring(6.7,6.2),ring(4.1,3.7,Mx)]
edges=safe.difference(inset(d,.9)).intersection(circ(59.2)).difference(circ(28.6,R)).difference(circ(17)).difference(circ(9.0,TT))   # thin gold line along the arms
gold.append(edges)
sil=[ray(77.0,78.4,6*k,.28) for k in range(60) if k%5]+[ray(76.8,78.6,30*k,.7) for k in range(12)]+[LineString([pol(26.2,6*k,R),pol(27.6,6*k,R)]).buffer(.12,cap_style=2) for k in range(60) if k%5]
g_=unary_union(gold).intersection(safe).difference(screws.difference(unary_union([ring(6.7,6.2,TT),ring(6.7,6.2),ring(4.1,3.7,Mx)])))
art('dial','f',cu=unary_union([rays,ring(16.5,7.2).intersection(unary_union([ray(7,17,a,.5) for a in np.arange(0,360,6)]))]).intersection(safe).difference(g_.buffer(.4)).difference(screws),gold=g_,silk=unary_union(sil).intersection(safe).difference(screws).difference(g_.buffer(.15)))
gb=unary_union([ring(80-.4,80-1.4),ring(25.6,25.0,R)]+[ring(3.4,1.75,p) for p in PIL]).intersection(safe)
art('dial','b',gold=gb)
tb_=PIECES['tbridge']['poly']; art('tbridge','f',gold=unary_union([inset(tb_,.35).difference(inset(tb_,.95)),ring(6.6,6.0,R)]).intersection(inset(tb_,.35)))
# ---- main board, front: the motor is the decoration
m=PIECES['main']['poly']; F_,K_=CO.shapes(CO.coils()); mv=lambda g: affinity.translate(g,*R)
coilF=mv(unary_union([l.buffer(CO.TRACK/2) for _,l in F_])); coilB=mv(unary_union([l.buffer(CO.TRACK/2) for _,l in K_]))
free=inset(m,.4).difference(circ(25.6,R)).difference(circ(7.2)).difference(circ(7.2,TT)).difference(unary_union([circ(4.0,p) for p in PIL])).difference(unary_union([box(s*31.8-2.2,y-6,s*31.8+2.2,y+6) for s in(-1,1) for y in TABY]))
perl=[]
for i in range(-22,23):
    for j in range(-26,27):
        c=(i*3.9+(1.95 if j%2 else 0),j*3.35)
        if math.hypot(*c)<78: perl+= [ring(1.75,1.35,c),ring(.95,.6,c)]
title=affinity.translate(text('RETRO',5.2,SER,.1),0,53.6); title2=unary_union([affinity.translate(text('GEARTRAIN',3.05,SER,.04),0,47.2),affinity.translate(text('720',4.4,SER,.06),0,41.0)])   # narrow on purpose: seen from the side the spokes still do not cover it
ttl=unary_union([title,title2])
gf=unary_union([ring(77.6,77.0),ring(25.9,25.4,R),ring(7.0,6.3),ring(7.0,6.3,TT),ring(6.9,6.2,R)]+[ring(3.6,1.75,p) for p in PIL]+[affinity.translate(box(-1.9,-5.6,1.9,5.6),s*31.8,y) for s in(-1,1) for y in TABY]+[ttl]).intersection(inset(m,.3))
art('main','f',cu=unary_union([unary_union(perl).intersection(free).difference(box(-19,37.6,19,58)).difference(gf.buffer(.5)),coilF]),gold=gf)
art('main','b',cu=coilB,gold=unary_union([ring(77.6,77.0),ring(25.9,25.4,R)]+[ring(3.6,1.75,p) for p in PIL]+[affinity.translate(box(-1.9,-5.6,1.9,5.6),s*31.8,y) for s in(-1,1) for y in TABY]).intersection(inset(m,.3)),
    silk=affinity.scale(unary_union([affinity.translate(text('haruka_apps 2026',2.4,SER,.05),0,56.0),affinity.translate(text('10:75 · 10:80 · 12:36 · 10:40',2.0),0,-8),affinity.translate(text('720 TURNS = 12 HOURS',2.0),0,-12)]),-1,1,origin=(0,0)))
# ---- strap
rl=PIECES['railR']['poly']; lines=unary_union([inset(rl,.5).difference(inset(rl,1.1))]); sl_=[LineString([(y-ty*4.0,z-tz*4.0),(y+ty*4.0,z+tz*4.0)]).buffer(2.3,cap_style=1) for y,z,ty,tz in SLATS]
gr=unary_union([lines]+sl_).intersection(inset(rl,.3)); art('railR','f',gold=gr); art('railR','b',gold=unary_union(sl_).intersection(inset(rl,.3))); art('railL','f',gold=unary_union(sl_).intersection(inset(rl,.3))); art('railL','b',gold=gr)
for i in range(NS):
    p=PIECES[f'slat{i+1}']['poly']; c=box(-13,-6.6,13,6.6).buffer(-1).buffer(1); side=unary_union([box(s*22-6.2,-6.6,s*22+6.2,6.6).buffer(-1).buffer(1) for s in(-1,1)]); side=side.difference(side.buffer(-.6)); tabs_=unary_union([box(RAILX+.2,-4.2,RAILX+T+.5,4.2),box(-RAILX-T-.5,-4.2,-RAILX-.2,4.2)])
    g=unary_union([c,side,tabs_]).intersection(inset(p,.3))
    if i==NS-1: g=unary_union([box(-20,-6.6,20,6.6).buffer(-1).buffer(1),tabs_]).intersection(inset(p,.3)).difference(text('haruka_apps',3.4,SER,.03))
    art(f'slat{i+1}','f',gold=g); art(f'slat{i+1}','b',gold=affinity.scale(g,-1,1,origin=(0,0)) if i==NS-1 else g)      # the name reads right on both sides
for i in(1,2,3): p=PIECES[f'crown{i}']['poly']; art(f'crown{i}','f',gold=inset(p,.3)); art(f'crown{i}','b',gold=inset(p,.3))
if __name__=='__main__': print(len(ART),'sides'); print({k:(None if v['gold'] is None else round(v['gold'].area)) for k,v in list(ART.items())[:6]})
