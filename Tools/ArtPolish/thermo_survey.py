import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from probe import *
from audit import parse
sc,o,p=read(6,True)
m,buf=parse(p.with_suffix('.glb'))
print(m['materials'])
me=o.data;bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
print('shape keys',me.shape_keys.key_blocks.keys(),o.vertex_groups.keys())
for group in parts(me):
    verts=[bm.verts[j] for j in group]
    faces=set(f for v in verts for f in v.link_faces)
    mats={f.material_index for f in faces}
    if mats=={2}:continue
    xyz=np.array([v.co for v in verts])*1000
    print('group',min(group),max(group),len(group),mats,len(faces),sum(not e.is_manifold for e in set(e for f in faces for e in f.edges)),xyz.min(0).round(2),xyz.max(0).round(2),set(o.vertex_groups[w.group].name for j in group for w in me.vertices[j].groups))
    if len(group)<100:
        print('points',np.round(xyz,1).astype(int).tolist())
print('outside hat')
print([(v.index,tuple(round(c*1000) for c in v.co)) for v in bm.verts if v.index<1852 and v.co.z>.2 and v.co.x>.03][:50])
