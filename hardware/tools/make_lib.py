# Symbols and footprints. The standard ones are copied too, so they look the same in every version of KiCad. The windings, the pillars, the clock chip and the USB socket are drawn here
import os, shutil, copy, math, uuid, random
from sexp import *
import libinfo, design as d, layout as Y
OUT='../lib/'; PT=OUT+'GearParts.pretty/'; shutil.rmtree(PT,ignore_errors=True); os.makedirs(PT); S=Sym; N='from_my_earlier_boards/'
_R=random.Random(720); U=lambda:str(uuid.UUID(int=_R.getrandbits(128),version=4))
own=[]
def rtc():                               # RV-3032-C7, made from KiCad's symbol of the RV-8523-C3 (same maker)
    q=copy.deepcopy(libinfo.resolve('Timer_RTC','RV-8523-C3')); q[1]='RV-3032-C7'
    for p in find(q,'property'):
        if p[1]=='Value': p[2]='RV-3032-C7'
        if p[1]=='Datasheet': p[2]='https://www.microcrystal.com/en/products/real-time-clock-rtc-modules/rv-3032-c7'
        if p[1]=='Footprint': p[2]='GearParts:MicroCrystal_C7_3.2x1.5mm'
        if p[1]=='ki_description': p[2]='Real-time clock with temperature compensation, I2C, built-in crystal and charger for the backup capacitor'
        if p[1]=='ki_fp_filters': p[2]='MicroCrystal*C7*'
    MAP={'VDD':('VDD','6'),'~{INT_1}':('~{INT}','3'),'SCL':('SCL','8'),'SDA':('SDA','2'),'CLKOUT':('CLKOUT','7'),'~{INT_2}':('EVI','4'),'VSS':('VSS','5'),'VBACKUP':('VBACKUP','1')}
    for u in find(q,'symbol'):
        u[1]=u[1].replace('RV-8523-C3','RV-3032-C7'); keep=[]
        for e in u:
            if isinstance(e,list) and e and e[0]=='pin':
                n=find1(e,'name')[1]
                if n not in MAP: continue
                find1(e,'name')[1],find1(e,'number')[1]=MAP[n]
                if n=='~{INT_2}': e[1]=S('input'); a=find1(e,'at'); a[1],a[2],a[3]=-12.7,0,0
                if n=='VBACKUP': e[1]=S('passive')
            keep.append(e)
        u[:]=keep
    return q
for l,n in d.SRC_SYM:
    q=rtc() if n=='RV-3032-C7' else copy.deepcopy(libinfo.resolve(l,n))
    for p in find(q,'property'):
        if p[1]=='Footprint' and p[2] and not p[2].startswith('GearParts'): p[2]='GearParts:'+p[2].split(':')[-1]
    if n=='MountingHole_Pad':
        def fix(x):
            for e in x:
                if isinstance(e,list) and e: (e.__setitem__(1,S('passive')) if e[0]=='pin' else fix(e))
        fix(q)
    if n=='DRV8833PWP':                                                  # VINT is the chip's own regulator; the sense pins are only joined to GND here
        def kind(x):
            for e in x:
                if isinstance(e,list) and e:
                    if e[0]=='pin':
                        k=find1(e,'name')[1]
                        if k=='VINT': e[1]=S('power_out')
                        if k in('AISEN','BISEN'): e[1]=S('passive')
                    else: kind(e)
        kind(q)
    own.append(q)
open(OUT+'GearParts.kicad_sym','w').write(dump([S('kicad_symbol_lib'),[S('version'),S('20220914')],[S('generator'),S('kicad_symbol_editor')],*own])+'\n')
def take(l,n,new=None,nosilk=True,src=None,descr=None,mod=None):
    q=parse(open(src or f'/usr/share/kicad/footprints/{l}.pretty/{n}.kicad_mod').read())[0]; q[1]=new or n
    if nosilk: q=[x for x in q if not(isinstance(x,list) and x and str(x[0]).startswith('fp_') and x[0]!='fp_text' and find1(x,'layer')[1]=='F.SilkS')]
    q=[x for x in q if not(isinstance(x,list) and x and x[0]=='zone')]
    q=[x for x in q if not(isinstance(x,list) and x and x[0]=='clearance')]      # the rules of the board count
    if descr: find1(q,'descr')[1]=descr
    if mod: q=mod(q) or q
    open(PT+(new or n)+'.kicad_mod','w').write(dump(q)+'\n')
ln=lambda x1,y1,x2,y2,ly,w:[S('fp_line'),[S('start'),x1,y1],[S('end'),x2,y2],[S('stroke'),[S('width'),w],[S('type'),S('solid')]],[S('layer'),ly],[S('tstamp'),S(U())]]
rect=lambda x0,y0,x1,y1,ly,w:[ln(*a,ly,w) for a in ((x0,y0,x1,y0),(x1,y0,x1,y1),(x1,y1,x0,y1),(x0,y1,x0,y0))]
tx=lambda k,v,x,y,s=1:[S('fp_text'),S(k),v,[S('at'),x,y],[S('layer'),'F.Fab'],[S('effects'),[S('font'),[S('size'),s,s],[S('thickness'),s*.15]]],[S('tstamp'),S(U())]]
def pad(n,t,shape,x,y,w,h,layers,drill=None,extra=()): return [S('pad'),n,S(t),S(shape),[S('at'),x,y],[S('size'),w,h]]+([[S('drill'),*drill]] if drill else [])+[[S('layers'),*layers],*extra,[S('tstamp'),S(U())]]
FCM,SMD=('F.Cu','F.Mask'),('F.Cu','F.Paste','F.Mask')
def fp(n,desc,body,attr=('smd',),ty=1.2): open(PT+n+'.kicad_mod','w').write(dump([S('footprint'),n,[S('version'),S('20221018')],[S('generator'),S('pcbnew')],[S('layer'),'F.Cu'],[S('descr'),desc],[S('attr'),*[S(a) for a in attr]],tx('reference','REF**',0,-ty),tx('value',n,0,ty),*body])+'\n')
HAND=('exclude_from_pos_files','exclude_from_bom'); ART=('board_only','exclude_from_pos_files','exclude_from_bom')
model=lambda n,o=(0,0,0),r=(0,0,0):[S('model'),n if n.startswith('$') else '${KIPRJMOD}/lib/GearParts.3dshapes/'+n+'.wrl',[S('offset'),[S('xyz'),*o]],[S('scale'),[S('xyz'),1,1,1]],[S('rotate'),[S('xyz'),*r]]]
def winding(k):    # one unbroken copper line of the winding, between two pads. The pads are joined by it on purpose (a net tie)
    p=Y.COIL['phases'][k]; ly=p['layer']; q=lambda P:[(round(x-Y.CAGE[0],4),round(-(y-Y.CAGE[1]),4)) for x,y in P]; T=q(p['track']); v=q([p['via_at']])[0]
    b=[pad('1','smd','circle',*T[0],.3,.3,(ly,)),pad('2','thru_hole','circle',*v,.6,.6,('*.Cu',),(.3,))]+[ln(*a,*c,ly,.15) for a,c in zip(T,T[1:]) if math.dist(a,c)>.002]
    fp(f'Winding_{k}',f'Motor winding {k}: 16 turns, 10 poles, track 0.15 mm, one line of {sum(math.dist(a,c) for a,c in zip(T,T[1:]))/1000:.2f} m on {ly}. Origin = axle of the cage. Pad 1 = outer end, pad 2 = via at the inner end',[[S('net_tie_pad_groups'),'1,2'],*b],HAND,28)
def pillar():
    fp('Pillar_M3','Plated hole of 3.1 mm with a gold ring on both sides, for a metal pillar M3 x 15 mm (Harwin R30-1011502) that also carries a wire',[pad('1','thru_hole','circle',0,0,7.2,7.2,('*.Cu','*.Mask'),(3.1,))]+[[S('fp_circle'),[S('center'),0,0],[S('end'),3.7,0],[S('stroke'),[S('width'),.05],[S('type'),S('solid')]],[S('fill'),S('none')],[S('layer'),l],[S('tstamp'),S(U())]] for l in('F.CrtYd','B.CrtYd')],HAND,4.6)
def usb():         # GCT USB4145-03-0230-C, numbers of the maker's recommended layout (tolerance 0.05 mm)
    from usb4145 import PADS,PEGS,STAKES,BODY
    b=[pad(n,'smd','rect',x,y,w,h,SMD) for n,x,y,w,h in PADS]+[pad('','np_thru_hole','oval' if abs(w-h)>.001 else 'circle',x,y,w,h,('*.Cu','*.Mask'),((S('oval'),w,h) if abs(w-h)>.001 else (w,))) for x,y,w,h in PEGS]
    b+=[pad('S1','thru_hole','oval',x,y,pw,ph,('*.Cu','*.Mask'),(S('oval'),w,h)) for x,y,w,h,pw,ph in STAKES]; X,Z=BODY[0]/2,BODY[1]/2
    fp('USB_C_GCT_USB4145-03-0230-C','USB-C receptacle, USB 2.0, 16 contacts, vertical, 7.46 mm high, shell stakes of 2.30 mm for boards of 1.6 mm. GCT USB4145-03-0230-C',b+rect(-X,-Z,X,Z,'F.Fab',.1)+rect(-5.3,-2.75,5.3,2.75,'F.CrtYd',.05)+[model('USB4145')],('smd',),3.4)
def rv3032():      # Micro Crystal C7 package, pads 0.5 x 0.8 mm, pitch 0.9, rows 1.2 apart
    b=[pad(str(i+1),'smd','rect',-1.35+.9*i,.6,.5,.8,SMD) for i in range(4)]+[pad(str(8-i),'smd','rect',-1.35+.9*i,-.6,.5,.8,SMD) for i in range(4)]
    fp('MicroCrystal_C7_3.2x1.5mm','Micro Crystal C7 ceramic package, 3.2 x 1.5 x 0.8 mm, 8 pads, pitch 0.9 mm',b+rect(-1.6,-.75,1.6,.75,'F.Fab',.1)+rect(-1.85,-1.25,1.85,1.25,'F.CrtYd',.05)+[model('RV3032')],('smd',),2)
def scap(q):
    q=[x for x in q if not(isinstance(x,list) and x and x[0]=='model')]; q.append(model('KR-5R5H')); return q
def enc(q): q=[x for x in q if not(isinstance(x,list) and x and x[0]=='model')]; q.append(model('PEC12R-2217F')); return q
OWN={'Winding_A':lambda:winding('A'),'Winding_B':lambda:winding('B'),'Pillar_M3':pillar,'USB_C_GCT_USB4145-03-0230-C':usb,'MicroCrystal_C7_3.2x1.5mm':rv3032,
 'Eaton_KR-5R5H_D11.5mm_P10mm':lambda:take('Capacitor_THT','DX_5R5HxxxxU_D11.5mm_P10.00mm',new='Eaton_KR-5R5H_D11.5mm_P10mm',descr='Eaton KR-5R5H224-R, 0.22 F, 5.5 V, lying, 11.5 mm wide, 5.2 mm high, two flat pins 10 mm apart. From the footprint of the ELNA DX 5R5H, which has the same size',mod=scap),
 'Bourns_PEC12R-2x17F-Sxxxx':lambda:take('Rotary_Encoder','RotaryEncoder_Bourns_Horizontal_PEC12R-2x17F-Sxxxx',new='Bourns_PEC12R-2x17F-Sxxxx',mod=enc),
 'ESP32-S3-WROOM-1_no_radio':lambda:take('','ESP32-S3-WROOM-1_no_radio',src=N+'ESP32-S3-WROOM-1_no_radio.kicad_mod')}
for f in d.SRC_FP:
    l,n=f.split(':')
    if l=='GearParts': OWN[n]()
    else: take(l,n)
# ---- footprints that are only on the board, not in the schematic
def hole(n,dia,desc): fp(n,desc,[pad('','np_thru_hole','circle',0,0,dia,dia,('*.Cu','*.Mask'),(dia,))],ART)
for dia in(2.1,2.2,2.3,3.1): hole(f'Hole_{dia:g}mm',dia,f'Hole of {dia:g} mm without copper')
hole('Tooling_3mm',3.0,'Tooling hole on the frame')
fp('Pillar_free','Hole of 3.1 mm with a gold ring on both sides, for a pillar that carries no wire',[pad('','thru_hole','circle',0,0,7.2,7.2,('*.Cu','*.Mask'),(3.1,))],ART,4.6)
nb=sum(len(b_['holes']) for b_ in Y.P['bridges'])
fp('Bites',f'{nb} holes of 0.5 mm where the pieces break apart: three on the edge of each piece at each bridge that is broken by hand',[pad('','np_thru_hole','circle',round(x,3),round(Y.H-y,3),.5,.5,('*.Cu','*.Mask'),(.5,)) for b_ in Y.P['bridges'] for x,y in b_['holes']],ART)
open('../sym-lib-table','w').write('(sym_lib_table\n  (version 7)\n  (lib (name "GearParts")(type "KiCad")(uri "${KIPRJMOD}/lib/GearParts.kicad_sym")(options "")(descr "%s"))\n)\n'%d.TITLE)
open('../fp-lib-table','w').write('(fp_lib_table\n  (version 7)\n  (lib (name "GearParts")(type "KiCad")(uri "${KIPRJMOD}/lib/GearParts.pretty")(options "")(descr "%s"))\n)\n'%d.TITLE)
print(len(os.listdir(PT)),'footprints',len(own),'symbols')
