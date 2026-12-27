# RETRO GEARTRAIN 720: the one list of parts and wires. Schematic, placement and checks are all made from it
# Places are millimetres on the main board or the dial, seen from the front, 0,0 = the centre axle. All parts sit on the back
# USB-C, 3.3 V and the ESP32-S3 come from my RETRO GIANT 68K. The motor, its driver and the sensors are new
import math, json
import layout as Y
NAME='retro-geartrain-720'; TITLE='RETRO GEARTRAIN 720'; DATE='2026-12-28'; REV='0.1'; L='GearParts'
R3='Resistor_SMD:R_0603_1608Metric'; C3='Capacitor_SMD:C_0603_1608Metric'; C8='Capacitor_SMD:C_0805_2012Metric'
S23='Package_TO_SOT_SMD:SOT-23'; S5='Package_TO_SOT_SMD:SOT-23-5'; S6='Package_TO_SOT_SMD:SOT-23-6'; TPF='TestPoint:TestPoint_Pad_D1.5mm'
M=lambda x,y: Y.at('main',x,y); DL=lambda x,y: Y.at('dial',x,y)
PARTS=[]; _n={}; _g=['']
def G(t): _g[0]=t
def add(pre,lib,sym,val,fp,pins,block,pos=None,rot=0,side='B',kind=None,mpn='',ref=None,nobom=False,on='main'):
    if not ref: _n[pre]=_n.get(pre,0)+1; ref=f'{pre}{_n[pre]}'
    PARTS.append(dict(ref=ref,lib=lib,sym=sym,value=val,fp=fp,pins={str(k):v for k,v in pins.items()},block=block,xy=pos,pos=(M if on=='main' else DL)(*pos),rot=rot,side=side,kind=kind or pre,mpn=mpn,nobom=nobom,grp=_g[0],on=on)); return ref
RM={'1k':'RC0603FR-071KL','4.7k':'RC0603FR-074K7L','10k':'RC0603FR-0710KL','5.1k':'RC0603FR-075K1L','100k':'RC0603FR-07100KL','100R':'RC0603FR-07100RL'}
CM={'100n':('C0603C104K4RACTU',C3),'1u':('CL10B105KA8NNNC',C3),'2.2u 16V':('CL10A225KO8NNNC',C3),'10n':('CC0603KRX7R9BB103',C3),'10u 10V':('CC0805KRX5R6BB106',C8)}
def R(v,a,b,bl,xy,rot=0,on='main'): return add('R','Device','R',v,R3,{1:a,2:b},bl,xy,rot,mpn=RM[v],on=on)
def C(v,a,bl,xy,rot=0,b='GND',on='main'): return add('C','Device','C',v,CM[v][1],{1:a,2:b},bl,xy,rot,mpn=CM[v][0],on=on)
# ==== power ====
K='PWR'
G('USB-C input (5 V): ESD, PTC and surge protection. There is no battery. The socket looks to the back, into the strap')
add('J','Connector','USB_C_Receptacle_USB2.0_16P','USB-C, vertical',L+':USB_C_GCT_USB4145-03-0230-C',{**{a:'GND' for a in('A1','A12','B1','B12','S1')},**{a:'VBUS' for a in('A4','A9','B4','B9')},'A5':'CC1','B5':'CC2','A6':'USB_DP','B6':'USB_DP','A7':'USB_DM','B7':'USB_DM','A8':None,'B8':None},K,(22,22),0,kind='USB',mpn='USB4145-03-0230-C')
R('5.1k','CC1','GND',K,(17.2,27.6),0); R('5.1k','CC2','GND',K,(26.4,27.6),180)
add('U','Power_Protection','USBLC6-2SC6','USBLC6-2SC6',S6,{1:'USB_DP',6:'USB_DP',3:'USB_DM',4:'USB_DM',2:'GND',5:'VBUS'},K,(10.6,22.4),0,kind='IC',mpn='USBLC6-2SC6')
add('F','Device','Polyfuse','PTC 1.1A 16V','Fuse:Fuse_1812_4532Metric',{1:'VBUS',2:'5V0'},K,(33.6,22),0,kind='F',mpn='MF-MSMF110/16X-2')
add('D','Diode','SMF5V0A','SMF5.0A','Diode_SMD:D_SMF',{1:'5V0',2:'GND'},K,(41.6,22),0,kind='DP',mpn='SMF5.0A')
C('10u 10V','5V0',K,(41.6,18.4),0)
G('3.3 V for the brain and the sensors')
add('U','Regulator_Linear','AP2112K-3.3','AP2112K-3.3',S5,{1:'5V0',2:'GND',3:'5V0',4:None,5:'3V3'},K,(26,37),180,kind='IC',mpn='AP2112K-3.3TRG1')
C('1u','5V0',K,(31.0,37.6),90); C('10u 10V','3V3',K,(21.4,37.6),90)
G('3.3 V only for the motor, so that its current does not shake the sensors')
add('U','Regulator_Linear','AP2112K-3.3','AP2112K-3.3',S5,{1:'5V0',2:'GND',3:'5V0',4:None,5:'3V3M'},K,(-51.0,-22.0),180,kind='IC',mpn='AP2112K-3.3TRG1')
C('1u','5V0',K,(-46.4,-18.2),0); C('10u 10V','3V3M',K,(-56.6,-22.0),90)
# ==== the brain ====
K='MCU'; S3=(-24.0,37.0)
GPIO={0:'BOOT',1:None,2:None,3:None,4:'HALL_A',5:'HALL_B',6:'HALL_MIN',7:'HALL_HOUR',8:None,9:'CROWN_A',10:'CROWN_B',11:'CROWN_S',12:None,13:'MOT_AIN1',14:'MOT_FAULT',15:None,16:None,17:None,18:None,21:'MOT_SLEEP',47:'MOT_BIN1',48:'MOT_BIN2',
 19:'USB_DM',20:'USB_DP',38:'RTC_INT',39:'I2C_SDA',40:'I2C_SCL',41:None,42:None,45:None,46:None,43:'UART_TX',44:'UART_RX',35:None,36:None,37:None}
GPIO[12]='MOT_AIN2'
S3PIN={4:4,5:5,6:6,7:7,8:15,9:16,10:17,11:18,12:8,13:19,14:20,15:3,16:46,17:9,18:10,19:11,20:12,21:13,22:14,23:21,24:47,25:48,26:45,27:0,28:35,29:36,30:37,31:38,32:39,33:40,34:41,35:42,36:44,37:43,38:2,39:1}
G('ESP32-S3 (GPIO 35-37 are used inside the module by the PSRAM). No radio is used. GPIO 3, 45 and 46 are left alone: they matter at reset')
add('U','RF_Module','ESP32-S3-WROOM-1','ESP32-S3-WROOM-1-N16R8',L+':ESP32-S3-WROOM-1_no_radio',{1:'GND',40:'GND',41:'GND',2:'3V3',3:'EN',**{p:GPIO[g] for p,g in S3PIN.items()}},K,S3,180,kind='S3',mpn='ESP32-S3-WROOM-1-N16R8')
C('10u 10V','3V3',K,(-9.6,46.6),180); C('100n','3V3',K,(-9.8,43.6),180)
R('10k','3V3','EN',K,(-9.8,41.4),180); C('1u','EN',K,(-9.8,39.2),180); R('10k','3V3','BOOT',K,(-40.4,22.4),0)
G('BOOT and EN (only to write the first firmware). Test points')
for n,p in(('BOOT',(-50,24)),('EN',(-50,32))): add('SW','Switch','SW_Push',n,'Button_Switch_SMD:SW_SPST_TL3342',{1:n,2:'GND'},K,p,0,kind='TACT',mpn='TL3342F160QG')
for i,n in enumerate(('5V0','3V3','3V3M','GND','UART_TX','UART_RX')): add('TP','Connector','TestPoint',n,TPF,{1:n},K,(-12.5+5*i,63.0),kind='TP',nobom=True)
# ==== time ====
K='TIME'
G('Clock chip and the capacitor that keeps it running without power (5.5 V type, charged to about 3 V by the chip itself)')
add('U','GearParts','RV-3032-C7','RV-3032-C7',L+':MicroCrystal_C7_3.2x1.5mm',{1:'VBACKUP',2:'I2C_SDA',3:'RTC_INT',4:'GND',5:'GND',6:'3V3',7:None,8:'I2C_SCL'},K,(-40,8),0,kind='IC',mpn='RV-3032-C7 TA-QC')
C('100n','3V3',K,(-40,4.4),0); R('4.7k','3V3','I2C_SDA',K,(-46.4,12.6),0); R('4.7k','3V3','I2C_SCL',K,(-46.4,14.8),0); R('10k','3V3','RTC_INT',K,(-46.4,17.0),0)
add('C','Device','C_Polarized','0.22F 5.5V',L+':Eaton_KR-5R5H_D11.5mm_P10mm',{1:'VBACKUP',2:'GND'},K,(-54,-4),0,kind='SCAP',mpn='KR-5R5H224-R')
G('The crown: a knob that also clicks')
add('SW','Device','RotaryEncoder_Switch','crown, 24 steps',L+':Bourns_PEC12R-2x17F-Sxxxx',{'A':'CROWN_A','B':'CROWN_B','C':'GND','S1':'CROWN_S','S2':'GND'},K,(70.4,2.5),180,kind='ENC',mpn='PEC12R-2217F-S0024')
for i,n in enumerate(('CROWN_A','CROWN_B','CROWN_S')): R('10k','3V3',n,K,(57.6,3.4-2.2*i-(0 if i<1 else .0)),180); C('10n',n,K,(57.6,-3.4-2.2*i),180)
# ==== motor ====
K='MOTOR'
G('Two bridges drive the two windings. The motor is the board itself: 10 magnets in the cage turn over it')
add('U','Driver_Motor','DRV8833PWP','DRV8833PWPR','Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm',{1:'MOT_SLEEP',2:'MOT_A2',3:'GND',4:'MOT_A1',5:'MOT_B2',6:'GND',7:'MOT_B1',8:'MOT_FAULT',9:'MOT_BIN1',10:'MOT_BIN2',11:'VCP',12:'3V3M',13:'GND',14:'VINT',15:'MOT_AIN2',16:'MOT_AIN1',17:'GND'},K,(-36,-24),180,kind='IC',mpn='DRV8833PWPR')
C('10n','VCP',K,(-43.0,-25.6),0,b='3V3M'); C('100n','3V3M',K,(-43.0,-23.4),0); C('10u 10V','3V3M',K,(-43.2,-29.4),0); C('2.2u 16V','VINT',K,(-43.0,-21.0),0)
R('10k','3V3','MOT_FAULT',K,(-36.0,-30.4),0); R('100k','MOT_SLEEP','GND',K,(-34.6,-18.0),0)
G('The windings: 16 turns, 10 poles, 0.15 mm wide, one unbroken track each. A on the front, B on the back')
add('L','Device','L','winding A, 11 ohm',L+':Winding_A',{1:'MOT_A1',2:'MOT_A2'},K,Y.CAGE,0,side='F',kind='COIL',nobom=True); add('L','Device','L','winding B, 11 ohm',L+':Winding_B',{1:'MOT_B1',2:'MOT_B2'},K,Y.CAGE,0,side='F',kind='COIL',nobom=True)
# ==== sensors ====
K='SENSE'; S=Y.COIL['sensors']; HALL='DRV5055A1xDBZxQ1'
def hall(n,net,xy,rot,mpn,v='3V3',g='GND',on='main'): add('U','Sensor_Magnetic',HALL,n,S23,{1:v,2:net,3:g},K,xy,rot,kind='HALL',mpn=mpn,on=on)
G('Two sensors read the magnets of the cage (60 electrical degrees apart), one reads the mark of the minute wheel')
rr=lambda deg: (-deg-90)%180      # turns the long side of a SOT-23 on the back into the direction deg
hall('cage A, DRV5055A3','HALL_A',tuple(S['HALL_A']['at']),rr(236)+180,'DRV5055A3QDBZR'); hall('cage B, DRV5055A3','HALL_B',tuple(S['HALL_B']['at']),rr(320)+180,'DRV5055A3QDBZR')
B_={b['name']:(b['x'],b['y']) for b in Y.G['back_parts']+Y.G['dial_back_parts']}
hall('minute mark, DRV5055A1','HALL_MIN',B_['HALL_MIN'],0,'DRV5055A1QDBZR')
C('100n','3V3',K,(-20.0,-70.2),0); C('100n','3V3',K,(22.6,-68.0),0); C('100n','3V3',K,(31.4,8.5),90)
G('The mark of the hour wheel is read on the dial, another board. Three of the five pillars carry its wires')
R('100R','3V3','3V3_PIL',K,(60.6,24.6),0); R('1k','HOUR_PIL','HALL_HOUR',K,(-60.4,24.4),0)
for n,i in(('GND',0),('3V3_PIL',1),('HOUR_PIL',2)): add('H','Mechanical','MountingHole_Pad','pillar '+n.split('_')[0],L+':Pillar_M3',{1:n},K,Y.PIL[i],0,side='F',kind='PIL',nobom=True)
for n,i in(('GND_DIAL',0),('3V3_DIAL',1),('HOUR_DIAL',2)): add('H','Mechanical','MountingHole_Pad','pillar on the dial '+n.split('_')[0],L+':Pillar_M3',{1:n},K,Y.PIL[i],0,side='F',kind='PIL',nobom=True,on='dial')
hall('hour mark, DRV5055A1','HOUR_DIAL',B_['HALL_HOUR'],270,'DRV5055A1QDBZR','3V3_DIAL','GND_DIAL','dial'); C('100n','3V3_DIAL',K,(-9.5,4.4),180,b='GND_DIAL',on='dial')
FID=[(-60.0,-34.0),(50.0,44.0)]                                        # two marks near the parts, on the back of the main board
PWR_FLAGS=['GND','VBUS','5V0','3V3_DIAL','GND_DIAL']
SRC_SYM=sorted({(p['lib'],p['sym']) for p in PARTS}); SRC_FP=sorted({p['fp'] for p in PARTS}|{'Fiducial:Fiducial_1mm_Mask2mm'})
for p in PARTS: p['lib']=L; p['fp']=L+':'+p['fp'].split(':')[1]
if __name__=='__main__': print(len(PARTS),'parts',sum(not p['nobom'] for p in PARTS),'on the parts list')
