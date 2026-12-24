import json
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
ROOM=[[4.4,10.5],[4.4,5.3],[5.5,5.3],[5.6,5.2],[11.65,5.12],[12.38,4.42],[14.12,4.36],[14.12,4.93],[14.55,4.93],[14.55,4.52],[16.69,4.71],[16.48,7.93],[16.19,8.79],[14.96,10.44],[11.44,10.44],[11.44,10.55],[4.4,10.55]]
SOLID=json.load(open('solid.json'))
plonge=box(4.3,5.0,5.39,6.632).union(box(4.3,6.5,4.578,7.0)).union(box(4.3,6.55,5.0,10.2))  # + haut de l'arrière-bar (prof. 340 + corniche) qui monte à 2,582 m
s=Polygon(ROOM).difference(unary_union([Polygon(p).buffer(0) for p in SOLID]+[plonge]))
s=s.buffer(-0.005,join_style=2).buffer(0.005,join_style=2)
if s.geom_type=='MultiPolygon': s=max(s.geoms,key=lambda g:g.area)
s=s.simplify(0.01)
print('area',round(s.area,2),'pts',len(s.exterior.coords))
out={}
def ring(g):
    if g.geom_type=='MultiPolygon': g=max(g.geoms,key=lambda x:x.area)
    g=g.simplify(0.005)
    c=list(g.exterior.coords)[:-1]; return [[round(x,3),round(z,3)] for x,z in c]
out['0']=ring(s)
for d in [0.62,0.64,0.645,0.655,0.68,0.69,0.98,1.0,1.06,1.07]:
    out[str(d)]=ring(s.buffer(-d,join_style=2,mitre_limit=10))
print({k:len(v) for k,v in out.items()})
print(out['0'])
print(out['0.62'])
json.dump(out,open('ceil_rings.json','w'),separators=(',',':'))
