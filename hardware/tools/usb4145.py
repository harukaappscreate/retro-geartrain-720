# GCT USB4145-03-0230-C: the maker's recommended layout (USB4145 rev A2, sheet 2/4, tolerance 0.05 mm)
# origin = middle of the part, seen from the side of the part, y down as in KiCad (row A is at the top)
X=[-2.75,-1.25,-.75,-.25,.25,.75,1.25,2.75]
A=['A1','A4','A5','A6','A7','A8','A9','A12']; B=['B12','B9','B8','B7','B6','B5','B4','B1']
PADS=[(n,x,-1.485,.3,1.15) for n,x in zip(A,X)]+[(n,x,1.485,.3,1.15) for n,x in zip(B,X)]      # name, x, y, w, h
PEGS=[(-4.0,0,.71,.71),(4.0,0,1.01,.71)]                                                       # a round hole and a slot
STAKES=[(sx*4.0,sy*1.43,1.1,.6,1.6,1.1) for sx in(-1,1) for sy in(-1,1)]                       # x, y, slot, pad
BODY=(8.94,3.16)
