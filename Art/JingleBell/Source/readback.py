from pathlib import Path
import bpy,sys,json
P=Path(__file__).resolve().parents[1]
def read(asset):
    b=bpy.data
    if asset=='blend':
        bpy.ops.wm.open_mainfile(filepath=str(P/'HOYO-BooM.blend'))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.render.fps=30
        bpy.ops.import_scene.gltf(filepath=str(P/'HOYO-BooM.glb'))
    s=bpy.context.scene
    res={'triangles':sum(len(pol.vertices)-2 for o in s.objects if o.type=='MESH' for pol in o.data.polygons),'frames':{},'saved_frame':s.frame_current,'packed':len([i for i in b.images if i.packed_file])}
    for f in [1,57,73,105,122,125,132,138,143,151,192]:
        s.frame_set(f)
        row={}
        for name in ['CTRL_Push_RED','CTRL_Pressure','CTRL_Pendulum','CTRL_Hatch','CTRL_Telescope','SM_Parcel_placeholder','CTRL_Bow_Near','CTRL_Bow_Far','CTRL_Chime']:
            o=b.objects[name]
            vals=[round(a,5) for v in o.matrix_world for a in v]
            row[name]=vals
        spring=next(o for o in b.objects if o.name.startswith('SM_Return_coils') and o.type=='MESH')
        row['spring']=[round(spring.data.shape_keys.key_blocks[1].value,5)]
        res['frames'][f]=row
    print(asset,res['triangles'],res['packed'],res['saved_frame'])
    return res
a=read('blend');b=read('glb')
errs={key:max(abs(i-j) for f in a['frames'] for i,j in zip(a['frames'][f][key],b['frames'][f][key])) for key in a['frames'][1]}
print('errors',errs)
(P/'Check'/'roundtrip.json').write_text(json.dumps(dict(blend=a,glb=b,errors=errs),indent=2))
assert a['triangles']==b['triangles']<=20000 and a['packed']==28
assert max(errs.values())<.0001
