"""Standalone perspective replay of release GiftFlight / VolumeWorld data. Not a headset capture."""
from pathlib import Path
import sys, math, struct, io, subprocess
import numpy as np
from PIL import Image
sys.path[:0]=['output/FXVolume/deps','Tools/FXVolume']
from puff import *
import moderngl as gl
root=Path("app/src/main/assets/opening")
out=OUT
ctx=gl.create_standalone_context(require=430)
W,H=800,640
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
        buf=ctx.buffer(art.tobytes(),dynamic=True)
        vao=ctx.vertex_array(mesh,[(buf,'3f 3f 2f','v','n','uv')],ctx.buffer(r(x['indices']).astype('u4').tobytes()))
        parts.append((tex,vao,rgba,float(m.get('alphaMode')=='BLEND'),buf,art))
    return parts

objects=[load(APP/'body.glb'),load(ASSET/'lid.glb')]+[load(APP/f'mini/{i}.glb') for i in range(18)]+[load(APP/'tray.glb')]
bow=np.load(AL/'bow.npz')
modes=bow['keys'];bw=bow['weights']
def scene(t,d,mode=0):
    row=mix(d['frames'],t);ws=mix(d['weights'],t)
    row[:,3:7]/=np.linalg.norm(row[:,3:7],axis=1)[:,None]
    x,R,b,C=lid_pose(t)
    eye=np.array([0.,1.60,1.23]);at=np.array([0.,1.026,0]);f=1.96
    if mode==1:
        eye=np.array([.56,1.45,1.65]);at=np.array([.0,1.045,0]);f=2.67
    if mode==2:
        eye=np.array([.01,.57,1.56]);at=np.array([.0,.25,0]);f=2.45
    z=eye-at;z/=np.linalg.norm(z);right=np.cross([0.,1.,0.],z);right/=np.linalg.norm(right);y=np.cross(z,right)
    Vp=np.eye(4);Vp[:3,:3]=np.stack([right,y,z]);Vp[:3,3]=-Vp[:3,:3]@eye
    VP=np.array([[f*H/W,0,0,0],[0,f,0,0],[0,0,-1.001,-.04002],[0,0,-1,0]])@Vp
    mesh['VP'].write(VP.T.astype('f').tobytes());mesh['eye'].value=tuple(eye)
    fbo.use();ctx.clear(.08,.18,.23,1,depth=1)
    ctx.enable_only(gl.DEPTH_TEST|gl.BLEND)
    ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
    for i,parts in enumerate(objects):
        if mode==2 and i!=1:continue
        A=np.eye(4);offset=None
        if i==0:A[:3,:3]*=.75
        if i==20:A[1,3]=mix(d['trayY'],t)
        if i==1:
            A[:3,:3]=C.T@R*.75;A[:3,3]=(x-b)@C
            if mode==2:
                A[:3,:3]=np.eye(3)*.75;A[:3,3]=0
            offset=np.einsum("a,aij->ij",mix(bw,t),modes)
        if 2<=i<20:
            id=i-2;r=row[id]
            A[:3,:3]=rot(r[3:7])*r[7:];A[:3,3]=r[:3]
            offset=np.einsum("a,aij->ij",ws[id],M[id])
        mesh['model'].write(A.T.astype('f').tobytes())
        n=0
        for tex,vao,tint,blend,buf,art in parts:
            if offset is not None:
                v=art.copy();v[:,:3]+=offset[n:n+len(v)]
                buf.write(v.tobytes());n+=len(v)
            tex.use();mesh['tint'].value=tint;mesh['blend'].value=blend;vao.render()
    ctx.copy_framebuffer(target,fbo)
    return Image.frombytes('RGB',(W,H),target.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
if __name__=='__main__':
    from PIL import ImageDraw
    d=dict(np.load(AL/(sys.argv[1]+'.npz')))
    sheet=Image.new('RGB',(1500,1600))
    for j,t in enumerate([18,20,22,24,26,28,30,32,34,36,39,42]):
        im=scene(t,d).resize((500,400));ImageDraw.Draw(im).text((8,8),str(t))
        sheet.paste(im,((j%3)*500,(j//3)*400))
    sheet.save(AL/'poses.jpg',quality=92)
