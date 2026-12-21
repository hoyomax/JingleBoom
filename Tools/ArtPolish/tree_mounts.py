"""Check distances to the original attachment surfaces before splitting bulbs."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from v3_core import *
from mathutils.bvhtree import BVHTree
sc,o,src=read(1,True);me=o.data
pts=np.array([v.co for v in me.vertices])*1000
wire=(pts[2070:2438].reshape((-1,4,3)).mean(1)+pts[2440:2808].reshape((-1,4,3)).mean(1))*.5
for k in range(15):
    start=2810+k*31
    c=pts[start:start+12].mean(0)
    print('NEAREST',k,np.argmin(np.linalg.norm(wire-c,axis=1)),min(np.linalg.norm(wire-c,axis=1)))
for low,high in [(0,1268),(2070,2810),(3491,len(pts))]:
    bvh=BVHTree.FromPolygons(pts,[list(f.vertices) for f in me.polygons if low<=f.vertices[0]<high])
    for k in range(3):
        start=3275+72*k
        top=pts[start+68:start+72].mean(0)
        n,norm,idx,dist=bvh.find_nearest(top)
        print(low,k,'hook',top.round(3),'near',np.array(n).round(3),'dist',dist,'outside',norm.dot(Vector(top)-n))
print('first 5 wires',wire[:5])
