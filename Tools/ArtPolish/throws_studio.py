"""Inspect the very GLBs used by the package, under neutral two-colour studio lighting."""
import bpy,math,sys
from pathlib import Path
from mathutils import Vector
folder=Path(__file__).resolve().parents[2]/'output/BlessingProps/throw_v1'
def point(obj,p):
    obj.rotation_euler=(Vector(p)-obj.location).to_track_quat('-Z','Y').to_euler()
def lamp(x,y,z,pow,color,size):
    bpy.ops.object.light_add(type='AREA',location=(x,y,z))
    a=bpy.context.object
    a.data.energy=pow;a.data.color=color;a.data.shape='DISK';a.data.size=size
    point(a,(0,0,0))
for name in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['snow','pig','clock','cookie','coal','turkey']):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(folder/'mobile'/(name+'.glb')))
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.samples=8
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=3
    scene.render.resolution_x=640;scene.render.resolution_y=640
    scene.render.resolution_percentage=100
    scene.render.film_transparent=True
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.world=bpy.data.worlds.new('Soft fill');scene.world.color=(.49,.56,.72)
    lamp(-.16,-.16,.19,.76,(1,.9,.74),.15)
    lamp(.14,-.18,.06,.33,(.76,.9,1),.14)
    lamp(.08,.13,.15,1.4,(.6,.84,1),.10)
    lamp(-.13,.02,.04,.28,(1,.5,.21),.10)
    bpy.ops.object.camera_add(location=(.095,-.38,.072))
    cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=.147 if name!='snow' else .126
    cam.data.clip_start=.002;point(cam,(0,0,0));scene.camera=cam
    scene.render.filepath=str(folder/(name+'.png'))
    bpy.ops.render.render(write_still=True)
