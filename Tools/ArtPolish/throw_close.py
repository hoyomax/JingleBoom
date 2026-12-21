"""Round-trip the mobile GLBs in Blender. Render exact animation frames and orthographic turn views."""
import bpy,sys,math,json
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parents[2]/'output/BlessingProps/throw_v1'
dest=root/'v2'
def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(p,w,c,s):
    bpy.ops.object.light_add(type='AREA',location=p)
    a=bpy.context.object;a.data.energy=w;a.data.color=c;a.data.size=s;a.data.shape='DISK';aim(a,(0,0,0))
def init(k):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.fps=100
    bpy.ops.import_scene.gltf(filepath=str(dest/(k+'.glb')))
    sc.render.engine='CYCLES';sc.cycles.samples=44 if k=='clock' else 12;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=5;sc.cycles.transparent_max_bounces=14
    sc.render.resolution_percentage=100;sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA'
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    sc.world=bpy.data.worlds.new('Cool skylight');sc.world.color=(.52,.58,.68)
    if k=='clock':
        sc.render.film_transparent=False
        sc.world.use_nodes=True
        tree=sc.world.node_tree
        mix=tree.nodes.new('ShaderNodeMixRGB')
        mix.inputs[1].default_value=(.52,.58,.68,1)
        mix.inputs[2].default_value=(.021,.057,.096,1)
        tree.links.new(tree.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'],mix.inputs[0])
        tree.links.new(mix.outputs[0],tree.nodes.get('Background').inputs[0])
    lamp((-.16,-.16,.19),.74,(1,.91,.8),.16);lamp((.14,-.18,.06),.28,(.76,.9,1),.14)
    lamp((.08,.13,.15),1.55,(.60,.84,1),.10);lamp((-.13,.02,.04),.25,(1,.68,.4),.10)
    bpy.ops.object.camera_add(location=(0,-.4,.04));sc.camera=bpy.context.object
    sc.camera.data.type='ORTHO';sc.camera.data.clip_start=.002
    return sc
def shot(sc,k,tag,x,y,size=.147,c=(0,0,0),frame=0,res=720):
    sc.frame_set(frame)
    sc.camera.location=Vector(c)+Vector((x,-1,y))*.4;aim(sc.camera,c)
    sc.camera.data.ortho_scale=size
    sc.render.resolution_x=res;sc.render.resolution_y=res
    sc.render.filepath=str(dest/(k+tag+'.png'))
    if k=='cookie':print('LIDS',tag,[round(v.value,3) for v in bpy.data.objects['GingerBlink'].data.shape_keys.key_blocks])
    bpy.ops.render.render(write_still=True)
for k in sys.argv[sys.argv.index('--')+1:]:
    sc=init(k)
    shot(sc,k,'',.25,.17)
    if k=='cookie':
        shot(sc,k,'_face',0,.01,.088,(0,-.032,.0003))
        shot(sc,k,'_half',0,.01,.088,(0,-.032,.0003),90)
        shot(sc,k,'_closed',0,.01,.088,(0,-.032,.0003),96)
        shot(sc,k,'_side',.85,.025,.068,(.006,-.032,-.006))
    else:
        shot(sc,k,'_side',1.26,.21)
        shot(sc,k,'_front',0,.035)
    sc.frame_set(0)
    sc.frame_end=500
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/(k+'.blend')),compress=True)
