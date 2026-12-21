"""Reproject native dual-ring input traces with release GLBs, for layout QA.
This is a grip/placement preview; it does not emulate PICO tracking or skeletal poses."""
import sys, io, os, json, struct, subprocess
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/PropRings'
ASSETS=ROOT/'app/src/main/assets'
sys.path[:0]=[str(ROOT/'output/HatLab/_work/lib'),str(ROOT/'Tools/HatMotion')]
from model import read_glb,affine,rot
import moderngl as gl
W,H=1440,900
ctx=gl.create_standalone_context()
fbo=ctx.simple_framebuffer((W,H),samples=4)
out=ctx.simple_framebuffer((W,H))
fbo.use()
ctx.enable(gl.DEPTH_TEST|gl.BLEND)
ctx.blend_func=gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
prog=ctx.program(vertex_shader="""#version 330
in vec3 pos,norm;
in vec2 uv;
uniform mat4 clip,world;
out vec3 n,v;
out vec2 st;
void main(){
 vec4 p=world*vec4(pos,1);
 n=normalize(mat3(world)*norm);v=-p.xyz;st=uv;gl_Position=clip*p;
}""",fragment_shader="""#version 330
in vec3 n,v;
in vec2 st;
uniform sampler2D albedo;
uniform vec4 tint;
uniform float shiny;
out vec4 col;
void main(){
 vec3 N=normalize(n),V=normalize(v);
 if(!gl_FrontFacing) N=-N;
 vec4 base=texture(albedo,st);
 vec3 c=pow(base.rgb,vec3(2.2))*tint.rgb;
 vec3 L=normalize(vec3(-.55,.82,.65));
 float diff=max(dot(N,L),0.);
 float edge=pow(1.-max(0.,dot(V,N)),3.);
 vec3 shade=vec3(.41,.47,.56)+vec3(1.,.91,.83)*diff*.88;
 vec3 spec=vec3(.89,.95,1.)*pow(max(dot(normalize(L+V),N),0.),32.)*shiny;
 vec3 rgb=c*shade + spec + vec3(.15,.23,.33)*edge*(.35+.65*max(0.,N.y));
 rgb=rgb/(.97+.17*rgb);
 col=vec4(pow(rgb,vec3(1./2.2)),tint.a*base.a);
}""")
sky=ctx.program(vertex_shader="""#version 330
out vec2 xy;
void main(){xy=vec2(gl_VertexID==1?3:-1,gl_VertexID==2?3:-1);gl_Position=vec4(xy,.9999,1.);}""",fragment_shader="""#version 330
in vec2 xy; out vec4 c;
void main(){
 float q=clamp(1.-.6*length(xy-vec2(0.,.18)),0.,1.);
 vec3 col=mix(vec3(.034,.063,.114),vec3(.14,.255,.32),q);
 c=vec4(col,1.);
}""")
back=ctx.vertex_array(sky,[])
def uniform(name,m):
 prog[name].write(np.array(m.T,dtype='f4').tobytes())
fy=1/np.tan(np.deg2rad(32.))
a=np.deg2rad(14.)
cam=np.array([[1,0,0,0],[0,np.cos(a),-np.sin(a),0],[0,np.sin(a),np.cos(a),0],[0,0,0,1]])
proj=np.array([[fy*H/W,0,0,0],[0,fy,0,0],[0,0,-1.002,-.04],[0,0,-1,0]])@cam
uniform('clip',proj)
white=ctx.texture((1,1),4,b'\xff'*4)
cache={}
def load(p):
 if p in cache:return cache[p]
 g,read,_=read_glb(p)
 raw=p.read_bytes()
 start=28+struct.unpack_from('<I',raw,12)[0]
 textures={}
 def tex(i):
  if i not in textures:
   view=g['bufferViews'][g['images'][g['textures'][i]['source']]['bufferView']]
   j=start+view.get('byteOffset',0)
   im=Image.open(io.BytesIO(raw[j:j+view['byteLength']])).convert('RGBA')
   t=ctx.texture(im.size,4,im.tobytes())
   t.build_mipmaps();textures[i]=t
  return textures[i]
 parts=[]
 def visit(i,m):
  n=g['nodes'][i]
  local=affine(rot(n.get('rotation',[0,0,0,1]))@np.diag(n.get('scale',[1]*3)),n.get('translation',[0]*3))
  if 'matrix' in n:local=np.array(n['matrix']).reshape(4,4).T
  m=m@local
  for child in n.get('children',[]):visit(child,m)
  if 'mesh' not in n:return
  for part in g['meshes'][n['mesh']]['primitives']:
   attr=part['attributes'];pos=read(attr['POSITION']);normal=read(attr['NORMAL'])
   uv=read(attr['TEXCOORD_0']) if 'TEXCOORD_0' in attr else np.zeros((len(pos),2))
   mat=g['materials'][part['material']];pbr=mat.get('pbrMetallicRoughness',{})
   albedo=tex(pbr['baseColorTexture']['index']) if 'baseColorTexture' in pbr else white
   data=ctx.buffer(np.column_stack((pos,normal,uv)).astype('f4').tobytes())
   faces=ctx.buffer(read(part['indices']).astype('u4').tobytes()) if 'indices' in part else None
   vao=ctx.vertex_array(prog,[(data,'3f 3f 2f','pos','norm','uv')],faces)
   parts.append((m,vao,albedo,tuple(pbr.get('baseColorFactor',[1]*4)),.04+.23*(1-pbr.get('roughnessFactor',.7)),mat.get('alphaMode')=='BLEND'))
 for i in g['scenes'][g.get('scene',0)]['nodes']:visit(i,np.eye(4))
 cache[p]=sorted(parts,key=lambda a:a[-1]);return cache[p]
def draw(path,p,q,scale):
 if scale<.001:return
 obj=affine(rot(q)*scale,np.array(p)-[0,1.6,0])
 for m,vao,tex,color,shiny,blend in load(path):
  uniform('world',obj@m)
  prog['tint'].value=color
  prog['shiny'].value=shiny
  tex.use()
  vao.render()
def frame(data):
 fbo.clear(0,0,0,1)
 back.render(vertices=3)
 for i in range(6):
  h=data[32+96*i:][:12]; k=(int(data[663])>>(4*i))&15
  if h[1]>.5 and k:
   draw(ASSETS/f'winter/hat_{k}.glb',h[3:6],h[6:10],h[10])
 for i in range(4):
  b=data[608+12*i:][:12];idx=(int(data[31])>>(8+3*i))&7
  if int(b[0]) not in (1,3,4):continue
  name=['snow','pig','clock','coal','cookie','turkey'][idx]
  q=np.r_[b[9:12],np.sqrt(max(0.,1-np.dot(b[9:12],b[9:12])))]
  draw(ASSETS/f'props/{name}.glb',b[2:5],q,b[8]/(.0504 if idx==0 else .059))
 ctx.copy_framebuffer(out,fbo)
 return out.read(components=3,alignment=1)
trace=np.fromfile(OUT/'rings.f32',dtype='f4').reshape(-1,664)[::3]
print(len(trace),ctx.info['GL_RENDERER'],flush=True)
if len(sys.argv)>1:
 for k in map(int,sys.argv[1:]):
  data=frame(trace[k]);Image.frombytes('RGB',(W,H),data,'raw','RGB',0,-1).save(OUT/f'layout{k}.png')
else:
 ffmpeg=max((Path(os.environ['LOCALAPPDATA'])/'Programs/Flova/resources/bundled-tools/win32-x64/ffmpeg').glob('*/ffmpeg.exe'))
 cmd=[str(ffmpeg),'-loglevel','error','-y','-f','rawvideo','-s',f'{W}x{H}','-pix_fmt','rgb24','-r','30','-i','pipe:0','-vf','vflip','-c:v','libx264','-preset','veryfast','-threads','4','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(OUT/'DualRings.mp4')]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for k,row in enumerate(trace):
  data=frame(row);proc.stdin.write(data)
  if k in (0,83,283,366,495):Image.frombytes('RGB',(W,H),data,'raw','RGB',0,-1).save(OUT/f'layout{k}.png')
 proc.stdin.close()
 if proc.wait():raise RuntimeError('ffmpeg')
 print('PASS',len(trace),'frames')
