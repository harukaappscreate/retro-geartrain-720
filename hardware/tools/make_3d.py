# 3D shapes of four parts that KiCad has no model for, made from the numbers of the data sheets
import math
K=1/2.54; v='%.3f %.3f %.3f'
def solid(p,f,c): return "Shape { appearance Appearance { material Material { diffuseColor "+v%c+" specularColor .3 .3 .3 shininess .3 } } geometry IndexedFaceSet { solid FALSE coord Coordinate { point [ "+', '.join(v%tuple(q*K for q in a) for a in p)+" ] } coordIndex [ "+' '.join(' '.join(map(str,a))+' -1' for a in f)+" ] } }\n"
def box(x0,y0,z0,x1,y1,z1,c): return solid([(x,y,z) for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],c)
def cyl(x,y,r,z0,z1,c,n=28): q=[(x+r*math.cos(2*math.pi*i/n),y+r*math.sin(2*math.pi*i/n)) for i in range(n)]; return solid([(*a,z0) for a in q]+[(*a,z1) for a in q],[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],c)
def rod(x0,x1,y,z,r,c,flat=None,n=36):                                  # a rod along x; flat = height of the flat above the axis
    q=[(y+r*math.cos(2*math.pi*i/n),z+(min(flat,r*math.sin(2*math.pi*i/n)) if flat is not None else r*math.sin(2*math.pi*i/n))) for i in range(n)]
    return solid([(x0,*a) for a in q]+[(x1,*a) for a in q],[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],c)
def pill(w,h,z0,z1,c,n=10):                                              # a slot shape, w along x
    r=h/2; q=[(w/2-r+r*math.cos(a),r*math.sin(a)) for a in [math.pi*(i/n-.5) for i in range(n+1)]]+[(-w/2+r+r*math.cos(a),r*math.sin(a)) for a in [math.pi*(i/n+.5) for i in range(n+1)]]; m=len(q)
    return solid([(*a,z0) for a in q]+[(*a,z1) for a in q],[tuple(range(m))[::-1],tuple(range(m,2*m))]+[(i,(i+1)%m,m+(i+1)%m,m+i) for i in range(m)],c)
def ring(w,h,t,z0,z1,c,n=10):                                            # the same, hollow, wall t
    a=lambda w,h:[(w/2-h/2+h/2*math.cos(a),h/2*math.sin(a)) for a in [math.pi*(i/n-.5) for i in range(n+1)]]+[(-w/2+h/2+h/2*math.cos(a),h/2*math.sin(a)) for a in [math.pi*(i/n+.5) for i in range(n+1)]]
    o,q=a(w,h),a(w-2*t,h-2*t); m=len(o); P=[(*p,z) for z in(z0,z1) for r in(o,q) for p in r]; F=[]
    for i in range(m): j=(i+1)%m; F+=[(i,j,2*m+j,2*m+i),(m+j,m+i,3*m+i,3*m+j),(2*m+i,2*m+j,3*m+j,3*m+i),(j,i,m+i,m+j)]
    return solid(P,F,c)
S=(.70,.70,.72); BK=(.09,.09,.10); GO=(.85,.66,.25)
def save(n,s): open('../lib/GearParts.3dshapes/'+n+'.wrl','w').write('#VRML V2.0 utf8\n# RETRO GEARTRAIN 720, (c) 2026 haruka_apps, MIT License\n'+s)
# the footprints have y down, the models y up
save('USB4145',ring(8.94,3.16,.3,.1,7.46,S)+pill(8.2,2.4,.3,1.2,BK)+pill(6.6,.7,1.2,6.9,BK)+''.join(box(x-.4,y-.12,-2.3,x+.4,y+.12,1.0,S) for x in(-4,4) for y in(-1.43,1.43))+''.join(box(x-.11,.8*k,0,x+.11,1.845*k,.15,GO) if k>0 else box(x-.11,1.845*k,0,x+.11,.8*k,.15,GO) for k in(-1,1) for x in(-2.75,-1.25,-.75,-.25,.25,.75,1.25,2.75)))
save('RV3032',box(-1.6,-.75,.02,1.6,.75,.62,(.16,.16,.18))+box(-1.45,-.6,.62,1.45,.6,.8,(.80,.80,.82)))
save('KR-5R5H',cyl(5,0,5.75,.3,5.0,(.10,.16,.36),40)+cyl(5,0,5.0,5.0,5.05,S,40)+box(-.4,-.1,-3.0,.4,.1,1.0,S)+box(9.6,-.1,-3.0,10.4,.1,1.0,S))
Y=-2.5; save('PEC12R-2217F',box(-2.4,Y-6.25,3.3,-1.6,Y+6.25,16.7,S)+box(-1.6,Y-6.2,3.3,3.6,Y+6.2,16.6,BK)+rod(-7.4,-2.4,Y,10,3.5,S)+rod(-9.0,-7.4,Y,10,3.0,S)+rod(-14.0,-9.0,Y,10,3.0,S,1.5)+''.join(box(x-.4,y-.15,-3.5,x+.4,y+.15,4.0,GO) for x,y in((0,0),(0,-2.5),(0,-5),(2.5,0),(2.5,-5)))+''.join(box(2.7,y-.2,-3.5,4.3,y+.2,5,S) for y in(3.95,-8.95))+''.join(box(2.7,y-.2,0,3.6,y+1.6 if y<0 else y+.2,5,S) for y in(-8.95,)))
print('4 shapes')
