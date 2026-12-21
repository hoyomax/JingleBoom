"""Shared read-only sources and mesh atlas for the art release."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from v3_core import *
from collections import Counter
OUT7=ROOT/'atelier_v7';Q=OUT7/'_qa'
def source(i):
    return next((ROOT/{1:'thermo_v3',6:'ice_v4',11:'knit_v6'}.get(i,'finish_v2')).glob(f'{i:02}_*/*.blend'))
def open7(i):
    src=source(i)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    sc=bpy.context.scene;sc.frame_set(1)
    ob=next(x for x in sc.objects if x.type=='MESH' and x.find_armature())
    return sc,ob,src
if __name__=='__main__':
    for i in [1,2,3,4,5,6,7,8,9,10,12]:
        sc,o,p=open7(i);me=o.data
        body=bmesh.new();body.from_mesh(me);body.verts.ensure_lookup_table()
        xyz=np.array([v.co for v in me.vertices])*1000
        ls=[mat.name for mat in me.materials]
        text=[str(i)+' '+str(ls)]
        ids=np.zeros(len(xyz),'i')
        for g in sorted(parts(me),key=min):
            ids[g]=min(g)
            s={f for j in g for f in body.verts[j].link_faces}
            ix=Counter(f.material_index for f in s)
            if not s or me.materials[ix.most_common()[0][0]].name in ['MAT_PorcelainEyes']:continue
            a=xyz[g].min(0);b=xyz[g].max(0)
            nums=[min(g),len(g),','.join(map(str,ix)),*np.rint((b+a)*.5).astype(int),'/',*np.rint(b-a).astype(int),sum(e.is_boundary for e in {e for f in s for e in f.edges})]
            text.append(' '.join(map(str,nums)))
        np.save(Q/f'groups{i}.npy',ids)
        (Q/f'info{i}.txt').write_text('\n'.join(text))
        body.free()
        print(i,len(text),flush=True)
