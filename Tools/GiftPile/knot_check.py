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

wa=(1.-smooth((np.abs(a[:,0])-.072)/.16))*(1.-smooth((a[:,1]-.242)/.183))
low=0;high=.080
for j in range(18):
    x=(low+high)/2
    v=a.copy();v[:,1]-=wa*x
    if fixed.overlap(tree(v,af)):high=x
    else:low=x
print(low)
