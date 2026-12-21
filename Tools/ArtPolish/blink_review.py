"""Sample the GLB's weights on a 30 Hz timeline and cache identical static frames."""
import bpy,sys,math,json,shutil,os,subprocess
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[2]/'output/BlessingProps/throw_v1/v2'
bpy.ops.wm.open_mainfile(filepath=str(root/'cookie.blend'),load_ui=False,use_scripts=False)
sc=bpy.context.scene
folder=root/'_frames'
folder.mkdir(exist_ok=True)
sc.camera.location=(.041,-.45,.038)
sc.camera.rotation_euler=(Vector((0,-.032,0))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
sc.camera.data.ortho_scale=.144
sc.render.resolution_x=768;sc.render.resolution_y=768
sc.cycles.samples=8
sc.render.film_transparent=False
sc.world.use_nodes=True
tree=sc.world.node_tree
mix=tree.nodes.new('ShaderNodeMixRGB')
mix.inputs[1].default_value=(.52,.58,.68,1)
mix.inputs[2].default_value=(.021,.057,.096,1)
tree.links.new(tree.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'],mix.inputs[0])
tree.links.new(mix.outputs[0],tree.nodes.get('Background').inputs[0])
pose={};records=[]
for i in range(150):
    time=i*sc.render.fps/30
    sc.frame_set(int(time),subframe=time-int(time))
    f=folder/f'{i:03}.png'
    sample=tuple(round(k.value,4) for k in list(bpy.data.objects['GingerBlink'].data.shape_keys.key_blocks)[1:])
    assert 0<=sum(sample)<=1.0002
    if sample not in pose:
        sc.render.filepath=str(f)
        bpy.ops.render.render(write_still=True)
        pose[sample]=f
    else:shutil.copyfile(pose[sample],f)
    records.append(sample)
assert sum(1 for a,b in zip(records,records[1:]) if a[0]<.9 and b[0]>=.9)==3
(root/'sampled.json').write_text(json.dumps(records))
print('GLB Blink: 3 complete closures, 150 frames, 30 fps, unique poses',len(pose))
