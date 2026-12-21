import sys
from pathlib import Path
sys.dont_write_bytecode=True
T=Path(__file__).resolve().parent
sys.path[:0]=[str(T),str(T.parent/'EyeStudio')]
from studio import *
from delivery import tone,validate
OUT=ROOT/'finish_v2'; QA=OUT/'_qa'
def read(i,final=False):
    file=next((OUT if final else DEST).glob(f'{i:02d}_*/*.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    sc=bpy.context.scene;sc.frame_set(1)
    ob=max((o for o in sc.objects if o.type=='MESH'),key=lambda o:len(o.data.vertices))
    return sc,ob,file
def local_axes(i):
    c,r,u,f,_=basis(i)
    if i==11:
        c+=r*(-4.85)+u*41+f*36
        a=math.radians(29);r,f=r*math.cos(a)-f*math.sin(a),f*math.cos(a)+r*math.sin(a)
    return np.array(c),np.array([r,u,f])
def here(i,v):
    c,m=local_axes(i)
    return (v-c)@m.T
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    for i in [int(x) for x in args if x.isdigit()] or range(1,13):
        sc,o,p=read(i,'final' in args);me=o.data
        bm=bmesh.new();bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        print('OBJECT',p.stem,len(bm.verts),me.has_custom_normals,sum(e.smooth==False for e in bm.edges),sum(f.smooth==False for f in bm.faces),o.scale[:],o.location[:],o.rotation_euler[:],list(bpy.data.actions.keys()),[k for k in bm.verts.layers.shape.keys()],sc.render.engine)
        print('MATS',[(mat.name,[(n.image.name,n.image.size[0],bool(n.image.packed_file)) for n in mat.node_tree.nodes if n.type=='TEX_IMAGE']) for mat in me.materials])
        print('STRUCT',[(min(g),len(g)) for g in parts(me) if len(g)>50])
        original=[f for f in bm.faces if not me.materials[f.material_index].name.startswith('MAT_')]
        print('OPEN',sum(not e.is_manifold for e in set(e for f in original for e in f.edges)),sum(e.is_manifold and not e.is_contiguous for e in set(e for f in original for e in f.edges)),sum(f.calc_area()<1e-11 for f in original))
        if i in [3,4,8,11]:
            vs=np.array([v.co for v in bm.verts])*1000;loc=here(i,vs)
            with (QA/(p.stem+'.tsv')).open('w') as file:
                for v in bm.verts:
                    if not v.link_faces or v.link_faces[0].material_index:continue
                    x,z,d=loc[v.index]
                    if d<({3:-42,4:-35,8:-100,11:-24}[i]):continue
                    print(v.index,*np.round([x,z,d],1),*(round(a,1) for a in vs[v.index]),*(round(a,2) for a in v.normal),file=file)
        if 'clay' in args and i in (3,4,8,11):
            o.data.materials[0]=bpy.data.materials.new('Clay')
            compose(sc,o,i,'face'); sc.camera.data.ortho_scale*=1.2
            sc.cycles.samples=5
            render(sc,QA/f'clay{i}.png',590)
        bm.free()
