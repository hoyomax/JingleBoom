"""Blender 5.2 side-by-side offline inspection. Pass directory containing tails/ after --."""
import bpy,os,sys
from mathutils import Vector
from contextlib import redirect_stdout
from pathlib import Path
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=30
root=Path('app/src/main/assets').absolute()
def glb(name):
 old=set(s.objects)
 with open(os.devnull,"w") as sink, redirect_stdout(sink):
  bpy.ops.import_scene.gltf(filepath=str(root/name),import_pack_images=True)
 return sorted([o for o in s.objects if o not in old],key=lambda o:o.name)

import numpy as np, struct
from math import pi, sin, cos
from mathutils import Quaternion
tmp=Path(sys.argv[sys.argv.index('--')+1]).resolve()
V=Vector
rx=lambda t:Quaternion((1,0,0),t)
rz=lambda t:Quaternion((0,0,1),t)
def unit(o,k):o.scale=(k,k,k)
def node(name,data=None,p=None):
 o=bpy.data.objects.new(name,data);s.collection.objects.link(o);o.parent=p
 o.rotation_mode='QUATERNION'
 return o
def seto(o,pos,q=None,sc=None):
 o.location=pos
 if q is not None:o.rotation_quaternion=q
 if sc is not None:unit(o,sc)
def geo(name,v,f,mat,p=None,smooth=False):
 me=bpy.data.meshes.new(name)
 me.from_pydata(v,[],f);me.update()
 if mat:me.materials.append(mat)
 if smooth:
  for poly in me.polygons:poly.use_smooth=True
 o=node(name,me,p)
 o.visible_shadow=False
 return o
def newmat(name):
 m=bpy.data.materials.new(name);m.use_nodes=True
 n=m.node_tree.nodes;n.clear()
 out=n.new('ShaderNodeOutputMaterial')
 return m,n,m.node_tree.links.new,out.inputs[0]
def glow(rgb,v=1,a=1):
 m,n,w,out=newmat('Light')
 em=n.new('ShaderNodeEmission');em.inputs[0].default_value=(*rgb,1);em.inputs[1].default_value=v
 if a>=1:w(em.outputs[0],out)
 else:
  mx=n.new('ShaderNodeMixShader');mx.inputs[0].default_value=a
  w(n.new('ShaderNodeBsdfTransparent').outputs[0],mx.inputs[1]);w(em.outputs[0],mx.inputs[2]);w(mx.outputs[0],out)
 return m
def area(xyz,p,c,size):
 ld=bpy.data.lights.new('box','AREA')
 ld.energy=p;ld.color=c;ld.shape='DISK';ld.size=size
 ob=node('box',ld);ob.location=xyz
 ob.rotation_quaternion=(V((0,1,1))-ob.location).to_track_quat('-Z','Y')
def rigsetup():
 s.render.engine='CYCLES'
 pref=bpy.context.preferences.addons['cycles'].preferences
 pref.compute_device_type='OPTIX';pref.get_devices()
 for d in pref.devices:d.use=d.type=='OPTIX'
 s.cycles.device='GPU';s.cycles.samples=7;s.cycles.max_bounces=2
 s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=1
 s.cycles.transparent_max_bounces=48;s.cycles.use_denoising=True;s.cycles.denoiser='OPTIX'
 s.cycles.use_adaptive_sampling=False
 s.cycles.sample_clamp_indirect=2.5
 s.render.use_persistent_data=True;s.render.resolution_percentage=100
 s.render.resolution_x=1280;s.render.resolution_y=720
 s.world=bpy.data.worlds.new('MR')
 s.world.use_nodes=True
 n=s.world.node_tree.nodes;w=s.world.node_tree.links.new
 bg=n.get('Background')
 path=n.new('ShaderNodeLightPath');mx=n.new('ShaderNodeMixRGB')
 w(path.outputs[0],mx.inputs[0]);mx.inputs[1].default_value=(.26,.285,.323,1)
 mx.inputs[2].default_value=(.012,.023,.047,1)
 w(mx.outputs[0],bg.inputs[0])
 area((-1.8,-1.6,3.8),165,(1,.73,.52),2.4)
 area((1.85,-.6,2.35),95,(.57,.78,1),1.85)
 area((.45,3.25,3.4),146,(1,.37,.135),1.5)
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
 tree=bpy.data.node_groups.new("MR bloom",'CompositorNodeTree');s.compositing_node_group=tree
 tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
 n=tree.nodes;w=tree.links.new
 out=n.new('NodeGroupOutput');rl=n.new('CompositorNodeRLayers')
 gl=n.new('CompositorNodeGlare');gl.inputs['Type'].default_value='Fog Glow'
 gl.inputs['Threshold'].default_value=1.25;gl.inputs['Strength'].default_value=.51
 gl.inputs['Size'].default_value=.435;gl.inputs['Quality'].default_value='Low'
 w(rl.outputs[0],gl.inputs[0]);w(gl.outputs[0],out.inputs[0])
 cam=node('Player',bpy.data.cameras.new("HMD"))
 s.camera=cam;cam.data.clip_start=.023;cam.data.clip_end=55
 return cam
cam=rigsetup()
def inkmat(add):
 m,n,w,out=newmat('Volume04')
 attr=n.new('ShaderNodeVertexColor');attr.layer_name='Ink'
 em=n.new('ShaderNodeEmission');w(attr.outputs[0],em.inputs[0])
 em.inputs[1].default_value=1.32
 if add==2:
  tex=n.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(root/'volume04/flight.png'),check_existing=True)
  mult=n.new('ShaderNodeMixRGB');mult.blend_type='MULTIPLY';mult.inputs[0].default_value=1
  w(attr.outputs[0],mult.inputs[1]);w(tex.outputs[0],mult.inputs[2]);w(mult.outputs[0],em.inputs[0])
 if add:
  mx=n.new('ShaderNodeAddShader')
  w(n.new('ShaderNodeBsdfTransparent').outputs[0],mx.inputs[0]);w(em.outputs[0],mx.inputs[1]);w(mx.outputs[0],out)
 else:w(em.outputs[0],out)
 return m

def drawmesh(name,streams):
 path=tmp/'tails'/name
 for ob in streams:ob.hide_render=True
 assert path.is_file()
 with path.open('rb') as f:
  for idx,ob in enumerate(streams):
   count=struct.unpack('>I',f.read(4))[0]
   if not count:continue
   a=np.fromfile(f,'>u4',count=count).reshape(-1,6 if idx==2 else 4)
   pos=a[:,:3].copy().view('>f4').astype(np.float32)[:,[0,2,1]];pos[:,1]*=-1
   col=((a[:,3:4]>>np.array([0,8,16,24]))&255).astype(np.float32)/255
   me=ob.data
   me.clear_geometry()
   if idx==2:
    tri=np.arange(len(pos)).reshape(-1,4)[:,[0,1,2,2,1,3]].reshape(-1,3)
    me.from_pydata(pos.tolist(),[],tri.tolist());me.update()
    uv=me.uv_layers.get('Atlas') or me.uv_layers.new(name='Atlas')
    tc=a[:,4:6].copy().view('>f4').astype(np.float32);tc[:,1]=1-tc[:,1]
    uv.data.foreach_set('uv',tc[tri.ravel()].ravel())
   else:
    me.from_pydata(pos.tolist(),[],np.arange(len(pos)).reshape(-1,3).tolist());me.update()
   data=me.color_attributes.get('Ink') or me.color_attributes.new(name='Ink',type='FLOAT_COLOR',domain='POINT')
   data.data.foreach_set('color',col.ravel())
   ob.hide_render=False

s.render.resolution_x=1664;s.render.resolution_y=936
s.render.fps=24
s.frame_start=0;s.frame_end=287
cam.data.type='ORTHO';cam.data.ortho_scale=4.60
cam.rotation_quaternion=rx(pi/2);cam.location=(0,-2,1.45)
gold=glow((1,.563,.136),1.2)
ivory=glow((.88,.94,1),1.24)
sky=glow((.39,.73,.94),.86)
font=bpy.data.fonts.load(str(Path(os.environ['WINDIR'])/'Fonts/msyhbd.ttc'))
def label(t,x,z,sz,mat):
 c=bpy.data.curves.new('Label','FONT');c.body=t;c.font=font;c.size=sz;c.align_y='CENTER'
 c.materials.append(mat)
 o=node('Legend',c)
 seto(o,(x,.5,z),rx(pi/2))
 return o
label('NOEL     /     12  FLIGHT  TRAILS',-2.21,2.603,.097,gold)
label('游戏尾流数据    /    侧向跟拍    /    1/3 倍速    /    离线模拟',.35,2.603,.076,sky)
for z in (2.49,1.34):
 line=geo('Divider',[(-2.2,1,z),(2.2,1,z),(2.2,1,z+.0035),(-2.2,1,z+.0035)],[(0,1,2,3)],glow((.036,.096,.157)))
mats=[inkmat(i) for i in range(3)]
batches=[[geo('Volume04',[],[],m) for m in mats] for _ in range(4)]
names='圣诞树 雪人 驯鹿 姜饼人 拐杖糖 冰晶温度计 铃铛贝雷 弹簧礼盒 苹果糖 圣诞球 圣诞袜 圣诞烟囱'.split()
spells='鎏金星屑 极光初雪 飞跃鹿迹 香草糖霜 薄荷旋涡 冰火棱镜 金铃乐章 惊喜彩爆 苹果蜜糖 琉璃星环 满袋糖果 炉火流云'.split()
actors=[]
for k in range(12):
 obs=glb('winter/hat_'+str(k+1)+'.glb')
 rig=node("Item")
 for o in obs:
  if o.name.startswith('Icosphere'):o.hide_render=True;continue
  if not o.parent:o.parent=rig
  if o.type=='MESH' and o.data.shape_keys:o.data.shape_keys.animation_data_clear()
 bpy.context.view_layer.update()
 vs=[o.matrix_world@Vector(v) for o in obs if o.type=='MESH' and not o.hide_render for v in o.bound_box]
 low=V(min(v[j] for v in vs) for j in range(3));high=V(max(v[j] for v in vs) for j in range(3))
 for o in obs:
  if o.animation_data:o.animation_data_clear()
 cell=k%4
 cx=-1.14+2.28*(cell%2);cz=1.878-1.15*(cell//2)
 widgets=[label('%02d'%(k+1),cx-1.06,cz+.48,.11,gold),
          label(names[k],cx-.89,cz+.48,.101,ivory),
          label(spells[k],cx+.65,cz+.48,.083,sky)]
 actors.append((rig,[o for o in obs if not o.hide_render]+widgets,(low+high)*.5,.46/max(high-low),cx,cz))
def update(scene,*args):
 page,n=divmod(scene.frame_current,96)
 t=(n-44)/72
 for k,(rig,objs,pivot,sc,cx,cz) in enumerate(actors):
  active=k//4==page
  for obj in objs:obj.hide_render=not active
  if not active:continue
  lane=batches[k%4]
  drawmesh('side_%s_%s.bin'%(k,n),lane)
  center=V((cx+.69-.64*(1-min(1,n/30))**2,2,cz+.038*sin(t*4.2)))
  for ob in lane:ob.location=center-V((.6+3.8*t,2+.32*t,1.442+.35*t))
  q=rz(-.17+.26*sin(t*3.1))@rx(.065*cos(t*5.5))
  seto(rig,center-q@(pivot*sc),q,sc)
bpy.app.handlers.frame_change_pre.append(update)
if '--check' in sys.argv:
 for f in (49,145,241):
  s.frame_set(f)
  s.render.filepath=str(tmp/('check%d.png'%f))
  bpy.ops.render.render(write_still=True)
else:
 s.render.image_settings.media_type='VIDEO';s.render.image_settings.file_format='FFMPEG'
 s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264';s.render.ffmpeg.constant_rate_factor='PERC_LOSSLESS'
 s.render.ffmpeg.ffmpeg_preset='REALTIME'
 s.render.filepath=str(tmp/'twelve.mp4');s.render.use_file_extension=False
 s.frame_set(0)
 bpy.ops.render.render(animation=True)
