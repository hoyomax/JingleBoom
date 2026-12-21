import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from probe import *
from audit import parse
for i in (6,1):
    sc,o,p=read(i,True)
    m,buf=parse(p.with_suffix('.glb'))
    me=o.data;bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
    uv=bm.loops.layers.uv.active
    print('MAT',me.materials.keys())
    for group in parts(me):
        verts=[bm.verts[j] for j in group]
        faces=set(f for v in verts for f in v.link_faces)
        mats={f.material_index for f in faces}
        if mats!={0}:continue
        xyz=np.array([v.co for v in verts])*1000
        uvs=np.array([l[uv].uv for f in faces for l in f.loops])
        print(min(group),max(group),len(group),'C',((xyz.min(0)+xyz.max(0))/2).round(1),'R',((xyz.max(0)-xyz.min(0))/2).round(2),'UV',uvs.min(0).round(4),uvs.max(0).round(4),set(o.vertex_groups[w.group].name for j in group for w in me.vertices[j].groups))
    bm.free()
