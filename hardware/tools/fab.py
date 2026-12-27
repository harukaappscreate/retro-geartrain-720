# Files for the factory: Gerber, drill, positions, parts list
import subprocess,os,csv,shutil,glob,zipfile
from collections import OrderedDict
import design as d
P='../'; N=d.NAME; O=P+'manufacturing/'; shutil.rmtree(O,ignore_errors=True); os.makedirs(O+'gerber')
r=lambda *a:subprocess.run(['kicad-cli',*a],capture_output=True,text=True)
r('pcb','export','gerbers',P+N+'.kicad_pcb','-o',O+'gerber/','-l','F.Cu,B.Cu,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts','--use-drill-file-origin')
r('pcb','export','drill',P+N+'.kicad_pcb','-o',O+'gerber/','--format','excellon','--excellon-separate-th','--drill-origin','plot','--generate-map','--map-format','gerberx2')
r('pcb','export','pos',P+N+'.kicad_pcb','-o',O+N+'_positions.csv','--format','csv','--units','mm','--side','back','--use-drill-file-origin')
NOTES={'USB_C_GCT_USB4145-03-0230-C':'Vertical, shell stakes of 2.30 mm for a board of 1.6 mm','Bourns_PEC12R-2x17F-Sxxxx':'Through-hole. The shaft points away from the board, over its edge','Eaton_KR-5R5H_D11.5mm_P10mm':'Through-hole, lies flat. Mind the + sign','MicroCrystal_C7_3.2x1.5mm':'Clock chip with its own crystal inside'}
SRC={q['MPN']:q['Shop']+' '+q['Link'] for q in csv.DictReader(open('sources.csv'))}
MAKER={'USB4145':'GCT','PEC12R':'Bourns','RV-3032':'Micro Crystal','KR-5R5':'Eaton','DRV':'Texas Instruments','RC0603':'YAGEO','CC0':'YAGEO','USBLC6':'STMicroelectronics','MF-MSMF':'Bourns','SMF5':'Littelfuse','CL10':'Samsung Electro-Mechanics','AP2112':'Diodes Incorporated','ESP32':'Espressif','C0603C':'KEMET','TL3342':'E-Switch'}
g=OrderedDict()
for p in d.PARTS:
    if not p['nobom']: g.setdefault(('button' if p['kind']=='TACT' else p['value'].split(', ')[-1] if p['kind']=='HALL' else p['value'],p['fp'].split(':')[-1],p['mpn']),[]).append(p['ref'])
with open(O+N+'_bom.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['Refs','Qty','Value','Package','Manufacturer','MPN','Side','Source','Notes'])
    for (v,fp,m),x in g.items(): w.writerow([' '.join(x),len(x),v,fp,next(q for k,q in MAKER.items() if m.startswith(k)),m,'bottom',SRC[m],NOTES.get(fp,'')])
z=zipfile.ZipFile(O+N+'_gerbers.zip','w',zipfile.ZIP_DEFLATED); [z.write(x,os.path.basename(x)) for x in sorted(glob.glob(O+'gerber/*'))]; z.close()
for x in sorted(glob.glob(O+'**',recursive=True)):
    if os.path.isfile(x): print(os.path.getsize(x),x[len(O):])
