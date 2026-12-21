from pathlib import Path
import sys
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from sock_studio import *
sc,o=load_sock()
me=o.data
bm=bmesh.new();bm.from_mesh(me)
bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
bm.to_mesh(me);bm.free();me.update()
me.calc_loop_triangles();me.calc_tangents()
ts=[s for s in me.loop_triangles if s.material_index==0]
loops=np.array([s.loops for s in ts])
T=np.array([l.tangent for l in me.loops])[loops]
B=np.array([l.bitangent for l in me.loops])[loops]
np.savez(out/'review/basis.npz',T=T,B=B)
print('stored',T.shape)
def closeshots(sc,o,out,s=600):
    for name,c,f,w in [('patch',(-120,-33,148),(-.85,-.55,.16),140),('cane',(-65,-58,247),(-.19,-1,.33),132),('coal',(18,-65,125),(.39,-.95,.12),116),('back',(-30,95,128),(-.23,1,.08),155),('cuff',(-53,-98,47),(-.16,-1,-.08),128)]:
        camera(sc,c,f,w);render(sc,out/(name+'.png'),s)
sc.cycles.samples=4
closeshots(sc,o,out/'review')
