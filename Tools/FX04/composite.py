"""Linear HDR accumulation, separable multiscale glare, baked event pass, scene composite."""
from stage import *
from art import plaque,village
from objects import Scene
from magic import Magic
from shaders import QUAD
from PIL import Image

BLUR="""#version 330
uniform sampler2D source;
uniform vec2 dir;
in vec2 st;out vec4 C;
void main(){
 vec3 a=texture(source,st).rgb*.22703;
 a+=(texture(source,st-dir*1.384615).rgb+texture(source,st+dir*1.384615).rgb)*.316216;
 a+=(texture(source,st-dir*3.230769).rgb+texture(source,st+dir*3.230769).rgb)*.07027;
 C=vec4(a,1.);
}
"""
BAKE="""#version 330
uniform sampler2D fx,small,mid,big;
in vec2 st;out vec4 C;
void main(){
 vec3 f=texture(fx,st).rgb;
 vec3 glow=.17*texture(small,st).rgb+.28*texture(mid,st).rgb+.23*texture(big,st).rgb;
 vec3 col=f*.92+glow*max(.18,1.-max(f.r,max(f.b,f.g)));
 C=vec4(clamp(col,0.,1.),1.);
}
"""
MAIN="""#version 330
uniform sampler2D scene,spark,front,title,forest;
uniform float t,ice,exposure;
uniform vec2 drift;
uniform vec4 poster;
in vec2 st;out vec4 C;
vec3 plus(vec3 a,vec3 b){return a+b-a*b;}
float pow2(float x){return x*x;}
void main(){
 vec2 uv=vec2(st.x,1.-st.y);
 vec2 u=uv+drift;
 float d=u.y-.22-.089*sin(6.*u.x+.37*t)-.16*cos(2.*u.x-.3*t);
 float shimmer=.76+.12*sin(107.*u.x+3.*sin(56.*u.x+t*.49))+.1*sin(u.x*42.+4.*cos(27.*u.x+.2*t));
 vec3 aurora=mix(vec3(.0,.165,.177),vec3(.223,.056,.195),smoothstep(-.1,.18,d));
 aurora*=exp(-abs(d)*(d<0.?5.:16.))*shimmer;
 vec3 sky=mix(vec3(.023,.035,.101),vec3(.067,.242,.35),smoothstep(.06,.89,u.y))+aurora*.61;
 sky+=vec3(.12,.06,.124)*exp(-pow2((u.y-.659)*8.));
 vec4 env=texture(forest,(uv-.5)*vec2(.754,.8)+vec2(.5,.48)+drift*1.47);
 sky=mix(sky,env.rgb*.9,env.a);
 float vign=1.-.86*dot(st-.5,st-.5);
 sky*=vign*exposure;
 vec3 f=texture(spark,st).rgb;
 vec4 subject=texture(scene,st);
 vec3 rgb=plus(sky,f)*(1.-subject.a)+subject.rgb;
 vec4 fg=texture(front,st);
 rgb=plus(rgb,fg.rgb);
 if(poster.w>0.){
  vec2 q=(uv-poster.xy)/(vec2(1.,.54717)*poster.z)+.5;
  vec3 light=mix(vec3(1.,.38,.065),vec3(.125,.46,1.),ice);
  float h=length((q-.5)*vec2(2.,1.15));
  rgb=plus(rgb,light*exp(-3.*h*h)*.25*poster.w);
  if(q.x>0.&&q.x<1.&&q.y>0.&&q.y<1.){
   vec4 label=texture(title,q);
   float streak=exp(-pow2((q.x+.13*q.y-((t-4.03)*1.28))*12.));
   rgb=mix(rgb,label.rgb+streak*.24,label.a*poster.w);
  }
 }
 vec3 mapped=1.02*rgb-.018;
 mapped=mix(vec3(dot(mapped,vec3(.2126,.7152,.0722))),mapped,1.097);
 C=vec4(clamp(mapped,0.,1.),1.);
}
"""
def board(t):
    entry=smooth(t,3.27,3.924)
    fade=smooth(t,3.29,3.54)*smooth(t,6.83,6.35)
    if fade<=0:return (.5,.15,.45,0.)
    delta=1-entry
    y=.148+.167*delta-.012*bell(t,3.79,.145)+.004*sin(4.5*t)-.13*smooth(t,6.34,6.97)
    z=.445*(.55+.45*entry+.13*bell(t,3.849,.112)-.043*bell(t,4.05,.127))
    return (.5+.029*delta,y,z,fade)

class Film:
    def __init__(self,s,h=1080,samples=4,ctx=None):
        self.c=c=ctx or gl.create_standalone_context(require=430)
        self.s=s
        print(c.info['GL_RENDERER'],flush=True)
        self.size=size=(h*16//9,h)
        self.scene=Scene(c,s)
        self.magic=Magic(c,s)
        self.o=c.simple_framebuffer(size,components=4,samples=samples)
        def frame(a,d='f2'):
            tx=c.texture(a,4,dtype=d);tx.repeat_x=tx.repeat_y=False
            return c.framebuffer([tx])
        self.hero=frame(size,'f1')
        self.back=frame(size)
        self.front=frame(size)
        self.bake=frame(size,'f1')
        self.final=frame(size,'f1')
        self.blur=[]
        for a in [3,9,26]:
            dim=tuple(v//a for v in size)
            self.blur.append((frame(dim),frame(dim)))
        self.p=[]
        for shader in [BLUR,BAKE,MAIN]:
            p=c.program(vertex_shader=QUAD,fragment_shader=shader)
            self.p.append((p,c.vertex_array(p,[])))
        def tex(im):
            m=c.texture(im.size,4,im.tobytes())
            m.repeat_x=m.repeat_y=False;m.build_mipmaps()
            return m
        self.town=tex(village())
        title=plaque(s)
        self.title=tex(title)
        title.save(OUT/f'title{s}.png')
        self.playback=c.texture(size,3)
        self.count=0
    def screen(self,i,dest,bindings,**kw):
        p,a=self.p[i];dest.use()
        for n,(k,tx) in enumerate(bindings.items()):
            p[k].value=n
            (tx.color_attachments[0] if hasattr(tx,'color_attachments') else tx).use(n)
        for k,v in kw.items():p[k].value=v
        a.render(vertices=3)
    def behind(self,t):
        self.magic.draw(t,self.back)
        prev=self.back
        for a,b in self.blur:
            self.screen(0,a,dict(source=prev),dir=(1/a.width,0))
            self.screen(0,b,dict(source=a),dir=(0,1/a.height))
            prev=b
        self.screen(1,self.bake,dict(fx=self.back,small=self.blur[0][1],mid=self.blur[1][1],big=self.blur[2][1]))
    def overlay(self,t,decor=False):
        m=self.magic
        self.front.use()
        if not decor:self.front.clear()
        self.c.enable_only(gl.BLEND)
        self.c.blend_func=gl.ONE,gl.ONE
        m.draws=[]
        # Foreground print of the depth-tested lamps, occluded on the far side.
        eye,vp=camera(t)
        H=self.scene.H
        viewer=(np.linalg.inv(H)@np.r_[eye,1])[:3]
        for j,lamp in enumerate(self.scene.lights if decor else []):
            p=V(lamp['xyz'])
            f=V([p[0],.014,p[2]])
            lit=smooth(np.dot(normalize(viewer-p),normalize(f)),.06,.55)
            x,y=project(vp,points(H,p))
            r=lamp['radius']*lens/(eye[2]-points(H,p)[2])
            power=lit*(.21+.79*(.5+.5*cos(8*t-1.14*j))**3)
            m.add(x,y,r*6.2,lamp['color'],power*.7)
            m.add(x,y,r*1.12,m.pale,power*1.55,5)
            m.add(x,y,r*5.,lamp['color'],power*.66,1,t*.7)
        # Sparse, slow snow. Larger flakes sit nearer the virtual camera.
        a,b,c,d,e,g,k=m.rng[:7,:540]
        x=(a+t*(.012+c*.008)+.011*np.sin(6*b+2*t)-eye[0]*.17*k)%1.15-.07
        y=(b+t*(.038+.088*c)+eye[1]*.36*k)%1.18-.09
        head=project(vp,points(body(t)[1],[0,-.074,.09]))
        allow=smooth(((x-head[0])**2*3+(y-head[1])**2),.012,.031)
        if decor:
            m.add(x,y,.0017+.0035*c+.019*d**22,[.69,.87,1.],(.11+.54*e)*allow*(.46+.54*g),np.where(d>.88,0,5),t*.36)
            m.flush()
            return
        if .18<t<1.56:
            # A front arc that crosses the cuff then disappears behind the brim.
            x,y,z=tracks[self.s](t)
            u=np.linspace(0,1,560);angle=t*6.1-u*3.4
            strength=smooth(t,.18,.9)*smooth(t,1.54,1.33)*np.maximum(0,np.sin(angle))*(1-u**3)
            X=x+.184*np.cos(angle)
            Y=y+.194+.063*np.sin(angle)-.097*u
            m.add(X,Y,.0038,m.warm,strength*.31)
            m.add(X,Y,.014,m.warm,strength*.031)
            m.add(X[0],Y[0],.038,m.pale,strength[0]*1.6,1,t)
        if 2.735<t<4.25:
            dt=t-hit
            x,y=project(vp,points(body(t)[1],[0,.012,.087]))
            p=bell(dt,.075,.081)
            m.flare(x,y,.369,p*.92)
            if dt>=0:
                a,b,c,d,g=m.rng[:5,800:1140]
                e=1-np.exp(-3.9*dt)
                X=x+np.sign(a-.5)*(.037+.427*e*(.31+.69*b))
                Y=y-.46*e*c+.33*dt**2
                r=.001+.008*d**3+.017*d**15
                m.add(X,Y,r,m.col[800:1140],smooth(dt,0,.091)*smooth(dt,.64+.81*g,.19),np.where(d>.924,3 if self.s else 2,1),g+dt*5.)
        X,Y,w,alpha=board(t)
        if alpha:
            f=m.rng[:5,1100:1480]
            a,b,c,d,g=f
            x=X+np.sign(a-.5)*w*(.32+.33*b)
            y=Y+w*(c-.5)*.61-.025*np.sin(t*3+g*10)
            m.add(x,y,.001+.014*d**12,m.col[1100:1480],alpha*(.31+.28*np.sin(t*7.+a*17.)),1,t*.5+c)
            for k in [-1,1]:m.flare(X+k*w*.417,Y-.006,.136,alpha*(.28+.16*sin(t*6+k)))
        m.flush()
    def draw(self,t,src=None):
        self.scene.draw(t,self.o)
        self.c.copy_framebuffer(self.hero,self.o)
        if src is None:
            self.behind(t)
            effect=self.bake
        else:
            self.playback.write(src)
            effect=self.playback
        self.overlay(t)
        self.overlay(t,True)
        eye=cam(t)
        self.screen(2,self.final,dict(scene=self.hero,spark=effect,front=self.front,title=self.title,forest=self.town),t=float(t),ice=float(self.s),poster=board(t),
                    drift=((eye[0]-.23)*.114,-eye[1]*.28),exposure=1.-.444*bell(t,2.1,.74)-.24*bell(t,1.4,.181))
        return self.final.read(components=3)
    def still(self,t):
        return Image.frombytes('RGB',self.size,self.draw(t)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)

if __name__=='__main__':
    for s in range(2):
        a=Film(s,720)
        sheet=Image.new('RGB',(1536,6*288))
        for i,t in enumerate([.04,.78,1.36,1.55,1.74,1.98,2.3,2.57,2.737,2.86,3.012,3.23,3.55,3.86,4.4,5.72,6.59,7.53]):
            pic=a.still(t)
            if i in [6,10,14]:pic.save(OUT/f'look{s}{i}.png')
            sheet.paste(pic.resize((512,288),Image.Resampling.LANCZOS),(i%3*512,i//3*288))
        sheet.save(OUT/f'proof{s}.jpg',quality=94)
