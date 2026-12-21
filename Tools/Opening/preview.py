"""Standalone perspective replay of release GiftFlight / VolumeWorld data. Not a headset capture."""
from pathlib import Path
import sys, math, struct, io, subprocess
import numpy as np
from PIL import Image
sys.path[:0]=['output/FXVolume/deps','Tools/FXVolume']
from model import read_glb,rot
import moderngl as gl
root=Path("app/src/main/assets/opening")
out=Path("output/OpeningQA")
ctx=gl.create_standalone_context(require=430)
studio='--studio' in sys.argv
slow='--slow' in sys.argv
W,H=(1400,1400) if studio else (1280,720)
fbo=ctx.simple_framebuffer((W,H),samples=4)
target=ctx.simple_framebuffer((W,H))
def shader(v,f):
    return ctx.program(vertex_shader='#version 330\n'+v,fragment_shader='#version 330\n'+f)
bg=shader("""
out vec2 st;
void main() {
    st=vec2(gl_VertexID==1?3:-1,gl_VertexID==2?3:-1);gl_Position=vec4(st,.99999,1);
}""","""
in vec2 st; uniform float studio; uniform mat4 inverseVP; uniform vec3 eye; uniform vec4 basket,lid;out vec4 col;
float shadow(vec4 b,vec2 x,float w){
    float u=length(x-b.xz)/max(.001,b.w*w);
    return .51*exp(-u*u*1.4)*exp(-max(b.y,0.)*2.)*min(b.w*10.,1.);
}
void main(){
    vec4 p=inverseVP*vec4(st,0.,1.);vec3 d=normalize(p.xyz/p.w-eye);
    float t=-eye.y/min(-.0001,d.y);vec2 x=eye.xz+t*d.xz;
    vec3 base=mix(vec3(.055,.12,.17), vec3(.22,.34,.38), smoothstep(-.6,.2,d.y));
    if(t<7.) {
       vec2 b=mat2(.81,-.59,.59,.81)*x;
       float u=b.x*4., v=b.y*.89+floor(u)*.37;
       float joint=min(1.,min(abs(fract(u+.5)-.5)*60.,abs(fract(v+.5)-.5)*250.));
       float tone=sin(123.*floor(u+.5)+floor(v+.5)*39.)*.024+sin(48.*u+sin(v*18.))*.009;
       vec3 wood=(vec3(.39,.313,.27)+tone)*(.91+.09*joint);
       if (studio>.5) wood=vec3(.12,.28,.34)*(.8+.2*cos(x.x/2.));
       wood*=1.-shadow(basket,x,.83)-shadow(lid,x,.88);
       base=mix(wood,base,smoothstep(1.7,7.,t));
    }
    col=vec4(base*(1.-.145*dot(st,st)),1.);
}""")
back=ctx.vertex_array(bg,[])
bg["studio"].value=float(studio)
depth=ctx.depth_texture((2048,2048))
depth.compare_func='';depth.repeat_x=depth.repeat_y=False
shadowpass=ctx.framebuffer(depth_attachment=depth)
shade=shader("""
uniform mat4 lamp,model;in vec3 v;
void main(){gl_Position=lamp*model*vec4(v,1.);}
""","void main(){}")
axis=np.array([-.53,.8,.41]);axis/=np.linalg.norm(axis)
right=np.cross([0,1,0],axis);right/=np.linalg.norm(right)
lamp=np.eye(4)
lamp[:3,:3]=np.stack([right/1.62,np.cross(axis,right)/1.62,-axis/3.])
lamp[:3,3]=-lamp[:3,:3]@np.array([0,.87,-1.23])
shade['lamp'].write(lamp.T.astype('f4').tobytes())
mesh=shader("""
uniform mat4 VP;uniform mat4 model;in vec3 v,n;in vec2 uv;out vec2 st;out vec3 norm,world;
void main(){vec4 p=model*vec4(v,1);st=uv;world=p.xyz;norm=mat3(model)*n;gl_Position=VP*p;}
""","""
in vec2 st;in vec3 norm,world;
uniform mat4 lamp; uniform sampler2D shadowmap;
float contact(vec3 p,vec3 n) {
    vec3 q=(lamp*vec4(p+n*.0024,1)).xyz*.5+.5;
    if(min(q.x,q.y)<.015||max(q.x,q.y)>.985)return 1.;
    float shadow=0.;
    for(int i=0;i<20;i++){
        float k=float(i)+.5;
        vec2 d=vec2(cos(k*2.4),sin(k*2.4))*.0011*sqrt(k);
        float z=texture(shadowmap,q.xy+d).r;
        shadow+=smoothstep(.0006,.0026,q.z-z);
    }
    return 1.-shadow*.05;
}
uniform sampler2D albedo; uniform vec4 tint; uniform vec3 eye;uniform float blend;
out vec4 col;
void main(){
   vec3 n=normalize(norm),v=normalize(eye-world),l=normalize(vec3(-.53,.80,.41));
   vec4 a=texture(albedo,st);
   vec3 rgb=pow(a.rgb,vec3(2.2))*tint.rgb;
   float f=max(0.,dot(n,l));
   float rim=pow(1.-abs(dot(n,v)),4.)*max(0.,dot(n,normalize(vec3(.65,.72,-.79))));
   float ao=contact(world,n);
   vec3 light=(vec3(.48,.51,.59)+.18*n.y)*(.67+.33*ao)+ao*f*vec3(1.05,.93,.81);
   vec3 c=rgb*light+vec3(1.,.83,.61)*.115*ao*pow(max(0.,dot(n,normalize(v+l))),32.)+rim*vec3(.29,.25,.18);
   col=vec4(pow(c,vec3(1./2.2)),mix(1.,tint.a*a.a,blend));
}""")
particles=shader("""
uniform mat4 VP;in vec3 v;in vec4 ink;out vec4 c;
void main(){gl_Position=VP*vec4(v,1);c=ink;}
""","""
in vec4 c;out vec4 col;
void main(){col=vec4(1.36*pow(c.rgb,vec3(1./2.2)),c.a);}
""")
mesh['lamp'].write(lamp.T.astype('f4').tobytes());mesh["shadowmap"].value=1
pv=ctx.buffer(reserve=100000)
ps=ctx.vertex_array(particles,[(pv,'3f 4f1','v','ink')])
def load(path):
    g,r,_=read_glb(path)
    raw=path.read_bytes()
    start=28+struct.unpack_from('<I',raw,12)[0]
    parts=[]
    for x in g['meshes'][0]['primitives']:
        a=x['attributes'];m=g['materials'][x['material']];b=m['pbrMetallicRoughness']
        rgba=tuple(b.get('baseColorFactor',[1]*4))
        if 'baseColorTexture' in b:
            src=g['textures'][b['baseColorTexture']['index']]['source']
            view=g['bufferViews'][g['images'][src]['bufferView']]
            p=start+view.get('byteOffset',0)
            im=Image.open(io.BytesIO(raw[p:p+view['byteLength']])).convert("RGBA")
        else:im=Image.new('RGBA',(2,2),'white')
        tex=ctx.texture(im.size,4,im.tobytes());tex.build_mipmaps()
        art=np.hstack([r(a[i]) for i in ['POSITION','NORMAL','TEXCOORD_0']]).astype('f4')
        vao=ctx.vertex_array(mesh,[(ctx.buffer(art.tobytes()),'3f 3f 2f','v','n','uv')],ctx.buffer(r(x['indices']).astype('u4').tobytes()))
        caster=ctx.vertex_array(shade,[(ctx.buffer(art[:,:3].tobytes()),'3f','v')],vao.index_buffer)
        parts.append((tex,vao,rgba,float(m.get('alphaMode')=='BLEND'),caster))
    return parts
objects=[load(root/(s+'.glb')) for s in ['body','lid']+['mini/'+str(i) for i in range(18)]+['tray']]
def mat(p):
    a=np.eye(4);a[:3,:3]=rot(p[3:7])*p[7:10];a[:3,3]=p[:3]
    return a.T.astype('f4').tobytes()
def smooth(t):
    x=np.clip(t,0,1)
    return x*x*(3-2*x)
def draw(t,poses,bufs,top=False):
    eye=np.array([0,1.6,0]) if not top else np.array([0,2.39,-.90])
    pitch=math.radians(-21+58*smooth((t-.19)/.44)-24*smooth((t-1.48)/1.38)) if not top else math.radians(75)
    if studio and not top:
        eye=np.array([0,1.66,.95])
        pitch=math.radians(24)
    cp,sp=math.cos(pitch),math.sin(pitch)
    V=np.eye(4);V[:3,:3]=[[1,0,0],[0,cp,-sp],[0,sp,cp]]
    V[:3,3]=-V[:3,:3]@eye
    k=1/math.tan(math.radians((22 if studio else 41) if not top else 31))
    vp=np.array([[k*H/W,0,0,0],[0,k,0,0],[0,0,-1.001,-.04002],[0,0,-1,0]])@V
    shadowpass.use();shadowpass.clear(depth=1)
    ctx.enable(gl.DEPTH_TEST)
    for parts,p in zip(objects,poses):
        if p[7]<=.002:continue
        shade['model'].write(mat(p))
        for tex,vao,tint,blend,caster in parts:
            if not blend:caster.render()
    depth.use(location=1)
    fbo.use();ctx.clear(.15,.18,.23,1,depth=1)
    ctx.disable(gl.DEPTH_TEST|gl.BLEND)
    bg['inverseVP'].write(np.linalg.inv(vp).T.astype('f4').tobytes())
    bg['eye'].value=mesh['eye'].value=tuple(eye)
    for i,s in enumerate(['basket','lid']):bg[s].value=tuple(poses[i,[0,1,2,7]])
    back.render(vertices=3)
    ctx.enable(gl.DEPTH_TEST|gl.BLEND)
    ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
    for prog in mesh,particles:prog['VP'].write(vp.T.astype('f4').tobytes())
    for parts,p in zip(objects,poses):
        if p[7]<=.002:continue
        mesh['model'].write(mat(p))
        for tex,vao,tint,blend,caster in parts:
            tex.use();mesh['tint'].value=tint;mesh['blend'].value=blend;vao.render()
    for i,buf in enumerate(bufs):
        if i:ctx.blend_func=gl.SRC_ALPHA,gl.ONE
        if len(buf):
            pv.write(buf.tobytes());ps.render(vertices=len(buf)//4)
    ctx.copy_framebuffer(target,fbo)
    return target.read(components=3)

if '--check' in sys.argv:
    print('Loaded', len(objects), 'objects')
    sys.exit(0)
movie=None
if len(sys.argv)>1 and not studio:
    movie=subprocess.Popen([sys.argv[1],'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','pipe:','-vf','vflip','-pix_fmt','yuv420p','-vcodec','libx264','-crf','16','-movflags','+faststart',str(out/('opening-slow.mp4' if slow else 'opening.mp4'))],stdin=subprocess.PIPE)
def still(name,img):
    Image.frombytes('RGB',(W,H),img).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(out/(name+'.jpg'),quality=96)
with (out/('slow.bin' if slow else 'poses.bin')).open('rb') as f:
    for j in range(414 if slow else 156):
        pose=np.fromfile(f,'>f4',210).reshape(21,10)
        bufs=[np.fromfile(f,'>u4',int(np.fromfile(f,'>i4',1)[0])).astype('u4') for _ in range(2)]
        sample=not slow and j in (12,16,18,21,29,32,36,41,46,53,65,78,91,103,121,132,147)
        if studio:
            if j in (36,41):
                still('studio%03d'%j,draw((j+1)/30,pose,bufs))
            continue
        if movie or sample:
            frame=draw((j+1)/(90 if slow else 30),pose,bufs)
            if movie:movie.stdin.write(frame)
            if sample:still('frame%03d'%j,frame)
            if j==41:still('overhead',draw(j/30,pose,bufs,True))
if movie and not slow:
    # Swipes are simulated on both rings, exactly as in the native test driver.
    racks=np.fromfile(out/'carousel.f32','<f4').reshape(-1,18,10)
    for j,row in enumerate(racks[2::3]):
        pose[2:20]=row
        movie.stdin.write(draw(5.2+j/30,pose,[]))
    for j in range(15):movie.stdin.write(draw(10+j/30,pose,[]))
if movie:
    movie.stdin.close()
    if movie.wait():raise RuntimeError('ffmpeg')
print('Replay OK',ctx.info['GL_RENDERER'])
