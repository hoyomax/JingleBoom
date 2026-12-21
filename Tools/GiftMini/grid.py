import bpy,sys,math
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[2];folder=root/'app/src/main/assets/opening/mini'
out=root/'output/GiftMini'
args=sys.argv[sys.argv.index('--')+1:];tag=args[0] if args else 'front'
if 'stage' in args:folder=out
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.max_bounces=3
sc.cycles.use_denoising=True
if 'draft' in args:sc.cycles.samples=3
sc.render.resolution_x=2016;sc.render.resolution_y=1008;sc.render.resolution_percentage=100;sc.render.film_transparent=True
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Cloud');sc.world.color=(.6,.68,.79)
sc.render.film_transparent=False
sc.world.use_nodes=True
t=sc.world.node_tree
mix=t.nodes.new('ShaderNodeMixRGB')
mix.inputs[1].default_value=(.6,.68,.79,1)
mix.inputs[2].default_value=(.028,.066,.100,1)
t.links.new(t.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'],mix.inputs[0])
t.links.new(mix.outputs[0],t.nodes.get('Background').inputs[0])
if 'draft' not in args:sc.cycles.samples=10
def lamp(p,w,s,c):
    bpy.ops.object.light_add(type='AREA',location=p)
    l=bpy.context.object;l.data.energy=w;l.data.size=s;l.data.color=c;l.rotation_euler=(-l.location).to_track_quat('-Z','Y').to_euler()
lamp((-1.7,-2.3,3),195,2.7,(1,.88,.74));lamp((2,-2,1),88,2,(.68,.86,1));lamp((0,1.3,2),185,1.8,(.61,.84,1))
bpy.ops.object.camera_add(location=(0,-3,0));sc.camera=bpy.context.object
sc.camera.rotation_euler=(math.pi/2,0,0);sc.camera.data.type='ORTHO';sc.camera.data.ortho_scale=.257*6
for i in range(18):
    bpy.ops.import_scene.gltf(filepath=str(folder/f'{i}.glb'))
    ob=bpy.context.selected_objects[0]
    assert len(bpy.context.selected_objects)==1 and ob.type=='MESH' and not ob.data.shape_keys
    ob.location=((i%6-2.5)*.257,0,(1-i//6)*.257)
    ob.rotation_mode='XYZ'
    if tag=='angle':ob.rotation_euler=(.39,0,-.65)
    if tag=='back':ob.rotation_euler=(.1,0,math.pi)
sc.render.filepath=str(out/(tag+'.png'));bpy.ops.render.render(write_still=True)
