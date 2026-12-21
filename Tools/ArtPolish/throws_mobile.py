"""Produce assembled, centred, hand-scale models. Run only in background Blender."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[2]/'output/BlessingProps/throw_v1'
out=root/'mobile'
out.mkdir(exist_ok=True)
bpy.context.preferences.filepaths.save_version=0
limits={'01A':12000,'01B':4850,'01C':1630,'02A':13800,'02B':5400,'03A':13400,'03B':1760,'04A':12400,'04B':2230,'06':14700}
report={}
for name in ('pig','clock','cookie','coal','turkey'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(root/'working'/(name+'.glb')),merge_vertices=True,import_shading='NORMALS')
    parts=[o for o in bpy.context.scene.objects if o.type=='MESH']
    def tris(o):return sum(len(p.vertices)-2 for p in o.data.polygons)
    record={}
    for o in parts:
        key=o.name.split('Prop')[1].split('_')[0]
        before=tris(o)
        bpy.context.view_layer.objects.active=o
        # Imported split tangents should not survive a change of neighbourhood.
        if o.data.has_custom_normals:bpy.ops.mesh.customdata_custom_splitnormals_clear()
        mod=o.modifiers.new('ScreenScale','DECIMATE')
        mod.ratio=min(1,limits[key]/before)
        mod.use_collapse_triangulate=True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        for p in o.data.polygons:p.use_smooth=True
        assert o.data.uv_layers.active
        record[o.name]=[before,tris(o)]
    bpy.context.view_layer.update()
    verts=[o.matrix_world@v.co for o in parts for v in o.data.vertices]
    lo=Vector([min(v[i] for v in verts) for i in range(3)])
    hi=Vector([max(v[i] for v in verts) for i in range(3)])
    c=(lo+hi)/2
    # All five remain close to the physical grip sphere, with extra room for protruding trim.
    k=.118/max(hi-lo)
    for obj in parts:
        if not obj.parent:
            obj.location=(obj.location-c)*k
            obj.scale*=k
    bpy.context.view_layer.update()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(root/(name+'.blend')))
    bpy.ops.export_scene.gltf(filepath=str(out/(name+'.glb')),export_format='GLB',export_animations=False,export_yup=True,
                              export_texcoords=True,export_normals=True,export_image_format='AUTO',export_materials='EXPORT')
    report[name]=dict(parts=record,dimensions=list((hi-lo)*k),triangles=sum(v[1] for v in record.values()))
    print(name,report[name],flush=True)
(root/'mobile_qa.json').write_text(json.dumps(report,indent=2),encoding='utf8')
