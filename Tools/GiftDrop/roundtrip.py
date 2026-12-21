"""Independent Blender GLB import and visual checks from the staged runtime files."""
import bpy,json,sys,math
from mathutils import Matrix,Vector,Quaternion
from pathlib import Path
assert not bpy.context.preferences.filepaths.use_scripts_auto_execute
root=Path(__file__).resolve().parents[2]
out=root/'output/GiftDrop'
app=root/'app/src/main/assets/opening'
data=json.loads((app/'drop.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.device='CPU'
s.cycles.samples=4
s.cycles.max_bounces=3
s.cycles.use_denoising=True
s.render.resolution_x=640
s.render.resolution_y=432
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.use_persistent_data=True
s.world=bpy.data.worlds.new('Studio')
s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.33,.41,.52,1.)
X=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
parts={}
info={}
for name in ['body','lid']:
    bpy.ops.import_scene.gltf(filepath=str(app/(name+'.glb')),import_shading='NORMALS')
    obj=bpy.context.selected_objects[0]
    assert obj.type=='MESH'
    parts[name]=obj
    obj.data.calc_loop_triangles()
    info[name]={'tris':len(obj.data.loop_triangles),'materials':[m.name for m in obj.data.materials]}
assert sum(z['tris'] for z in info.values())==9857
assert all(i.size[0]==i.size[1]==1024 for i in bpy.data.images if i.type=='IMAGE')
info['image_count']=sum(i.type=='IMAGE' for i in bpy.data.images)
(out/'roundtrip.json').write_text(json.dumps(info,indent=2))
print(info,flush=True)
bpy.ops.mesh.primitive_plane_add(size=80)
ground=bpy.context.object
mat=bpy.data.materials.new('CheckFloor')
mat.use_nodes=True
mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.06,.095,.145,1)
ground.data.materials.append(mat)
for x,y,z,size,energy,col in [(-3,-2,5,3,500,(1,.89,.74)),(3,-2,3,3,350,(.8,.95,1)),(1,3,4,2.5,600,(1,.94,.87))]:
    bpy.ops.object.light_add(type='AREA',location=(x,y,z))
    a=bpy.context.object
    a.data.energy=energy
    a.data.size=size
    a.data.color=col
    a.rotation_euler=(Vector((.5,0,.75))-a.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
for i in (95,17,21,26,32,41):
    for tag,obj in parts.items():
        x,y,z,qx,qy,qz,qw=data[tag][i]
        obj.matrix_world=X@Matrix.LocRotScale(Vector((x,y,z)),Quaternion((qw,qx,qy,qz)),Vector((1,1,1)))@X.transposed()
    cam.location=(.67,-3.6,3.0)
    cam.rotation_euler=(Vector((.74,.35,.94))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=32
    s.render.filepath=str(out/f'check{i}.png')
    bpy.ops.render.render(write_still=True)

