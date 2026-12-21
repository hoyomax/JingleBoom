"""Standalone perspective replay of release GiftFlight / VolumeWorld data. Not a headset capture."""
from pathlib import Path
import sys, math, struct, io, subprocess
import numpy as np
from PIL import Image
sys.path[:0]=['output/FXVolume/deps','Tools/FXVolume']
from pile import *
import moderngl as gl
root=Path("app/src/main/assets/opening")
out=OUT
ctx=gl.create_standalone_context(require=430)
W,H=880,640
fbo=ctx.simple_framebuffer((W,H),samples=4)
target=ctx.simple_framebuffer((W,H))
def shader(v,f):
    return ctx.program(vertex_shader='#version 330\n'+v,fragment_shader='#version 330\n'+f)
bg=shader("""
out vec2 st;
void main() {
    st=vec2(gl_VertexID==1?3:-1,gl_VertexID==2?3:-1);gl_Position=vec4(st,.99999,1);
}""","""
in vec2 st; uniform mat4 inverseVP; uniform vec3 eye; uniform vec4 basket,lid;out vec4 col;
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
       wood*=1.-shadow(basket,x,.83)-shadow(lid,x,.88);
       base=mix(wood,base,smoothstep(1.7,7.,t));
    }
    col=vec4(base*(1.-.145*dot(st,st)),1.);
}""")
back=ctx.vertex_array(bg,[])
mesh=shader("""
uniform mat4 VP;uniform mat4 model;in vec3 v,n;in vec2 uv;out vec2 st;out vec3 norm,world;
void main(){vec4 p=model*vec4(v,1);st=uv;world=p.xyz;norm=mat3(model)*n;gl_Position=VP*p;}
""","""
in vec2 st;in vec3 norm,world;
uniform sampler2D albedo; uniform vec4 tint; uniform vec3 eye;uniform float blend;
out vec4 col;
void main(){
   vec3 n=normalize(norm),v=normalize(eye-world),l=normalize(vec3(-.53,.80,.41));
   vec4 a=texture(albedo,st);
   vec3 rgb=pow(a.rgb,vec3(2.2))*tint.rgb;
   float f=max(0.,dot(n,l));
   float rim=pow(1.-abs(dot(n,v)),4.)*max(0.,dot(n,normalize(vec3(.65,.72,-.79))));
   vec3 light=vec3(.44,.48,.57)+.16*n.y+f*vec3(.93,.82,.73);
   vec3 c=rgb*light+vec3(1.,.83,.61)*.115*pow(max(0.,dot(n,normalize(v+l))),32.)+rim*vec3(.29,.25,.18);
   col=vec4(pow(c,vec3(1./2.2)),mix(1.,tint.a*a.a,blend));
}""")
particles=shader("""
uniform mat4 VP;in vec3 v;in vec4 ink;out vec4 c;
void main(){gl_Position=VP*vec4(v,1);c=ink;}
""","""
in vec4 c;out vec4 col;
void main(){col=vec4(1.36*pow(c.rgb,vec3(1./2.2)),c.a);}
""")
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
        parts.append((tex,vao,rgba,float(m.get('alphaMode')=='BLEND')))
    return parts
from small_tray import generate
objects=[load(root/(s+'.glb')) for s in ['body','lid']+['mini/'+str(i) for i in range(18)]]
import os
track=json.loads((APP/'pile.json').read_text())
tray=load(APP/'tray.glb')
def check(k,above=True,j=95):
    d=np.load(out/f'pile{k}.npz')
    rows=np.array(track['frames'][j])

    target.use()
    fbo.use()
    ctx.clear(.10,.16,.24,1,depth=1)
    ctx.enable_only(gl.DEPTH_TEST|gl.BLEND)
    ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
    eye=np.array([0,2.35,.95]) if above else np.array([0,1.60,1.23])
    at=np.array([0,1.026,0])
    z=eye-at;z/=np.linalg.norm(z);x=np.array([1,0,0]);y=np.cross(z,x)
    R=np.eye(4);R[:3,:3]=np.stack([x,y,z]);R[:3,3]=-R[:3,:3]@eye
    f=1.99
    VP=np.array([[f*H/W,0,0,0],[0,f,0,0],[0,0,-1.001,-.04002],[0,0,-1,0]])@R
    mesh['VP'].write(VP.T.astype('f').tobytes())
    mesh['eye'].value=tuple(eye)
    for i,parts in enumerate(objects+[tray]):
        A=np.eye(4)
        if i==1:
            b,l=np.array(src['body'][j]),np.array(src['lid'][j])
            u=np.clip((j-23)/19,0,1)
            t=j if j<23 else (23+10*u if j<42 else j-9)
            base=int(t)
            L=np.array(src['lid'])
            l=L[base]*(1-t+base)+L[base+1]*(t-base)
            l[3:]/=np.linalg.norm(l[3:])
            w=np.clip((j-23)/3,0,1)
            A[:3,:3]=rot(b[3:]).T@rot(l[3:])*.75
            A[:3,3]=rot(b[3:]).T@(.75*l[:3]+[0,.35*np.sin(u*np.pi)**2,0]-(.75+.25*w*w*(3-2*w))*b[:3])
        if i==0:A[:3,:3]*=.75
        if i==20:A[1,3]=track['trayY'][j]
        if 2<=i<20:
            p=rows[i-2];A[:3,:3]=rot(p[3:7])*p[7:10];A[:3,3]=p[:3]
        mesh['model'].write(A.T.astype('f').tobytes())
        for tex,vao,tint,blend in parts:
            tex.use();mesh['tint'].value=tint;mesh['blend'].value=blend;vao.render()
    ctx.copy_framebuffer(target,fbo)
    im=Image.frombytes('RGB',(W,H),target.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    return im

if __name__=='__main__':
    from PIL import ImageDraw, ImageFont
    ff=str(next((Path(os.environ['LOCALAPPDATA'])/'Programs/Flova/resources/bundled-tools/win32-x64/ffmpeg').glob('*/ffmpeg.exe')))
    dest=out/'press_heap.mp4'
    enc=subprocess.Popen([ff,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-s','1760x640','-pix_fmt','rgb24','-r','30','-i','pipe:0','-c:v','libx264','-preset','veryfast','-crf','16','-threads','5','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],stdin=subprocess.PIPE)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
    for j in range(96):
        frame=Image.new('RGB',(1760,640))
        for k in (0,1):frame.paste(check(1113,k,j),(k*880,0))
        d=ImageDraw.Draw(frame)
        d.text((22,18),'1.20 米礼篮   ·   篮身跟随视角',font=font,fill='#fff1d2')
        d.text((902,18),'俯视   ·   离线物理回放',font=font,fill='#fff1d2')
        d.line((880,0,880,640),fill='#162739',width=3)
        if j in [17,18,19,20,22,24,29,35,42,95]:frame.save(out/f'press_{j}.jpg',quality=95)
        enc.stdin.write(frame.tobytes())
    enc.stdin.close()
    assert enc.wait()==0
    subprocess.run([ff,'-loglevel','error','-xerror','-i',str(dest),'-f','null','-'],check=True)
