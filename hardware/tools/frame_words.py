# words on the frame: every piece gets its name, as near as there is room. Places are searched for once and kept in frame_words.json
import json as J_, os as O_
from shapely import affinity
LABEL=dict(w75='THIRD WHEEL 75',w80='CENTRE WHEEL 80',w36='MINUTE WHEEL 36',w40='HOUR WHEEL 40',pR1='CAGE 10',pR2='CAGE 10',pT1='THIRD 10',pT2='THIRD 10',pC1='CENTRE 12',pC2='CENTRE 12',pM1='MINUTE 10',pM2='MINUTE 10',rotor='MAGNET PLATE',spider='CAGE FRONT',planet1='WINDOW 1',planet2='WINDOW 2',planet3='WINDOW 3',dial='DIAL',tbridge='CAGE BRIDGE',hour='HOUR HAND',minute='MINUTE HAND',main='MAIN BOARD',railR='STRAP RIGHT',railL='STRAP LEFT',crown1='CROWN 1',crown2='CROWN 2',crown3='CROWN 3',jig='GLUE JIG',**{f'slat{i}':f'SLAT {i}' for i in range(1,12)})
FREE=free.buffer(-.4).difference(unary_union([Point(x,y).buffer(2.4) for x,y in TOOL]+[Point(x,y).buffer(1.8) for x,y in FI]+[box(ORDERNO[0]-8.2,ORDERNO[1]-1.4,ORDERNO[0]+8.2,ORDERNO[1]+1.4)]))
if not O_.path.exists('frame_words.json'):
    from shapely.prepared import prep
    out={}; used=Polygon(); n_=0
    for n in sorted(LABEL,key=lambda n:Y.put(n,Y.shape(n)).area):
        P_=Y.put(n,Polygon(Y.shape(n).exterior)); best=None
        for h in(1.4,1.2,1.0):
            t=art.text(LABEL[n],h); bw=t.bounds[2]-t.bounds[0]; fr=FREE.difference(used); fr=prep(fr); x0,y0,x1,y1=P_.buffer(14).bounds
            for turn in range(0,180,15):
                T=art.onpanel(box(-bw/2,-h*.72,bw/2,h*.72),0,0,'F',turn)
                for x in np.arange(max(1,x0),min(Y.W-1,x1),.5):
                    for y in np.arange(max(1,y0),min(Y.H-1,y1),.5):
                        c=affinity.translate(T,x,y); ds_=P_.distance(c)
                        if ds_>9 or (best and ds_+turn*.004>=best[0]) : continue
                        if fr.contains(c): best=(ds_+turn*.004,x,y,h,turn)
            if best: break
        if best: out[n]=[round(float(v),2) for v in best[1:]]; used=used.union(art.onpanel(box(-bw/2,-best[3]*.72,bw/2,best[3]*.72),best[1],best[2],'F',best[4]).buffer(.3))
        else: print('no room for',n)
    J_.dump(out,open('frame_words.json','w'))
for n,(x,y,h,turn) in J_.load(open('frame_words.json')).items(): ftext(LABEL[n],x,y,h,turn)
