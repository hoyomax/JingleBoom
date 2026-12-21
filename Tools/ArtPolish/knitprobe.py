import sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from v3_core import *
from mathutils.bvhtree import BVHTree
sc,o,p=read(11,True);me=o.data
c,m=local_axes(11)
pos=here(11,np.asarray([v.co for v in me.vertices])*1000)
for i,mat in enumerate(me.materials):
    h=[v for f in me.polygons if f.material_index==i for v in f.vertices]
    print(i,mat.name,min(h),max(h),np.min(pos[h],0),np.max(pos[h],0),{o.vertex_groups[w.group].name for j in h for w in me.vertices[j].groups})
surf=BVHTree.FromPolygons(pos,[list(f.vertices) for f in me.polygons if f.material_index==0])
print('      ',''.join('%4d'%x for x in range(-32,34,2)))
for z in range(20,-22,-2):
    row=[surf.ray_cast((x,z+.095*x,36),(0,0,-1),64)[0] for x in range(-32,34,2)]
    print('%3d   '%z,''.join('%4d'%round(p.z) if p else '   *' for p in row))
print('basis',c,m)
