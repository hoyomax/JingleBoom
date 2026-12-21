"""Headless, exact triangle-pair audit of the 30 Hz mesh replay."""
from pathlib import Path
import json,sys,numpy as np
from mathutils.bvhtree import BVHTree
base=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base/'Tools/FXVolume'))
from model import read_glb,rot
out=base/'output/OpeningQA'
def load(s):
    path=base/'app/src/main/assets/opening'/(s+'.glb')
    if s=='tray' and '--draft' in sys.argv:path=base/'output/GiftPile/smalltray.glb'
    g,read,_=read_glb(path)
    verts=[];faces=[];n=0
    for p in g['meshes'][0]['primitives']:
        v=read(p['attributes']['POSITION'])
        faces.append(read(p['indices']).astype(int).reshape(-1,3)+n)
        verts.append(v);n+=len(v)
    return np.vstack(verts),np.vstack(faces).tolist()
meshes=[load(s) for s in ['body','lid']+['mini/'+str(i) for i in range(18)]+['tray']]
def calculate(row,results,j):
    bvh={} ; boxes={}
    for i,(pose,(v,faces)) in enumerate(zip(row,meshes)):
        if pose[7]<.01:continue
        points=v*pose[7:]@rot(pose[3:7]).T+pose[:3]
        boxes[i]=(points.min(0),points.max(0))
        bvh[i]=BVHTree.FromPolygons(points.tolist(),faces,all_triangles=True)
    if 0 in bvh and 1 in bvh:
        pairs=bvh[0].overlap(bvh[1])
        if pairs:results.append([j,-1,-2,len(pairs)])
    for i in range(2,20):
        if i not in bvh:continue
        for k in list(range(i))+[20]:
            if k not in bvh:continue
            width=np.minimum(boxes[i][1],boxes[k][1])-np.maximum(boxes[i][0],boxes[k][0])
            if width.min()<0:continue
            pairs=bvh[i].overlap(bvh[k])
            if pairs:results.append([j,i-2,k-2,len(pairs)])
results=[]
dense='--dense' in sys.argv
with (out/'dense.bin').open('rb') as f:
    for tick in range(720):
        pose=np.fromfile(f,'>f4',210).reshape(21,10)
        if (not dense and tick%3!=2) or tick>=408:continue
        calculate(pose,results,round((tick-2)/3,4) if dense else tick//3)
(out/('dense_contacts.json' if dense else 'contacts.json')).write_text(json.dumps(results))
for a,b in ((0,41),(41,42),(42,136)):
    hits=[r for r in results if a<=r[0]<b]
    print(a,b,len(hits),'triangle pairs',sum(r[3] for r in hits),'largest',sorted(hits,key=lambda r:-r[3])[:6], 'shell',sum(r[2] in [-2,-1] for r in hits))
