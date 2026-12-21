"""Read-only Blender extraction. Run with --background --factory-startup --disable-autoexec."""
from pathlib import Path
import bpy,json,numpy as np,hashlib
assert not bpy.context.preferences.filepaths.use_scripts_auto_execute
root=Path(__file__).resolve().parents[2]
out=root/'output/GiftDrop'
out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
assert s.render.fps==30 and s.frame_end>=96
objects=bpy.data.objects
basket=objects['Basket_Root']
lid=objects['SM_GiftBasket_02_Lid']
items=[o for o in s.objects if o.type=='MESH' and o.name.startswith(('SM_GiftBasket_','Hanger_'))]
assert len(items)==10
data={}
meta={'source':bpy.data.filepath,'blender':bpy.app.version_string,'autoexec':False,
      'sha':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'materials':{},'parts':[]}
for obj,name in [(basket,'body'),(lid,'lid')]:
    pose=[]
    for k in range(1,101):
        s.frame_set(k)
        pose.append(np.array(obj.matrix_world))
    data[name]=np.array(pose)
s.frame_set(100)
graph=bpy.context.evaluated_depsgraph_get()
for o in items:
    group='lid' if o==lid or o.parent==lid else 'body'
    inv=np.linalg.inv(data[group][-1])
    obj=o.evaluated_get(graph)
    M=inv@np.array(obj.matrix_world)
    m=obj.to_mesh(preserve_all_data_layers=True,depsgraph=graph)
    m.calc_loop_triangles()
    xyz=np.asarray([v.co[:] for v in m.vertices])
    loops=np.array([lo.vertex_index for lo in m.loops])
    norms=np.array([n.vector[:] for n in m.corner_normals])@np.linalg.inv(M[:3,:3])
    uv=np.array([p.uv[:] for p in m.uv_layers.active.data]) if m.uv_layers.active else np.zeros((len(loops),2))
    xyz=xyz@M[:3,:3].T+M[:3,3]
    print(o.name,len(m.loop_triangles),xyz.min(0).round(5),xyz.max(0).round(5),len(uv),flush=True)
    assert np.isfinite(xyz).all() and np.isfinite(norms).all() and np.isfinite(uv).all()
    for mi,mat in enumerate(m.materials):
        tris=np.array([tri.loops[:] for tri in m.loop_triangles if tri.material_index==mi],int)
        if not len(tris):continue
        key=f"p{len(meta['parts'])}"
        meta['parts'].append(dict(obj=o.name,material=mat.name,group=group,key=key,tris=len(tris)))
        data[key]=np.c_[xyz[loops],norms,uv][tris.ravel()]
        if mat.name in meta['materials']:continue
        nodes=mat.node_tree.nodes
        shader=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
        params={}
        for label in ['Base Color','Metallic','Roughness','Sheen Weight','Sheen Roughness','Sheen Tint','Coat Weight','Coat Roughness']:
            if label in shader.inputs:
                value=shader.inputs[label].default_value
                params[label]=list(value) if hasattr(value,'__len__') else float(value)
        params['images']={n.image.name.rsplit('_',1)[-1]:bpy.path.abspath(n.image.filepath) for n in nodes if n.type=='TEX_IMAGE' and n.image}
        params['strength']=next((float(n.inputs['Strength'].default_value) for n in nodes if n.type=='NORMAL_MAP'),1.)
        assert all(Path(f).is_file() for f in params['images'].values()),params
        meta['materials'][mat.name]=params
    obj.to_mesh_clear()
total=sum(p['tris'] for p in meta['parts'])
assert total<10000,total
print('triangles',total)
np.savez(out/'model.npz',**data)
(out/'scene.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')

