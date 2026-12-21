import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from alive import *
from mathutils.bvhtree import BVHTree
g,reader,_=read_glb(ASSET/'lid.glb')
pr=g['meshes'][0]['primitives']
a,b=[reader(m['attributes']['POSITION']) for m in pr]
af,bf=[reader(m['indices']).reshape(-1,3).tolist() for m in pr]
def tree(p,f):return BVHTree.FromPolygons(p.tolist(),f,all_triangles=True)
d=np.load(AL/'bow.npz');q=d['keys'][:,:len(a)];w=d['weights']
fixed=tree(b,bf)
original=set(fixed.overlap(tree(a,af)))
print("original",len(original))
moved=[];floor=[]
for n in range(286):
    j=n/3
    x,R,_,_=lid_pose(j)
    v=a+np.einsum('a,aij->ij',mix(w,j),q)
    floor.append(float((v@R[1]*.75+x[1]).min()))
    hits=set(fixed.overlap(tree(v,af)))
    moved.append(len(hits-original))
print('changes',np.max(moved),np.mean(moved), 'floor',min(floor))
indices=sorted(set(k for _,k in original))
print('original',len(indices), np.min(a[np.array(af)[indices]],axis=(0,1)) if indices else '-')
(AL/'bow_check.json').write_text(json.dumps(dict(original=len(original),new_pairs=moved,floor=floor)))

