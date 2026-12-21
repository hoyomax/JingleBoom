import sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from v3_core import *
sc,o,src=read(1,True)
m,buf=parse(src.with_suffix('.glb'));print(m['materials'][0])
bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table()
uv=bm.loops.layers.uv.active
for comp in parts(o.data):
    if min(comp)>=3600:continue
    verts=[bm.verts[j] for j in sorted(comp)]
    uvv=np.array([l[uv].uv for v in verts for l in v.link_loops])
    pos=np.array([v.co for v in verts])*1000
    print(min(comp),len(comp),np.mean(pos,0).round(1),uvv.min(0).round(4),uvv.max(0).round(4),sum(not e.is_manifold for e in {e for v in verts for e in v.link_edges}))
    if min(comp) in (2810,2822,2070,2440) or 3275<=min(comp)<3491:print('xyz',pos[:24].round(2).tolist())
print([n.image.name for n in o.data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE'])
