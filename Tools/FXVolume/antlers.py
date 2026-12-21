"""Skeletal lamp anchors, depth-tested radiance and a falloff study at the same camera."""
from volume import *
import json
DEER=OUT/'Deer'
DEER.mkdir(exist_ok=True)
VS="""#version 430
in vec3 anchor,tint;
in float level;
uniform mat4 vp;
uniform vec3 eye;
uniform float r;
out vec2 uv;
out vec3 light;
out float power;
void main(){
    vec2 q=vec2(gl_VertexID%2,gl_VertexID/2)*2.-1.;
    vec3 f=normalize(eye-anchor),u=normalize(cross(vec3(0.,1.,0.),f)),v=cross(f,u);
    vec3 p=anchor+1.16*r*f+6.72*r*(q.x*u+q.y*v);
    gl_Position=vp*vec4(p,1.);
    light=tint;
    power=level;
    uv=q;
}
"""
FS="""#version 430
in vec3 light;
in float power;
in vec2 uv;
uniform int solid;
out vec4 C;
float falloff(float d){
    return (.47*exp(-46.*d)+.35*exp(-10.*d)+.18*exp(-4.2*d))*(1.-smoothstep(.64,1.,d));
}
void main(){
    float d=dot(uv,uv);
    vec3 hot=vec3(1.,.92,.74);
    vec3 a=light*falloff(d)*.98+hot*falloff(11.*d)*.91;
    if(solid!=0) {
        float k=sqrt(d)*6.72;
        a=hot*.88*float(k<1.10)+light*(.33*float(k<2.48)+.105*float(k<5.24));
    }
    C=vec4(power*a,0.);
}
"""
def kernel():
    # Monochrome radial material. sRGB encoded with black edges for Unlit ADD.
    u=(np.arange(128)+.5)/64.-1.
    d=u[:,None]**2+u[None,:]**2
    q=np.clip((d-.64)/.36,0.,1.)
    a=(.47*np.exp(-46*d)+.35*np.exp(-10*d)+.18*np.exp(-4.2*d))*(1.-q*q*(3.-2.*q))
    img=np.where(a<=.0031308,12.92*a,1.055*a**(1./2.4)-.055)
    Image.fromarray(np.uint8(255*img+.5)).convert('RGB').save(DEER/'deer_bloom.png')
class Aurora:
    def __init__(self,c,h):
        self.c=c;self.h=h
        data=json.loads((HERE/'input/deer_lamps.json').read_text())
        self.base=V([x['xyz'] for x in data])
        self.tint=V([x['color'] for x in data])
        self.radius=data[0]['radius']
        self.ids=np.argmin(np.linalg.norm(self.base[:,None]-h.hat.pos,axis=2),axis=1)
        self.delta=self.base-h.hat.pos[self.ids]
        self.pg=c.program(vertex_shader=VS,fragment_shader=FS)
        self.vb=c.buffer(reserve=len(data)*28,dynamic=True)
        self.va=c.vertex_array(self.pg,[(self.vb,'3f 3f 1f /i','anchor','tint','level')])
    def draw(self,t,eye,vp,ms,solid=False):
        h=self.h;c=self.c
        pos=np.vstack([part.data[:,:3] for part,sl in h.parts])[self.ids]+self.delta
        p=points(h.H,pos)
        i=np.arange(len(p))
        u=.5+.5*np.cos(tau*(t/1.5-(i%7+1.54*(i>=7))/7.))
        powers=.045+.955*u**3
        self.vb.write(np.ascontiguousarray(np.c_[p,self.tint,powers],'f'))
        matrix(self.pg['vp'],vp)
        self.pg['solid'].value=int(solid)
        self.pg['r'].value=float(self.radius*np.linalg.norm(h.H[:3,0]))
        self.pg['eye'].value=tuple(eye)
        ms.depth_mask=False
        c.enable_only(gl.DEPTH_TEST|gl.BLEND)
        c.blend_func=gl.ONE,gl.ONE,gl.ZERO,gl.ONE
        self.va.render(mode=gl.TRIANGLE_STRIP,vertices=4,instances=len(p))
        ms.depth_mask=True
        c.enable_only(gl.DEPTH_TEST)
class Close(Stage):
    def assets(self,c,num):
        self.hat=objects.Scene(c,2)
        self.hat.bounce=rgb('f2b449')
        self.g=Aurora(c,self.hat)
    def draw(self,t,old=False):
        yaw=.147*sin(t*tau/3.-.8)
        eye,vp=look(V([.55*sin(yaw),.184,.55*cos(yaw)]),V([0,.184,.0]),1.86)
        self.hat.draw(4.1+t,self.ms,eye,vp,mat())
        self.g.draw(t,eye,vp,self.ms,old)
        return self.resolve(t,eye,vp,.974)
def render():
    from produce import writer
    kernel()
    sc=Close(1080,4,3)
    with writer(DEER/'preview.mp4',sc.size) as push:
        for i in range(180):
            data=sc.draw(i/60)
            push(data)
            if i==73:
                for k,raw in enumerate([sc.draw(i/60,True),data]):
                    im=Image.frombytes('RGB',sc.size,raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                    im.save(DEER/('hard.png' if k==0 else 'soft.png'))
            assert sc.c.error=='GL_NO_ERROR'
    sc.c.release()
    sc=Close(540,4,3)
    with writer(DEER/'comparison.mp4',(1920,540)) as push:
        for i in range(180):
            frame=np.hstack([np.frombuffer(sc.draw(i/60,old),np.uint8).reshape(540,960,3) for old in [True,False]])
            push(frame.tobytes())
            if i==73:Image.fromarray(frame[::-1]).save(DEER/'comparison.jpg',quality=96)
    sc.c.release()
if __name__=='__main__':render()
