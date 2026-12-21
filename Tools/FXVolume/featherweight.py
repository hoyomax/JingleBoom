"""Two lightweight material/geometry studies: tree trail + frozen clock detonation.
The alpha atlas is procedural, with no screenspace scene capture. All centers in world space."""
from throws import *
from solstice import sweep
from math import radians
LD=OUT/'Lite'
LD.mkdir(exist_ok=True)
ATLAS="""#version 430
in vec2 st;
uniform int tile;
out vec4 outC;
float line(vec2 p,vec2 v,vec2 w){vec2 l=w-v; return length(p-v-l*clamp(dot(p-v,l)/dot(l,l),0.,1.));}
vec2 spin(vec2 p,float a){return mat2(cos(a),sin(a),-sin(a),cos(a))*p;}
void main(){
 vec2 p=st*2.-1.; float r=length(p);float a=atan(p.y,p.x);float m=3.;vec3 c=vec3(1.);
 if(tile==0){
  m=r-.181;
  for(int j=0;j<12;j++){
   float b=float(j)*2.4;
   vec2 q=p-spin(vec2(.275+.056*float(j),0.),b);
   m=min(m,length(q)-.039-.052*pow(sin(b+1.),4.));
  }
 }else if(tile==1){
  vec2 z=abs(p);m=min(dot(z,vec2(1.,.132)),dot(z,vec2(.132,1.)))-.127;
  m=min(m,r-.246);
 }else if(tile==2){
  float ang=mod(a-.31416,1.25664)-.62832;
  m=r*(.67*cos(ang)+1.07*abs(sin(ang)))-.39;
  c=mix(vec3(.91,.51,.23),vec3(1.,.926,.66),smoothstep(-.3,.39,cos(ang*5.)));
 }else if(tile==3){
  vec2 u=vec2(abs(p.x),p.y); m=u.x*.92+abs(u.y)*.28-.266;
  c=mix(vec3(.107,.38,.94),vec3(.847,1.,1.),step(0.,p.x))*(.82+.18*sign(p.y+.12*p.x));
 }else if(tile==4){
  m=abs(r-.87)-.077;
  float u=mod(a+.261799,.523599)-.261799;
  vec2 q=r*vec2(cos(u),sin(u));
  m=min(m,max(abs(q.y)-.083,abs(q.x-.91)-.087));
  m=min(m,abs(r-.519)-.134);
  m=min(m,max(abs(q.y)-.039,abs(q.x-.69)-.15));
  c=vec3(1.,.69,.18)*(.94+.22*sin(a*8.));
 }else if(tile==5){
  float u=mod(a+.5235988,1.0471976)-.5235988;
  vec2 q=r*vec2(cos(u),abs(sin(u)));
  m=line(q,vec2(0),vec2(.988,0.))-.026;
  for(int j=0;j<3;j++){
   float h=.274+.218*float(j);
   m=min(m,line(q,vec2(h,0.),vec2(h+.133,.135))-.019);
  }
  c=vec3(.37,.77,1.)*(.8+.2*cos(a*6.));
 }else if(tile==6){
  m=r-.897;float d=sqrt(clamp(1.-r*r,0.,1.));
  c=vec3(.37+.62*d+1.14*pow(max(0.,dot(vec3(p,d),vec3(-.32,.47,.82))),29.));
 }else if(tile==7){
  m=abs(p.y)-.965;
  c=vec3(.85+.21*pow(abs(cos(3.49*p.y)),4.)+.09*sin(25.*p.x));
  if(abs(p.y)>.77)c=vec3(1.,.805,.325);
  if(abs(p.y)<.024)c=vec3(.71);
 }
 outC=vec4(c,1.-smoothstep(-.009,.009,m));
}
"""
def atlas(c):
    pg=c.program(vertex_shader=shaders.QUAD,fragment_shader=ATLAS)
    va=c.vertex_array(pg,[])
    fb=c.simple_framebuffer((256,256),components=4)
    fb.use()
    data=[]
    c.enable_only(0)
    for i in range(8):
        pg['tile'].value=i
        va.render(vertices=3)
        data.append(fb.read(components=4))
    tex=c.texture_array((256,256,8),4,b''.join(data))
    tex.build_mipmaps()
    tex.repeat_x=False;tex.repeat_y=False
    tex.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
    return tex

CARD="""#version 430
uniform mat4 vp;
uniform vec3 right,up;
uniform int opt;
uniform float t;
in vec4 seed,extra;
out vec3 uv;
out vec3 color;
const float TAU=6.2831853;
void main(){
 vec2 corner=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1))[gl_VertexID];
 int i=gl_InstanceID; float a=seed.x,b=seed.y,c=seed.z,d=seed.w;
 float j=extra.x,k=extra.y,l=extra.z,h=extra.w;
 float radius=0.,tile=0.,phi=a*TAU+t*(k-.5)*6.,stretch=1.;
 vec3 p=vec3(0.);color=vec3(1.);
 if(opt==0) {
    float birth=1.394+1.38*a;
    float age=max(0.,t-birth);
    // A sampled emitter table stores 257 positions & local frame vectors.
    vec3 ctr=texture(rail,vec2(a,.1666667)).xyz;
    vec3 v=texture(rail,vec2(a,.50)).xyz;
    vec3 w=texture(rail,vec2(a,.8333333)).xyz;
    float s=6.28*(1.52*birth-.36*t)+floor(b*4.)*1.5707963;
    float drift=1.-exp(-2.65*age);
    float rad=(.021+.089*smoothstep(1.4,1.82,birth))*(.37+.63*smoothstep(0.,.4,age));
    p=ctr+rad*(v*sin(s)+w*cos(s))+.075*drift*v*sin(birth*8.-t*3.);
    p+=vec3(c-.5,d-.5,k-.5)*(.021+.176*drift*l*l+.035*drift);
    p.y-=age*age*.091;
    float g=smoothstep(0.,.061,age)*(1.-smoothstep(.56,.93+.48*h,age))*(1.-smoothstep(2.61,3.043,t));
    radius=g*(.00456+.0059*pow(l,4.));
    color=mix(vec3(1.,.68,.243),vec3(1.,.92,.663),j)*(.84+1.14*pow(abs(sin(9.*t+32.*k)),6.));
    if(i%48==0){tile=2.;radius*=1.12;}
    else if(i%17==0){tile=1.;radius*=.82;}
    else if(i%31==0){tile=6.;radius*=.9;color=c>.5?vec3(.03,1.,.39):vec3(1.,.1,.07);}
 }else if(opt==1 || opt==2){
    bool ice=opt==2;
    float age=max(0.,t-(ice?.0:2.8)-.22*b*b*b);
    float m=ice?12.:16.;
    float angle=(floor(m*a)+(k-.5)*(.161+1.44*j*j))*TAU/m;
    float speed=.431+(ice?2.97:2.26)*pow(c,1.51);
    vec3 v=vec3(cos(angle)*1.14,sin(angle)*.86+(ice?.081:.31),(d-.5)*1.4+.18*sin(angle*3.));
    p=v*speed*((1.-exp(-2.85*age))/2.85)+.064*(vec3(h,k,j)-.5);
    p.y-=(ice?.359:.524)*age*age;
    float g=smoothstep(.0,.039,age)*(1.-smoothstep(.311,.57+1.22*l,age));
    radius=(.00434+.0076*pow(h,4.))*g;
    tile=i%6==0?1.:0.;
    color=mix(vec3(1.,.41,.07),vec3(1.,1.,.713),k)*(1.01+1.22*pow(abs(sin(t*14.+a*15.)),6.));
    if(ice){
       color=mix(vec3(.159,.495,.99),vec3(.879,.957,1.),k)*(1.15+1.2*pow(sin(t*14.+a*15.),5.));
       if(i%31==0){tile=3.;radius=(.011+.035*l)*g;phi=angle-1.571;stretch=1.5;}
       if(i%173==0){tile=4.;radius=(.01+.022*h)*g;color=vec3(1.24);}
       if(i%269==0){tile=5.;radius=(.011+.032*h)*g;color=vec3(1.35);}
       radius*=1.-.923*smoothstep(.065,.312,age)*(1.-smoothstep(.22,.402,length(p.xy)));
    }else{
       if(i%54==0){tile=2.;radius*=1.3;}
       if(i%108==0)color=vec3(.18,1.19,.62);
       if(i%201==0)color=vec3(1.36,.21,.072);
       radius*=1.-.973*smoothstep(.005,.111,p.z)*(1.-smoothstep(.096,.197,abs(p.x)));
       p+=vec3(.5,.073,0.);
    }
 }
 vec2 offset=mat2(cos(phi),sin(phi),-sin(phi),cos(phi))*vec2(corner.x,corner.y*stretch);
 uv=vec3(.5+.5*corner,tile);
 gl_Position=radius>.00015?vp*vec4(p+radius*(right*offset.x+up*offset.y),1.):vec4(2.,2.,2.,1.);
}
""".replace('uniform mat4 vp;', 'uniform mat4 vp; uniform sampler2D rail;').replace('pow(sin(t*14.+a*15.),5.)','pow(abs(sin(t*14.+a*15.)),6.)')
BAND="""#version 430
uniform mat4 vp;
in vec3 p,st,ink;
out vec3 uv,color;
void main(){gl_Position=vp*vec4(p,1.);uv=st;color=ink;}
"""
CUT="""#version 430
uniform sampler2DArray atlas;
in vec3 uv,color;
out vec4 outC;
void main(){
 vec4 tex=texture(atlas,uv,-.85);
 if(tex.a<.098)discard;
 vec3 base=tex.rgb*color; if(uv.z<.5)base*=1.21;
 if(uv.z>6.5 && abs(uv.y-.5)>.385)base=tex.rgb*1.35;
 outC=vec4(base*mix(.75,1.,tex.a),1.);
}
"""
def emit_table(c):
    u=np.linspace(1.394,2.774,257)
    p=track(u)
    T=norm(track(u+.001)-track(u-.001))
    v=norm(np.cross(T,Z));w=norm(np.cross(v,T))
    tex=c.texture((257,3),3,np.stack([p,v,w]).astype('f').tobytes(),dtype='f4')
    tex.repeat_x=False;tex.repeat_y=False
    return tex

def board(eye,target):
    forward=norm(eye-target);x=norm(np.cross(Y,forward))
    return x,norm(np.cross(forward,x))
class Lite:
    def __init__(self,c,ice):
        self.c=c; self.ice=ice
        self.tex=atlas(c);self.rail=emit_table(c)
        self.cards=c.program(vertex_shader=CARD,fragment_shader=CUT)
        self.bands=c.program(vertex_shader=BAND,fragment_shader=CUT)
        seed=np.random.default_rng(1905).random((8540,8),dtype='f')
        self.va=c.vertex_array(self.cards,[(c.buffer(seed),'4f 4f /i','seed','extra')])
        self.buf=c.buffer(reserve=1280000,dynamic=True)
        self.lines=c.vertex_array(self.bands,[(self.buf,'3f 3f 3f','p','st','ink')])
    def band(self,p,offset,ink,tile=7,phase=0):
        count=len(p)
        if count<2:return
        d=np.empty((count,2,9),'f')
        d[:,:,0:3]=np.stack([p-offset,p+offset],axis=1)
        d[:,:,3]=col(np.linspace(0,1,count))
        d[:,:,4]=[0.,1.]
        d[:,:,5]=tile
        d[:,:,6:9]=ink
        tris=np.stack([d[:-1,0],d[:-1,1],d[1:,0],d[1:,0],d[:-1,1],d[1:,1]],axis=1)
        self.batch.append(tris.reshape(-1,9))
    def strip(self,p,width,ink,twist=0.):
        T=norm(np.gradient(p,axis=0))
        a=norm(np.cross(T,self.front));b=norm(np.cross(a,T))
        offset=(a*col(np.cos(twist))+b*col(np.sin(twist)))*col(width)
        self.band(p,offset,ink)
    def plane(self,anchor,xx,yy,tile,tint):
        self.band(V([anchor-xx,anchor+xx]),yy,tint,tile)
    def tree(self,t):
        g=wave(t,1.338,1.576,2.667,3.078)
        lo=max(1.402,t-1.315); hi=min(t,2.758)
        if hi-lo>.009 and g>.004:
            u=np.linspace(lo,hi,25)
            age=t-u
            width=g*(.39+.61*np.maximum(0.,np.sin(pi*(u-lo)/(hi-lo)))**.54)*smooth(age,1.315,1.04)*smooth(u,1.402,1.491)
            for k in range(4):
                p=sweep(t,u,k*pi/2)
                twist=.706*np.sin(u*8-t*3.1+k*2.16)
                ink=V([[1.,.032,.092],[.018,.81,.36],[1.,.144,.047],[.119,.97,.314]])[k]
                self.strip(p,width*[.0201,.011,.013,.006][k],ink*1.12,twist)
                for j in [1,2]:
                    p=sweep(t,u,k*pi/2+.19+.373*j)
                    self.strip(p,width*(.00078+.00039*j),[1.637,1.142,.413],twist)
                if k%2==1:
                    for j in range(2,24,2):
                        b=width[j]*.00829
                        self.plane(p[j],self.R*b,self.U*b,6,V([[1.61,.14,.11],[.08,1.59,.74],[1.517,.898,.26]])[j%3])
            f=wave(t,1.723,2.163,2.467,2.804)
            if f>.01:
                u=np.linspace(0,1,25)
                T=norm(track(hi+.001)-track(hi-.001))
                for j in range(5):
                    angle=3.2*t+tau*j/5
                    side=norm(np.cross(T,[-.38*cos(angle),cos(angle),sin(angle)]))
                    up=norm(np.cross(side,T))
                    curl=smooth(u,.52,1)
                    p=track(t)+f*(-col(.161+.319*u-.131*curl)*T+col(.024+.15*u**1.5+.055*np.sin(tau*curl))*up+col(.035*np.cos(u*8))*side)
                    self.strip(p,.0117*f*np.sin(pi*u)**.52,[1.17,.02,.045] if j%2==0 else [.034,1.,.42],np.sin(u*6+j+t)*.74)
        dt=t-2.8
        if -.014<dt<.719:
            u=np.linspace(0,tau,49)
            for j,ax in enumerate([.0,.942,-.57]):
                f=wave(dt,-.014,.082,.15,.711)
                rad=.083+[.59,.442,.47][j]*(1-exp(-5.3*max(0.,dt)))
                p=points(mat(x=ax,y=dt*.79,z=j*1.5,p=(.5,.148,0)),vector(rad*np.sin(u),.023*np.cos(u*5+3*t),rad*np.cos(u)))
                self.strip(p,.00186*f,[1.96,1.59,.52])
    def dial(self,t):
        f=wave(t,.025,.236,.857,1.43)
        if f<.001:return
        R=.312*f*(1.+.19*bell(t,.252,.097))
        M=mat(x=.21*cos(4.1*t),y=.387*sin(4.7*t),z=.12*sin(t*2.45),p=[0,.043,-.03])
        x,y,z=M[:3,:3].T
        root=M[:3,3]
        u=np.linspace(0,tau,49)
        for j in range(3):
            vec=col(np.sin(u))*x+col(np.cos(u))*y
            p=root+(R+.014*j*f)*vec+.015*j*f*z
            self.band(p,vec*[.0092,.0027,.0031][j]*f,[[.075,.411,1.28],[.49,.938,1.5],[.77,1.59,1.88]][j])
        for j in range(60):
            a=tau*j/60.;v=sin(a)*x+cos(a)*y; side=cos(a)*x-sin(a)*y
            big=j%5==0; w=(.0089 if big else .0036)*f
            self.plane(root+(R-3.22*w)*v,v*2.11*w,side*w,6,[1.475,.89,.294] if big else [.17,.835,1.48])
        self.plane(root-.035*z,.257*f*x,.257*f*y,5,[.6,.85,1.32])
        for j in range(2):
            a=[1.57+.54*smooth(t,.12,.782),-.16+tau*smooth(t,.05,.68)-1.74*smooth(t,.74,1.35)][j]
            v=sin(a)*x+cos(a)*y; side=cos(a)*x-sin(a)*y
            w=(.014-.006*j)*f
            p=root+.041*z*(1+j)
            self.band(V([p-.04*v*f,p+(.167+.092*j)*v*f]),side*w,[1.283,.048,.069] if not j else [1.54,.782,.12])
        self.plane(root+.095*z,.028*f*x,.028*f*y,6,[1.39,.65,.077])
        f=wave(t,0.,.062,.183,.51)
        if f>.01:
            u=np.linspace(0,tau,49)
            for j in range(3):
                ang=u+t*1.6
                r=(.08+(.413+j*.071)*(1.-exp(-6*t)))*(1.+.15*np.sin(12*ang))
                p=points(mat(x=.23*j,y=.4*j-.35,z=.4*j),vector(r*np.cos(ang),r*np.sin(ang),.081*np.cos(ang*(2+j))))
                self.strip(p,.00267*f,[.38,1.13,1.78])
    def prepare(self,t,center_eye):
        self.batch=[];self.commands=[]
        self.t=t
        target=V([0,.05,0]) if self.ice else V([.24,.16,.28])
        self.R,self.U=board(center_eye,target)
        self.front=norm(np.cross(self.R,self.U))
        if self.ice:
            self.dial(t)
            if 0<t<1.92:self.commands.append((2,7850))
        else:
            self.tree(t)
            if t<2.793:self.commands.append((0,7690))
            elif t<3.047:
                self.commands.append((0,1850))
                self.commands.append((1,5900))
            elif t<4.64:self.commands.append((1,7600))
        self.vertex_count=0
        if self.batch:
            data=np.vstack(self.batch).astype('f')
            self.buf.write(data)
            self.vertex_count=len(data)
        self.prims=2*sum(n for _,n in self.commands)+self.vertex_count//3
        assert self.prims<=20000
    def execute(self,vp):
        self.tex.use(6)
        self.rail.use(7)
        for pg in [self.bands,self.cards]:
            matrix(pg['vp'],vp)
            pg['atlas'].value=6
        if self.vertex_count:self.lines.render(vertices=self.vertex_count)
        pg=self.cards
        pg['rail'].value=7;pg['right'].value=tuple(self.R);pg['up'].value=tuple(self.U);pg['t'].value=self.t
        for mode,n in self.commands:
            pg['opt'].value=mode
            self.va.render(vertices=6,instances=n)

def make_scene(ice,height=1080):
    s=Shot(height,4,2) if ice else Stage(height,4,1)
    s.lite=Lite(s.c,ice)
    return s
def action(scene,t,ice,ipd=0.):
    eye,vp=cine(t) if ice else main_cam(t)
    center_eye=eye.copy()
    if ipd:
        shift=norm(vp[0,:3])*ipd
        eye=eye+shift
        vp=vp@mat(p=-shift)
    if ice:scene.prop.draw_prop(t,scene.ms,eye,vp)
    else:scene.hat.draw(t,scene.ms,eye,vp,hat_pose(t,0))
    scene.c.enable_only(gl.DEPTH_TEST)
    scene.lite.prepare(t,center_eye)
    scene.lite.execute(vp)
    exp0=1.035+.314*bell(t,.046,.052)-.046*bell(t,.14,.092) if ice else 1.+.078*bell(t,1.4,.08)+.204*bell(t,2.874,.067)
    return scene.resolve(t+2 if ice else t,eye,vp,exp0)
def rgb_frame(s,data):
    return Image.frombytes('RGB',s.size,data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
def study():
    board=Image.new('RGB',(3*492,4*277))
    for i in [0,1]:
        s=make_scene(i,540)
        for j,t in enumerate(([2.015,2.302,3.122],[.14,.381,.61])[i]):
            x=j*492
            for k,im in enumerate([s.still(t),rgb_frame(s,action(s,t,i))]):
                board.paste(im.resize((492,277),Image.Resampling.LANCZOS),(x,(2*i+k)*277))
            print(i,t,s.c.error,s.lite.prims)
        s.c.release()
    board.save(LD/'test.jpg',quality=95)
if __name__=='__main__':study()

