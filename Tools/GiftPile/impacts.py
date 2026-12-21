"""Render the release Kotlin buffers with a desktop GL camera. No simulated GPU polish."""
import io,sys,struct,subprocess,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'output/HatLab/_work/lib'),str(ROOT/'Tools/HatMotion')]
import moderngl as gl
from model import *
from PIL import Image,ImageFont,ImageDraw
DST=ROOT/'output/GiftPile/LeftDeck/Pico/Impacts'
ctx=gl.create_standalone_context(require=330)
camera="""vec4 proj(vec3 pos){
vec3 p=pos-vec3(0,1.55,2.);
return vec4(p.x*2.36/aspect,p.y*2.36,-p.z-0.5,-p.z);
}
"""
prog=ctx.program(vertex_shader="""#version 330
uniform float aspect;
in vec3 p; in vec4 c; out vec4 v;
"""+camera+"""void main(){gl_Position=proj(p);v=c;}""",fragment_shader="""#version 330
in vec4 v;out vec4 frag;void main(){frag=v;}""")
model=ctx.program(vertex_shader="""#version 330
uniform float aspect;
uniform float t;
in vec3 p;in vec3 n;in vec2 uv;
out vec3 N;out vec2 coord;
"""+camera+"""void main(){
gl_Position=proj(p+vec3(-t*1.69,1.55+t*1.16,-t*3.0));N=n;coord=uv;
}""",fragment_shader="""#version 330
in vec3 N;in vec2 coord;uniform sampler2D tex;uniform vec4 tint;
out vec4 frag;
void main(){vec3 n=normalize(N);vec3 l=normalize(vec3(-.33,.69,1));
float d=max(0.,dot(n,l));float s=pow(max(0.,dot(n,normalize(l+vec3(0,0,1)))),48.);
vec4 c=texture(tex,coord)*tint;
frag=vec4(pow(c.rgb,vec3(2.2))*(.36+.88*d)+vec3(.31*s),c.a);}
""")
quad="""#version 330
out vec2 uv;void main(){uv=vec2(gl_VertexID==1?2.:0.,gl_VertexID==2?2.:0.);
gl_Position=vec4(uv*2.-1.,0.,1.);}"""
bg=ctx.vertex_array(ctx.program(vertex_shader=quad,fragment_shader="""#version 330
in vec2 uv;out vec4 frag;
void main(){
vec2 p=uv-.5;
frag=vec4(vec3(.002,.005,.016)+vec3(.011,.027,.037)*exp(-7.*dot(p,p))+.006*uv.y,1.);}
"""),[])
post=ctx.vertex_array(ctx.program(vertex_shader=quad,fragment_shader="""#version 330
in vec2 uv;uniform sampler2D tex;out vec4 frag;
void main(){frag=vec4(pow(texture(tex,uv).rgb,vec3(1./2.2)),1.);}"""),[])
vbo=ctx.buffer(reserve=5200*3*16,dynamic=True)
vao=ctx.vertex_array(prog,[(vbo,'3f 4f1','p','c')])
def read(i):
 a=[]
 with (DST/f'impact{i}.bin').open('rb') as fp:
  for _ in range(141):
   p=[]
   for j in range(2):
    count,=struct.unpack('>I',fp.read(4))
    p.append(np.frombuffer(fp.read(count*4),'>u4').astype('<u4').tobytes())
   a.append(p)
 return a
def actor(name):
 path=ROOT/'app/src/main/assets/props'/f'{name}.glb'
 d,r,_=read_glb(path)
 raw=path.read_bytes();raw=raw[28+struct.unpack_from('<I',raw,12)[0]:]
 items=[]
 def visit(i,m):
  node=d['nodes'][i]
  tr=affine(rot(node.get('rotation',[0,0,0,1]))@np.diag(node.get('scale',[1,1,1])),node.get('translation',[0,0,0]))
  tr=m@tr
  for prim in d['meshes'][node['mesh']]['primitives']:
   mat=d['materials'][prim['material']]
   pbr=mat['pbrMetallicRoughness']
   attr=prim['attributes']
   v=r(attr['POSITION'])@tr[:3,:3].T+tr[:3,3]
   n=r(attr['NORMAL'])@np.linalg.inv(tr[:3,:3])
   uv=r(attr['TEXCOORD_0']) if 'TEXCOORD_0' in attr else np.zeros((len(v),2))
   tex=pbr.get('baseColorTexture')
   if tex is not None:
    view=d['bufferViews'][d['images'][d['textures'][tex['index']]['source']]['bufferView']]
    off=view.get('byteOffset',0)
    im=Image.open(io.BytesIO(raw[off:off+view['byteLength']])).convert('RGBA')
    im.thumbnail((512,512))
   else:im=Image.new('RGBA',(2,2),'white')
   texture=ctx.texture(im.size,4,im.tobytes());texture.build_mipmaps()
   geo=ctx.vertex_array(model,[(ctx.buffer(np.c_[v,n,uv].astype('f4').tobytes()),'3f 3f 2f','p','n','uv')],ctx.buffer(r(prim['indices']).astype('u4').tobytes()))
   items.append((mat.get('alphaMode')=='BLEND',geo,texture,pbr.get('baseColorFactor',[1]*4)))
  for j in node.get('children',[]):visit(j,tr)
 for i in d['scenes'][0]['nodes']:visit(i,np.eye(4))
 return sorted(items,key=lambda a:a[0])
actors=[actor(k) for k in ['snow','pig','clock','coal','cookie','turkey']]
streams=[read(i) for i in range(12,18)]
def targets(w,h):
 global fb,dst,linear,res,aspect
 aspect=w/h
 prog['aspect']=model['aspect']=aspect
 fb=ctx.framebuffer(ctx.renderbuffer((w,h),4,samples=4,dtype='f2'),ctx.depth_renderbuffer((w,h),samples=4))
 linear=ctx.texture((w,h),4,dtype='f2')
 res=ctx.framebuffer(linear)
 dst=ctx.simple_framebuffer((w,h))
def render(i,j):
 fb.use();fb.depth_mask=True;fb.clear(0,0,0,1,depth=1)
 ctx.disable(gl.BLEND|gl.DEPTH_TEST);bg.render(vertices=3)
 ctx.enable(gl.DEPTH_TEST)
 if j<20:
  model['t']=(j-20)/60
  for alpha,mesh,tex,tint in actors[i]:
   if alpha:
    ctx.enable(gl.BLEND);ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
   model['tint']=tint;tex.use();mesh.render()
  ctx.disable(gl.BLEND)
 for k,a in enumerate(streams[i][j]):
  if not a:continue
  if k:ctx.enable(gl.BLEND);ctx.blend_func=gl.ONE,gl.ONE;fb.depth_mask=False
  vbo.write(a);vao.render(vertices=len(a)//16)
 ctx.disable(gl.BLEND|gl.DEPTH_TEST)
 ctx.copy_framebuffer(res,fb);dst.use();linear.use();post.render(vertices=3)
 return Image.frombytes('RGB',dst.size,dst.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
titles=['雪球','金猪存钱罐','冰冻闹钟','幸运煤球','姜饼砖','圣诞火鸡']
font=lambda size:ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',size)
bold=font(30);sm=font(17);caption=font(21)
targets(560,484)
def sheet(frames):
 im=Image.new('RGB',(1680,1056),'#080f1b')
 for i,j in enumerate(frames):
  x=i%3*560;y=i//3*484+88
  im.paste(render(i,j),(x,y))
  d=ImageDraw.Draw(im)
  d.text((x+25,y+19),f'{i+1:02}',fill='#ecc884',font=sm)
  d.text((x+61,y+14),titles[i],fill='#f4f3f0',font=caption)
 d.text((28,22),'礼物炮  /  飞行轨迹',fill='#fff5e6',font=bold)
 d.text((1643,44),'游戏网格离线回放    ·    非头显录制',anchor='rm',font=caption,fill='#a8b8ca')
 return im
for j in [16]:
 sheet([j]*6).save(DST/f'frame{j}.jpg',quality=93)
sheet([14]*6).save(DST/'Trails.jpg',quality=95)
targets(960,540)
shot=Image.new('RGB',(1920,1080))
for i,j in enumerate((17,24,32,45)):
 im=render(0,j)
 draw=ImageDraw.Draw(im)
 draw.text((36,29),['飞行   /   细雪尾迹','命中后  0.07 秒','命中后  0.20 秒','命中后  0.42 秒'][i],font=caption,fill='#fff5e6')
 shot.paste(im,(960*(i%2),540*(i//2)))
shot.save(DST/'Snow.jpg',quality=95)
if '--video' in sys.argv:
 ff=next((Path(os.getenv('LOCALAPPDATA'))/'Programs/Flova/resources/bundled-tools/win32-x64/ffmpeg').glob('*/ffmpeg.exe'))
 args=[str(ff),'-y','-hide_banner','-loglevel','error','-f','rawvideo','-s','1920x1080','-pix_fmt','rgb24','-r','60','-i','-','-c:v','h264_nvenc','-preset','p5','-cq','16','-pix_fmt','yuv420p','-movflags','+faststart',str(DST/'Snow.mp4')]
 targets(1920,1080)
 with subprocess.Popen(args,stdin=subprocess.PIPE) as pipe:
  for slow in [False,True]:
   for j in (range(110) if not slow else range(7,77)):
    im=render(0,j)
    d=ImageDraw.Draw(im)
    d.text((74,52),'雪球   /   '+('四倍慢放' if slow else '正常速度'),font=bold,fill='#fff5e6')
    d.text((1846,73),'游戏网格离线回放    ·    非头显录制',anchor='rm',font=caption,fill='#cad6e3')
    data=im.tobytes()
    for _ in range(4 if slow else 1):pipe.stdin.write(data)
 if pipe.returncode:raise SystemExit(pipe.returncode)
