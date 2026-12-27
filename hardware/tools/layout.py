# The numbers of the shapes: where every piece lies on the panel. All from ../data (made by ../shape/export_spec.py)
# a piece's own millimetres (y up, seen from the front) -> panel millimetres (x right, y down, as in KiCad)
import json, math, os
import numpy as np
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union, transform
HERE=os.path.dirname(os.path.abspath(__file__)); DATA=os.path.join(HERE,'..','data')
G=json.load(open(DATA+'/geometry.json')); P=json.load(open(DATA+'/panel.json')); W,H=P['size']; ART=json.load(open(DATA+'/art.json')); COIL=json.load(open(DATA+'/coil.json'))
G['pieces']['jig']=dict(G['jig'],what='jig: holds the two layers of a pinion in line'); NAMES=list(P['pieces'])
def _rot(n): a=math.radians(P['place'][n]['rotate_deg']); return math.cos(a),math.sin(a),P['place'][n]['dx'],P['place'][n]['dy']
def at(n,x,y): c,s,dx,dy=_rot(n); return float(c*x-s*y+dx),float(H-(s*x+c*y+dy))
def put(n,g): c,s,dx,dy=_rot(n); return transform(lambda x,y:(c*np.asarray(x)-s*np.asarray(y)+dx,H-(s*np.asarray(x)+c*np.asarray(y)+dy)),g)
def shape(n): g=G['pieces'][n]; return Polygon(g['outline'],g['holes'])
def poly(l): return unary_union([Polygon(q['outline'],q['holes']).buffer(0) for q in l])
AX=G['axles']; CAGE,THIRD=tuple(AX['cage']),tuple(AX['third']); PIL=[tuple(p) for p in G['hole_list']['main'][1]['at']]     # pillars: 90, 22, 158, -58, -122 degrees
circ=lambda r,c=(0,0),q=32: Point(c).buffer(r,q)
