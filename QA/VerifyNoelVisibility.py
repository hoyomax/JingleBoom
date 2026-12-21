"""Run with NumPy from any directory. Verify the runtime
occlusion constants against the packaged Noel asset before publishing."""
from pathlib import Path
import json
src=Path(__file__).resolve().parents[1]
from collections import Counter
import struct
assets=src/'app/src/main/assets'
def glb(f):
 d=f.read_bytes()
 g=json.loads(d[20:20+struct.unpack_from("<I",d,12)[0]])
 return g
import numpy as np
file=assets/'noel/Noel_Rig.glb'
g=glb(file)
raw=file.read_bytes()
offset=28+struct.unpack_from('<I',raw,12)[0]
nodes=g["nodes"]
meshes=g["meshes"]
def get(i,n=3):
 a=g['accessors'][i]
 b=g['bufferViews'][a['bufferView']]
 t={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
 return np.ndarray((a['count'],n),dtype=t,buffer=raw,offset=offset+b.get('byteOffset',0)+a.get('byteOffset',0),strides=(b['byteStride'],np.dtype(t).itemsize) if 'byteStride' in b else None)

from math import pi
def find(name):return next(n for n in nodes if n['name']==name)
drum=find("Batch_CTRL_Drum_18")
wall=next(p for p in meshes[drum['mesh']]['primitives'] if g['materials'][p['material']]['name']=="M_05 Gunmetal")
mat=g['materials'][wall['material']]
assert mat.get("alphaMode","OPAQUE")=="OPAQUE" and mat.get("doubleSided")==True
vert=get(wall['attributes']['POSITION']); faces=get(wall['indices'],1).reshape(-1,3)
ww=vert[faces]
ww=ww[(ww[:,:,0].min(1)<-.096)&(ww[:,:,0].max(1)>.096)]
print('triangles spanning drum',len(ww))
assert len(ww)==72
def key(p):return tuple(map(float,np.round(p,5)))
cnt=Counter(tuple(sorted((key(row[i]),key(row[(i+1)%3])))) for row in ww for i in range(3))
assert all(n==2 for (a,b),n in cnt.items() if a[0]*b[0]<0)
segments=[(a,b) for (a,b),n in cnt.items() if n==1 and a[0]>0]
assert len(segments)==36
# The aligned, adjacent axial edges must cover an unbroken full turn.
endset=set(v for seg in segments for v in seg)
angles=np.sort([np.arctan2(v[1],v[2]) for v in endset])
assert len(angles)==36 and np.max(np.abs(np.diff(np.r_[angles,angles[0]+2*pi])-pi/18))<.0001
assert all(abs(np.linalg.norm(np.subtract(a,b))-.09285)<.001 for a,b in segments)
assert np.min(ww[:,:,0].max(1))>.095 and np.max(ww[:,:,0].min(1))<-.095
y=np.array([[a[1],a[2]] for a,b in segments])
z=np.array([[b[1],b[2]] for a,b in segments])
length=np.linalg.norm(y-z,axis=1)
apothem=abs(y[:,0]*z[:,1]-z[:,0]*y[:,1])/length
print('wall',round(float(apothem.min()),6),round(float(np.linalg.norm(y,axis=1).max()),6),'wall x',ww[:,:,0].min(),ww[:,:,0].max())
assert apothem.min()>.528 and np.linalg.norm(y,axis=1).max()<.534
keys=[n for n in nodes if n['name'].startswith('CTRL_Press_')]
bounds=[]
for n in keys:
 i=int(n['name'].split('_')[2])-1
 a=(i-2)*pi/9
 ax=np.array([0,-np.sin(a),np.cos(a)])
 allv=[]
 for ci in n['children']:
  ch=nodes[ci]
  if ch['name'].startswith('CTRL_Progress'):continue
  for prim in meshes[ch['mesh']]['primitives']:
   pos=get(prim['attributes']['POSITION']).copy()
   if 'rotation' in ch:
    r=np.array(ch['rotation'])
    pos+=2*np.cross(r[:3],np.cross(r[:3],pos)+r[3]*pos)
   pos+=np.asarray(n["translation"])+np.asarray(ch.get('translation',[0,0,0]))
   allv.append(pos)
 q=np.concatenate(allv)
 assert np.min(q@ax)>.542 and np.max(q@ax)<.595
 assert np.max(abs(q@np.array([0,np.cos(a),np.sin(a)])))<.082
 bounds.append([np.max(abs(q[:,0])),np.max(np.linalg.norm(q[:,1:]-.57*ax[1:],axis=1)),np.min(q@ax)])
print('max x, max deviation, min projection',np.max(bounds,0)[:2],np.min(bounds,0)[2])
assert len(keys)==18 and all(a<.082 and b<.09 and c>.534 for a,b,c in bounds)

print('Per-key primitives and triangles from the current GLB')
qstats=[]
for n in sorted(keys,key=lambda n:n['name']):
 primitives=[p for ci in n["children"] if "mesh" in nodes[ci] and "Progress" not in nodes[ci]["name"] for p in meshes[nodes[ci]["mesh"]]["primitives"]]
 qstats.append([len(primitives)+1, sum(g["accessors"][p["indices"]]["count"]//3 for p in primitives)+72])
assert len(set(map(tuple,qstats)))==1
print('per unpressed key inc. LED strip',qstats[0])
for index in (1,2,5,7,8,11,12):
 obj=glb(assets/f'winter/hat_{index}.glb')
 rec=Counter()
 for m in obj["meshes"]:
  for p in m["primitives"]:
   rec[obj['materials'][p['material']].get("alphaMode","OPAQUE")]+=obj['accessors'][p['indices']]['count']//3
 print('unworn GLB',index,dict(rec))
