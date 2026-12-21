"""Depth-limited volumetric embers and powdered sugar. Reconstructed view rays in scene units."""
from feast_geo import *
VOLUME="""#version 430
in vec2 st;
out vec4 C;
uniform sampler2D plate,depthtex;
uniform sampler3D field;
uniform mat4 unproject;
uniform vec3 eye;
uniform float t;
uniform bool hot;
vec3 xyz(float z){
 vec4 p=unproject*vec4(st*2.-1.,2.*z-1.,1.);
 return p.xyz/p.w;
}
float hash(vec2 uv){return fract(52.982*fract(dot(uv,vec2(.06711056,.00583715))));}
float n(vec3 v){return textureLod(field,v/96.,0.).x;}
mat3 rot1=mat3(.00,.80,.60,-.80,-.36,.48,.60,-.48,.64);
float cloud(vec3 q){
 float a=.52*n(q);
 q=rot1*q*2.13;
 a+=.26*n(q);
 q=rot1*q*2.03;
 a+=.13*n(q);
 q=rot1*q*2.1;
 a+=.064*n(q);
 a+=.031*n(rot1*q*2.1);
 return a-.50;
}
float sph(vec3 p,vec3 c,float r){return length(p-c)-r;}
float op(float a,float b,float k){
 float h=max(0.,k-abs(a-b));
 return min(a,b)-.25*h*h/k;
}
void main(){
 vec4 src=texture(plate,st);
 C=src;
 if(t<0.0||t>1.66)return;
 vec3 p=xyz(texture(depthtex,st).x);
 vec3 D=normalize(p-eye);
 float speed=hot?6.19:8.23;
 float radius=.087+(hot?.728:.572)*(1.-exp(-speed*t));
 float heat=exp(-max(0.,t-.071)*2.15);
 float finish=1.-smoothstep(hot?.516:.267,hot?1.53:1.16,t);
 vec3 o=hot?vec3(-.043,.076+.103*t+.18*t*t,-.111):vec3(.012,.05-.071*t,-.171);
 float b=dot(o-eye,D);
 float h=radius*radius*1.437-dot(eye-o,eye-o)+b*b;
 if(h<=0.||finish<.0002)return;
 float invR=1./radius;
 float a=max(.0,b-sqrt(h)),end=min(length(p-eye),b+sqrt(h));
 if(a>=end)return;
 float stepSize=radius*.0242;
 float walk=a+stepSize*hash(gl_FragCoord.xy);
 vec3 fire=vec3(0);
 float trans=1.;
 vec3 A=(eye-o)*invR;
 float age=t*2.4;
 float atten=(hot?.38:.32)*smoothstep(.5,1.62,t);
 for(int i=0;i<101;i++){
   if(walk>=end||trans<.013)break;
   vec3 q=A+D*(walk*invR);
   vec3 r=q;
   r.xy=mat2(.983,-.182,.182,.983)*r.xy;
   if(hot)r.y-=.108*t;
   vec3 f=r*3.66;
   f.y-=age;
   vec3 warp=vec3(n(f*.72+12.53),n(f.yzx*.851+4.36),n(f.zxy*.959+7.37))-.5;
   vec3 u=f+.92*warp;
   float turbulence=cloud(u);
   vec3 w=r+.173*warp;
   float den=length(w*vec3(.91,1.18,1.08))-.645;
   den=op(den,sph(w,vec3(-.424,.11,.124),.367),.18);
   den=op(den,sph(w,vec3(.42,.042,-.156),.336),.145);
   den=op(den,sph(w,vec3(.151,.404,-.02),.339),.21);
   den=op(den,sph(w,vec3(.226,-.29,.13),.249),.14);
   den=op(den,sph(w,vec3(-.165,.183,.413),.214),.16);
   float lobe=den+1.03*turbulence+atten;
   float optical=smoothstep(.119,-.138,lobe);
   vec3 light;
   if(hot){
      float core=clamp(.514+heat*.651-.306*t-lobe*1.38-.21*dot(r,r)+.057*w.y,0.,1.);
      float crackle=clamp(core-.269+1.147*abs(turbulence)+.68*cloud(6.85*u),0.,1.);
      float m=smoothstep(.112,.914,.34*core+.66*crackle-.33*cloud(f*2.));
      vec3 dark=mix(vec3(.032,.014,.046),vec3(.408,.052,.036),smoothstep(.061,.386,m));
      light=mix(dark,vec3(1.34,.174,.015),smoothstep(.29,.55,m));
      light=mix(light,vec3(1.66,.621,.042),smoothstep(.49,.79,m));
      light=mix(light,vec3(1.91,1.526,.653),smoothstep(.769,1.,m));
      light+=vec3(.169,.191,.338)*smoothstep(.16,.98,r.y-w.x*.8)*(1.-core)*(.29+optical);
      optical*=18.*finish;
   }else{
      float hue=.79*w.x-.46*w.y+.67*turbulence;
      light=mix(vec3(.048,.486,.612),vec3(.91,.095,.245),smoothstep(-.35,.42,hue));
      light+=vec3(.72,.694,.589)*(.6+1.64*turbulence+.3*w.y);
      light+=vec3(.52,.32,.084)*exp(-8.*dot(w,w));
      optical*=finish*3.96;
   }
   float mix0=1.-exp(-optical*stepSize*invR);
   fire+=trans*mix0*light;
   trans*=1.-mix0;
   walk+=stepSize;
 }
 C=vec4(fire+trans*src.rgb,1.-trans*(1.-src.a));
}
"""
VOLUME=VOLUME.replace('smoothstep(.119,-.138,lobe)','(1.-smoothstep(-.138,.119,lobe))')
class Smoke:
    def __init__(self,s):
        c=s.c
        self.s=s;self.c=c
        self.depth=c.depth_texture(s.size);self.depth.compare_func=''
        self.depth.filter=gl.NEAREST,gl.NEAREST
        self.color=c.texture(s.size,4,dtype='f2')
        self.res=c.framebuffer([self.color],self.depth)
        self.p=c.program(vertex_shader=shaders.QUAD,fragment_shader=VOLUME)
        self.va=c.vertex_array(self.p,[])
        a=np.random.default_rng(1219).integers(0,256,(96,96,96),dtype='u1')
        self.field=c.texture3d((96,96,96),1,a.tobytes())
        self.field.filter=gl.LINEAR,gl.LINEAR
    def finish(self,t,eye,vp):
        scene=self.s;c=self.c
        c.disable(gl.DEPTH_TEST);c.disable(gl.BLEND)
        c.copy_framebuffer(self.res,scene.ms)
        scene.full.use()
        self.color.use(0);self.depth.use(1);self.field.use(2)
        for k,x in [('t',float(t)),('eye',tuple(eye)),('plate',0),('depthtex',1),('field',2),('hot',int(scene.num==5))]:self.p[k].value=x
        matrix(self.p['unproject'],np.linalg.inv(vp))
        self.va.render(vertices=3)
        c.enable(gl.BLEND);c.blend_func=gl.ONE_MINUS_DST_ALPHA,gl.ONE
        matrix(scene.pg[0][0]['unproject'],np.linalg.inv(vp))
        scene.blit(0,scene.full,{},eye=tuple(eye),t=t+2.)
        c.disable(gl.BLEND)
        m=scene.full
        for i,(a,b) in enumerate(scene.blur):
            scene.blit(1,a,dict(m=m),dir=(1/a.width,0),threshold=int(i==0))
            scene.blit(1,b,dict(m=a),dir=(0,1/b.height),threshold=0)
            m=b
        scene.blit(1,scene.rays,dict(m=scene.blur[1][1]),dir=(.019,.00046),threshold=0)
        scene.blit(2,scene.final,dict(mainImg=scene.full,**{f'haze{i}':a[1] for i,a in enumerate(scene.blur)},rays=scene.rays),
            e=float(1.015+.171*bell(t,.044,.05)-.099*bell(t,.151,.124)))
        return scene.final.read(components=3)
