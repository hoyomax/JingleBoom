"""Validate the shipped GLB under the same studio + dusk light. Native SSS lives in the separate source blend only."""
from pathlib import Path
import bpy,sys,math
from mathutils import Vector
V=Path(__file__).resolve().parents[2]/'output/BlessingProps/throw_v1/snow_v3'
def aim(o):
    o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
def light(p,w,c,s):
    bpy.ops.object.light_add(type='AREA',location=p)
    l=bpy.context.object;l.data.shape='DISK';l.data.energy=w;l.data.size=s;l.data.color=c
    aim(l)
def setup(obj,rig,res,samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.import_scene.gltf(filepath=str(V/(('snow' if obj=='sss' else obj)+'.glb')))
    ball=next(o for o in bpy.context.scene.objects if o.type=='MESH')
    assert len(ball.data.polygons)==12972
    sc=bpy.context.scene
    sc.render.engine='CYCLES';sc.cycles.samples=samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=5;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.025
    sc.render.resolution_x=res;sc.render.resolution_y=res;sc.render.resolution_percentage=100
    sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA'
    sc.render.image_settings.file_format='PNG'
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    sc.world=bpy.data.worlds.new('Skylight')
    if rig=='studio':
        sc.world.color=(.49,.56,.72)
        light((-.16,-.16,.19),.76,(1,.9,.74),.15)
        light((.14,-.18,.06),.33,(.76,.9,1),.14)
        light((.08,.13,.15),1.4,(.6,.84,1),.10)
        light((-.13,.02,.04),.28,(1,.5,.21),.10)
    else:
        sc.world.color=(.18,.22,.29)
        light((.09,.13,.1),1.64,(.61,.89,1),.095)
        light((-.21,-.11,.13),.51,(1,.84,.61),.085)
        light((.04,-.19,.03),.085,(.8,.93,1),.17)
    bpy.ops.object.camera_add(location=(.095,-.38,.072))
    cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=.126;cam.data.clip_start=.002
    aim(cam);sc.camera=cam
    if obj=='sss':
        m=ball.data.materials[0]; t=m.node_tree
        bs=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
        m.name='MAT_Snow_Optical'
        bs.subsurface_method='RANDOM_WALK'
        bs.inputs['Subsurface Weight'].default_value=.76
        bs.inputs['Subsurface Scale'].default_value=.0052
        bs.inputs['Subsurface Radius'].default_value=(.69,.94,1.21)
        for key,val in [('Subsurface IOR',1.31),('Subsurface Anisotropy',.23)]:
            if key in bs.inputs:bs.inputs[key].default_value=val
        bs.inputs['IOR'].default_value=1.31
        bs.inputs['Emission Strength'].default_value=.23
    return sc,ball
def shot(obj,rig,res,samples,prefix,save=False):
    sc,ball=setup(obj,rig,res,samples)
    sc.render.filepath=str(V/(prefix+obj+'_'+rig+'.png'))
    if save:
        sc.render.filepath='//'+obj+'_'+rig+'.png'
        sc.cycles.samples=96
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(V/(obj+'.blend')),compress=True)
        sc.cycles.samples=samples
    bpy.ops.render.render(write_still=True)
mode=sys.argv[sys.argv.index('--')+1]
if mode in ['test','full','retry']:
    for obj in (['snow'] if mode=='retry' else ['before','snow']):
        for rig in ['studio','dusk']:
            shot(obj,rig,960 if mode=='full' else 560,32 if mode=='full' else 8,'' if mode=='full' else 'test_',save=obj=='snow' and rig=='studio' and mode=='full')
if mode=='physical':
    shot('sss','studio',960,72,'',save=True)
if mode=='check':
    for obj in ['sss','snow']:
        bpy.ops.wm.open_mainfile(filepath=str(V/(obj+'.blend')),load_ui=False)
        ball=next(o for o in bpy.context.scene.objects if o.type=='MESH')
        assert len(ball.data.polygons)==12972
        t=ball.data.materials[0].node_tree
        bs=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
        images=[n.image for n in t.nodes if n.type=='TEX_IMAGE']
        assert len(images)==4 and all(i.packed_file and tuple(i.size)==(1024,512) for i in images)
        weight=bs.inputs['Subsurface Weight'].default_value
        assert abs(weight-(.76 if obj=='sss' else 0))<1e-5
        print(obj,len(images),'packed maps, SSS',weight,bs.subsurface_method)
if mode=='turn':
    path=V/'turn'
    path.mkdir(exist_ok=True)
    sc,ball=setup('snow','dusk',512,9)
    sc.render.film_transparent=False
    sc.world.use_nodes=True
    t=sc.world.node_tree;mix=t.nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value=(.18,.22,.29,1);mix.inputs[2].default_value=(.021,.057,.096,1)
    t.links.new(t.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'],mix.inputs[0])
    t.links.new(mix.outputs[0],t.nodes.get('Background').inputs[0])
    sc.render.use_persistent_data=True
    sc.render.fps=30
    ball.rotation_mode='XYZ'
    for i in range(120):
        ball.rotation_euler.z=i*2*math.pi/120
        bpy.context.view_layer.update()
        if i==1:assert abs(ball.matrix_world[1][0])>.04
        sc.render.filepath=str(path/('%03d.png'%i))
        bpy.ops.render.render(write_still=True)
