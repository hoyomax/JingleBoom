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
W,H=1920,1080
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
    vec3 base=mix(vec3(.025,.095,.15),vec3(.16,.37,.40),exp(-.82*dot(st,st)));
    if(t>0. && t<18.){
       float fade=exp(-max(0.,length(x)-1.7)*.60);
       vec3 floorTint=vec3(.12,.28,.31)+vec3(.14,.13,.09)*exp(-.22*dot(x,x));
       float spot=1.-shadow(basket,x,.8)-shadow(lid,x,.81);
       base=mix(base,floorTint*spot,fade);
    }
    col=vec4(base*(1.-.125*dot(st,st)),1.);
}""")
back=ctx.vertex_array(bg,[])
mesh=shader("""
uniform mat4 VP;uniform mat4 model;in vec3 v,n;in vec2 uv;out vec2 st;out vec3 norm,world;
void main(){vec4 p=model*vec4(v,1);st=uv;world=p.xyz;norm=mat3(model)*n;gl_Position=VP*p;}
""","""
in vec2 st;in vec3 norm,world;
uniform sampler2D albedo; uniform vec4 tint; uniform vec3 eye;uniform float blend;
uniform mat4 shadowView;
uniform sampler2DShadow depth;
out vec4 col;
float lit(vec3 n){
    vec3 a=(shadowView*vec4(world+n*.0017,1.)).xyz*.5+.5;
    float f=0.;
    for(int i=0;i<16;i++){
        float b=float(i)*2.4;
        vec2 d=sqrt(float(i))*.00053*vec2(sin(b),cos(b));
        f+=texture(depth,vec3(a.xy+d,a.z-.00038));
    }
    return f/16.;
}
void main(){
   vec3 n=normalize(norm),v=normalize(eye-world),l=normalize(vec3(-.53,.80,.41));
   vec4 a=texture(albedo,st);
   vec3 rgb=pow(a.rgb,vec3(2.2))*tint.rgb;
   float direct=lit(n);float f=max(0.,dot(n,l))*direct;
   float rim=pow(1.-abs(dot(n,v)),4.)*max(0.,dot(n,normalize(vec3(.65,.72,-.79))));
   vec3 light=vec3(.36,.39,.48)+.14*n.y+f*vec3(1.20,1.04,.81)+.20*direct;
   vec3 c=rgb*light+vec3(1.,.83,.61)*.097*direct*pow(max(0.,dot(n,normalize(v+l))),32.)+rim*vec3(.57,.47,.35);
   col=vec4(pow(c/(.96+.12*c),vec3(1./2.2)),mix(1.,tint.a*a.a,blend));
}""")
shade=shader("""
uniform mat4 M;
in vec3 v;
void main(){gl_Position=M*vec4(v,1.);}
""","""void main(){}""")
depth=ctx.depth_texture((2048,2048));depth.compare_func="<="
depth.repeat_x=False;depth.repeat_y=False
df=ctx.framebuffer(depth_attachment=depth)
mesh["depth"].value=1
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
        ix=ctx.buffer(r(x['indices']).astype('u4').tobytes())
        vao=ctx.vertex_array(mesh,[(buf,'3f 3f 2f','v','n','uv')],ix)
        sd=ctx.vertex_array(shade,[(buf,'3f 20x','v')],ix)
        keys=np.array([np.hstack([r(k['POSITION']),r(k['NORMAL'])]) for k in x.get('targets',[])],dtype='f4')
        parts.append((tex,vao,rgba,float(m.get('alphaMode')=='BLEND'),buf,art,sd,keys))
    return parts

