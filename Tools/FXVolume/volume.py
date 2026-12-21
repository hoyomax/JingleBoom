"""Main and orbit dailies from a single world. No reference image or particle texture input."""
from series import *
from PIL import Image,ImageDraw
import subprocess as sp,shutil,time
ff=shutil.which('ffmpeg') or str(next((Path(os.environ['LOCALAPPDATA'])/'Programs/Flova/resources/bundled-tools/win32-x64/ffmpeg').glob('*/ffmpeg.exe'), 'ffmpeg'))
# A sky at infinity. Ray directions come from the inverse view-projection matrix.
SKY="""#version 430
in vec2 st;out vec4 C;
uniform mat4 unproject;
uniform vec3 eye;
uniform float t;
void main(){
 vec4 p=unproject*vec4(st*2.-1.,1.,1.);
 vec3 v=normalize(p.xyz/p.w-eye);
 float y=v.y;
 float a=atan(v.x,-v.z);
 float d=y-.145-.09*sin(5.*a+.35*t)+.051*cos(4.*a+.25*t);
 float f=.8+.1*sin(95.*a+sin(33.*a)*4.+t)+.06*cos(a*247.+t);
 vec3 c=mix(vec3(.014,.019,.062),vec3(.045,.164,.268),exp(-pow((y+.07)*4.,2.)));
 c+=mix(vec3(.006,.127,.127),vec3(.125,.043,.129),.5+.5*cos(4.*a))*exp(-abs(d)*(d>0.?8.:24.))*f;
 c+=vec3(.089,.047,.071)*exp(-abs(y+.2+.029*sin(6.*a))*9.);
 C=vec4(c,1);
}
"""
BLUR="""#version 430
uniform sampler2D m;
uniform vec2 dir;
uniform int threshold;
in vec2 st;out vec4 C;
vec3 passAt(vec2 p){
 vec3 a=texture(m,p).rgb;
 if(threshold==0)return a;
 float top=max(a.r,max(a.g,a.b));
 return max(a-.18,vec3(0.))*smoothstep(.89,1.54,top);
}
void main(){
 vec3 c=passAt(st)*.227;
 c+=(passAt(st-dir*1.385)+passAt(st+dir*1.385))*.31622;
 c+=(passAt(st-dir*3.231)+passAt(st+dir*3.231))*.07027;
 C=vec4(c,1.);
}
"""
COMPOSE="""#version 430
uniform sampler2D mainImg,haze0,haze1,haze2,haze3,rays;
in vec2 st;out vec4 C;
uniform float e;
void main(){
 vec3 raw=texture(mainImg,st).rgb;
 vec3 halo=texture(haze0,st).rgb*.19+texture(haze1,st).rgb*.28+texture(haze2,st).rgb*.48+texture(haze3,st).rgb*.71;
 vec3 a=raw+halo*vec3(1.14,1.02,.94)+.259*texture(rays,st).rgb;
 a*=e*(1.027-.65*dot(st-.5,st-.5));
 a=mix(vec3(dot(a,vec3(.213,.715,.072))),a,1.115);
 vec3 k=max(a-.79,vec3(0.));
 a=min(a,vec3(.79))+.21*(1.-exp(-4.76*k));
 C=vec4(max(a-.01,vec3(0.)),1.);
}
"""
class Stage:
    def __init__(self,height=720,aa=4,num=1,ctx=None):
        import space
        self.num=num
        space.VARIANT=num
        self.c=c=ctx or gl.create_standalone_context(require=430)
        print(c.info['GL_RENDERER'],flush=True)
        self.assets(c,num)
        self.targets(c,height,aa)
    def assets(self,c,num):
        self.hat=objects.Scene(c,num-1)
        self.hat.bounce=rgb(palettes[num-1][0])
        self.shop=Foundry(c,wishes[num-1])
        self.bulbs=Mesh(self.shop,icosphere(),64)
        self.last_time=None
        self.spell=Festival(self.shop,num)
    def targets(self,c,height,aa):
        self.size=size=(height*16//9,height)
        self.ms=c.framebuffer([c.renderbuffer(size,components=4,samples=aa,dtype='f2')],c.depth_renderbuffer(size,samples=aa))
        def target(w,h,fmt='f2'):
            m=c.texture((w,h),4,dtype=fmt);m.repeat_x=m.repeat_y=False
            return c.framebuffer([m])
        self.full=target(*size);self.final=target(*size,'f1')
        self.blur=[[target(size[0]//d,height//d) for j in range(2)] for d in (2,5,13,37)]
        self.rays=target(size[0]//5,height//5)
        self.pg=[]
        for x in [SKY,BLUR,COMPOSE]:
            pg=c.program(vertex_shader=shaders.QUAD,fragment_shader=x)
            self.pg.append((pg,c.vertex_array(pg,[])))
    def blit(self,i,dst,images,**kw):
        pg,q=self.pg[i]
        dst.use()
        for k,(name,b) in enumerate(images.items()):
            b.color_attachments[0].use(k);pg[name].value=k
        for k,v in kw.items():pg[k].value=v
        q.render(vertices=3)
    def draw(self,t,angle=None,view=None):
        eye,vp=view or (main_cam(t) if angle is None else orbit_cam(t,angle))
        import space
        space.VARIANT=self.num
        h=self.hat
        h.draw(t,self.ms,eye,vp,hat_pose(t,h.s))
        self.c.enable_only(gl.DEPTH_TEST)
        if self.last_time==t:self.shop.replay(eye,vp)
        else:
            self.spell.draw(t,eye,vp,h.H)
            self.last_time=t
        # Real glass bulbs and emissive cores. The hidden hemisphere is depth tested.
        lamp=h.lights
        if lamp:p=points(h.H,V([i['xyz'] for i in lamp]))
        colors=V([i['color'] for i in lamp])
        if lamp:self.bulbs.draw(np.c_[p,np.tile((np.eye(3)*.0052).ravel(),(len(p),1)),colors,1.6+1.31*np.sin(8*t+np.arange(len(p))*1.15)])
        return self.resolve(t,eye,vp,1.+.078*bell(t,1.4,.08)+.204*bell(t,2.874,.067))
    def resolve(self,t,eye,vp,exposure):
        self.c.disable(gl.DEPTH_TEST)
        self.c.copy_framebuffer(self.full,self.ms)
        # Sky is drawn where the shared geometry color has zero alpha.
        self.c.enable(gl.BLEND);self.c.blend_func=gl.ONE_MINUS_DST_ALPHA,gl.ONE
        matrix(self.pg[0][0]['unproject'],np.linalg.inv(vp))
        self.blit(0,self.full,{},eye=tuple(eye),t=t)
        self.c.disable(gl.BLEND)
        m=self.full
        for i,(a,b) in enumerate(self.blur):
            self.blit(1,a,dict(m=m),dir=(1/a.width,0),threshold=int(i==0))
            self.blit(1,b,dict(m=a),dir=(0,1/b.height),threshold=0)
            m=b
        self.blit(1,self.rays,dict(m=self.blur[1][1]),dir=(.024,.00027),threshold=0)
        self.blit(2,self.final,dict(mainImg=self.full,**{f'haze{i}':p[1] for i,p in enumerate(self.blur)},rays=self.rays),
              e=float(exposure))
        return self.final.read(components=3)
    def still(self,*a):
        return Image.frombytes('RGB',self.size,self.draw(*a)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)

if __name__=='__main__':
    scene=Stage()
    for i,t in enumerate([.5,1.2,1.79,2.12,2.32,2.62,2.925,3.16,3.67,4.6,5.45,6.36,7.46]):
        im=scene.still(t)
        im.save(OUT/f'v{i}.jpg',quality=96,subsampling=0)
        print(i,scene.c.error,flush=True)
    for i,(t,a) in enumerate([(2.32,-.84),(2.32,1.),(2.32,2.3),(4.7,1.),(4.7,2.62)]):
        scene.still(t,a).save(OUT/f'angle{i}.jpg',quality=96,subsampling=0)
