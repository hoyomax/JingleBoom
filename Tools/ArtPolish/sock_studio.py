"""Full turntable and inspection lenses for the sock."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from v3_core import *
import bmesh,json,math
from math import sin,cos,pi,tau
from mathutils.bvhtree import BVHTree
src=ROOT/'knit_v4/11_sock/11_sock.blend'
out=ROOT/'knit_v5/11_sock'
def load_sock():
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    sc=bpy.context.scene;sc.frame_set(1)
    o=next(o for o in sc.objects if o.type=='MESH')
    return sc,o
def views(sc,o,folder,sz=540):
    for label,ang,elev in [('front',0,.09),('left',-67,.11),('rear',180,.09),('right',72,.11),('above',-17,1.8),('lining',28,-2.2)]:
        a=math.radians(ang)
        camera(sc,(4,0,133),(sin(a),-cos(a),elev),372 if abs(elev)<1 else 408)
        render(sc,folder/(label+'.png'),sz)
def closeshots(sc,o,out,s=600,prefix=""):
    for name,c,f,w in [('patch',(-120,-33,148),(-.85,-.55,.16),140),('cane',(-65,-58,247),(-.19,-1,.33),132),('coal',(18,-65,125),(.39,-.95,.12),116),('back',(-30,95,128),(-.23,1,.08),155),('cuff',(-53,-98,47),(-.16,-1,-.08),128)]:
        camera(sc,c,f,w);render(sc,out/(prefix+name+'.png'),s)
if __name__=='__main__':
    sc,o=load_sock();me=o.data;vs=np.array([v.co for v in me.vertices])*1000
    bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
    g=[a for a in parts(me) if len(a)>100 and me.vertices[min(a)].index<2696]
    for a in g:print('PIECE',min(a),len(a),vs[a].min(0),vs[a].max(0))
    print('TOTAL',len(me.vertices),len(me.polygons))
    print('MATS',[(mat.name,[(n.image.name,n.image.colorspace_settings.name) for n in mat.node_tree.nodes if n.type=='TEX_IMAGE']) for mat in me.materials])
    base={v for f in bm.faces if f.material_index==0 for v in f.verts};edges={e for v in base for e in v.link_edges}
    print('OPEN',sum(e.is_boundary for e in edges),'FOLDS',sum(not e.is_contiguous for e in edges),'CROSS',sum(not e.is_manifold for e in edges))
    print('DEFECTS',[(v.index,tuple(np.round(vs[v.index],2))) for v in base if not v.is_manifold][:16])
    print('SHAPES',me.shape_keys.key_blocks.keys())
    me.calc_loop_triangles()
    tri=np.asarray([t.vertices for t in me.loop_triangles if t.material_index==0])
    uv=np.asarray([v.uv for v in me.uv_layers.active.data])[np.asarray([t.loops for t in me.loop_triangles if t.material_index==0])]
    np.savez(out/'review/mesh.npz',vs=vs,tri=tri,uv=uv)
    print('SAVED',flush=True);bm.free()
    sc.cycles.samples=4;views(sc,o,out/'review',640)
