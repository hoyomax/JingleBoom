from pathlib import Path
import bpy,bmesh,numpy as np,json,sys,math
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon'
DEST=ROOT/'eye_studio_v1'
WORK=DEST/'_work'
def parts(me):
    edges=[[] for _ in me.vertices]
    for e in me.edges:
        a,b=e.vertices
        edges[a].append(b);edges[b].append(a)
    left=set(range(len(edges)))
    while left:
        cur=[left.pop()]
        for j in cur:
            for k in edges[j]:
                if k in left:
                    left.remove(k);cur.append(k)
        yield cur

def load(i):
    f=next((ROOT/'retopo_6k').glob(f'{i:02d}_*/*_rigged.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    ob=max((o for o in bpy.context.scene.objects if o.type=='MESH'),key=lambda o:len(o.data.vertices))
    return f,ob
if __name__=='__main__':
    for i in range(1,13):
        f,ob=load(i);sc=bpy.context.scene
        snap={'name':ob.name,'mat':str(ob.matrix_world),'camera':(str(sc.camera.matrix_world),sc.camera.data.ortho_scale,sc.camera.data.type) if sc.camera else None,'items':[(o.name, o.type) for o in sc.objects][:20],'actions':list(bpy.data.actions.keys()),'mats':{},'images':[(im.name,im.size[0],bool(im.packed_file),im.filepath[:100]) for im in bpy.data.images][:20],'comps':[]}
        for mat in ob.data.materials:
            snap['mats'][mat.name]=[(n.name,n.type,[(a.name, a.links[0].from_node.name if a.is_linked else round(a.default_value,3) if isinstance(a.default_value,float) else '-') for a in n.inputs if a.is_linked or n.type=='BSDF_PRINCIPLED' and a.name in ['Roughness','Metallic','Coat Weight','Sheen Weight','Subsurface Weight']]) for n in mat.node_tree.nodes]
        for idx,grp in enumerate(parts(ob.data)):
            vv=np.array([ob.matrix_world@ob.data.vertices[k].co for k in grp])*1000
            A,B=vv.min(0),vv.max(0)
            if len(grp)>12:snap['comps'].append((min(grp),len(grp),((A+B)/2).round(2).tolist(),((B-A)/2).round(2).tolist()))
        (WORK/f'{i:02d}_info.json').write_text(json.dumps(snap,indent=2))
        print('info',i,ob.name,len(ob.data.vertices),len(snap['comps']),sc.render.engine)

