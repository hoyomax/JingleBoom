"""Deproject the two approved Midjourney light paintings into particle volumes.
At their hero instant they reassemble in registration. Individual grains
arrive along the stroke, tumble, scintillate, peel away and fall at different rates.
Coordinates throughout the particle pass use positive y down, height-normalized radii.
"""
from stage import *
from PIL import Image
SPLAT="""#version 430
in vec3 location,col;
in vec4 attr;
uniform float time,H,ice;
out vec3 energy;
void main(){
 float phase=attr.x, seed=attr.y, roll=attr.z, spark=attr.w;
 float age=time-(1.36+.825*phase);
 float dt=time-2.29;
 vec2 p=location.xy;
 float z=location.z;
 float depth=(1.+dt*z*.3);
 vec2 drift=vec2(sin(roll*36.+p.y*14.),cos(roll*53.+p.x*17.));
 float fly=clamp(-age+.15,0.,.19);
 float dis=max(0.,dt-.16+(.48-phase)*.17+seed*.09);
 float breakUp=dis*dis;
 float wind=(smoothstep(0.,.4,dis)+.12)*dt;
 p+=drift*(fly*fly*.38+breakUp*(.05+.34*spark))*vec2(.5625,1.);
 p.y+=breakUp*(.4*seed+.09)-.04*fly;
 p+=wind*vec2(.04,-.07)*z;
 p+=.004*vec2(sin(18.*p.y+dt*13.)*dt,sin(p.x*20.+dt*11.)*dt);
 p=(p-vec2(.42,.43))*depth+vec2(.42,.43);
 float lum=1.+spark*.52*sin(seed*400.+time*(8.+roll*28.));
 float fade=smoothstep(-.06,.09,age)*(1.-smoothstep(.08,.52+seed*.26,dis));
 float r=H*mix(.675,.96,ice)/816.;
 float size=max(2.15,r*2.28+spark*breakUp*H*.012);
 gl_Position=vec4(p*vec2(2.,-2.)+vec2(-1.,1.),0,1);
 gl_PointSize=size;
 energy=col*fade*lum*pow(r/size,2.)*(1.+.29*exp(-abs(age-.145)*15.));
}
"""
POINT="""#version 430
in vec3 energy;
out vec4 C;
void main(){vec2 p=gl_PointCoord-.5;vec2 w=1.+cos(p*6.283185);C=vec4(energy*w.x*w.y,0.);}
"""
BILL="""#version 430
in vec2 xy;
in vec3 col;
in vec4 shape;
in float icon;
out vec2 q;
out vec3 E;
flat out int kind;
void main(){
 q=vec2((gl_VertexID&1)*2-1,(gl_VertexID>>1)*2-1);
 float c=cos(shape.z),s=sin(shape.z);
 vec2 p=xy+(mat2(c,s,-s,c)*(q*shape.xy))*vec2(.5625,1.);
 gl_Position=vec4(p*vec2(2.,-2.)+vec2(-1.,1.),0,1);
 E=col*shape.w;kind=int(icon+.1);
}
"""
SPRITE="""#version 430
in vec2 q;
in vec3 E;
flat in int kind;
out vec4 C;
const float PI=3.14159265;
float line(vec2 p,vec2 a,vec2 b,float w){
 vec2 ab=b-a;vec2 d=p-a-ab*clamp(dot(p-a,ab)/dot(ab,ab),0.,1.);
 return 1.-smoothstep(w,w+.026,length(d));
}
void main(){
 float r=length(q), a=atan(q.y,q.x);
 vec2 p=abs(q);
 float f=0.;
 vec3 c=E;
 if(kind==0) f=exp(-dot(p,p)*4.8)*(1.-smoothstep(.75,1.,r));
 if(kind==1){
  float u=1.-max(p.x,p.y);
  f=1.4*pow(max(u,0.),1.5)*exp(-min(p.x,p.y)*34.)+1.78*exp(-r*12.)+.15*exp(-r*4.);
 }
 if(kind==2){
  float b=mod(a+PI/5.,PI*.4)-PI/5.;
  float h=cos(abs(b)-.995)*r;
  f=(1.-smoothstep(.514,.552,h))*(.74+.55*step(0.,b)+.36*sin(a*5.));
  f+=exp(-abs(h-.52)*60.)+.18*exp(-r*3.);
 }
 if(kind==3){
  float b=abs(mod(a+PI/6.,PI/3.)-PI/6.);
  vec2 t=r*vec2(cos(b),sin(b));
  f=max(line(t,vec2(0),vec2(.97,0),.022),max(line(t,vec2(.58,0),vec2(.77,.17),.033),line(t,vec2(.38,0),vec2(.50,.15),.028)));
  f+=line(t,vec2(.29,0),vec2(.23,.136),.02)+.44*exp(-r*3.)+.44*line(t,vec2(.87,0),vec2(.89,0),.038);
 }
 if(kind==4){
  f=(1.-smoothstep(.78,1.,p.x+p.y))*(.68+step(q.x,0.)*.62+.36*step(.0,q.y));
 }
 if(kind==5) f=(1.-smoothstep(.4,1.,r))*(.76+.24*exp(-r*3.));
 if(kind==6) f=pow(max(0.,1.-p.x),1.6)*exp(-p.y*p.y*4.);
 if(kind==7) f=exp(-abs(r-.83)*95.)+.19*exp(-abs(r-.84)*19.);
 if(kind==8){
  float b=mod(a+PI/6.,PI/3.)-PI/6.;
  vec2 t=r*vec2(cos(b),abs(sin(b)));
  float edge=abs(t.x-.43)*.17+t.y;
  f=(1.-smoothstep(.087,.098,edge))*(.61+.51*step(0.,b))+
   .98*exp(-abs(edge-.087)*260.)*step(t.x,.93)+line(t,vec2(.55,0),vec2(.84,.181),.017);
  f+=line(t,vec2(.33,0),vec2(.481,.155),.012)+.42*exp(-r*4.);
 }
 C=vec4(c*f,0);
}
"""
def deproject(s):
    img=Image.open(OUT/('V9/02D.png' if s else 'V9/01B.png')).convert('RGB')
    w,h=img.size
    a=np.asarray(img,dtype='f')/255
    y,x=np.mgrid[:h,:w].astype('f')
    x=(x+.5)/w;y=(y+.5)/h
    color=a.max(-1)
    # Separate radiance from the neutral navy backing, retain dark specular folds.
    mask=smooth(color,.147 if s else .18,.265 if s else .30)
    if s:
        alpha=smooth(color,.125,.255)*smooth(x,.16,.24)*smooth(x,.86,.79)
        # Angular arc length around the snow vortex. The lower tail begins at right.
        path=np.array([[.784,.89],[.56,.70],[.393,.60],[.3,.36],[.31,.218],[.426,.204],[.515,.263],[.59,.33]])
    else:
        alpha=np.maximum(mask,smooth(a[:,:,0]-a[:,:,2],.02,.16))*smooth(y,.91,.85)
        alpha*=smooth(x,0,.02)*smooth(x,1.,.982)
        path=np.array([[.02,.89],[.09,.707],[.26,.64],[.446,.65],[.62,.566],[.73,.483],[.832,.365],[.918,.173]])
    alpha*=smooth(y,.002,.09)*smooth(y,.999,.905)
    sel=alpha>.009
    x,y=x[sel],y[sel]
    n=len(x)
    c=a[sel]*alpha[sel,None]
    # Continuous nearest-stroke coordinate via smooth partition of unity.
    dist=(x[:,None]-path[:,0])**2*1.78**2+(y[:,None]-path[:,1])**2
    probs=np.exp(-18*(dist-dist.min(1,keepdims=True)))
    phase=probs@np.linspace(0,1,len(path))/probs.sum(1)
    if s:X,Y=.004+x*.965,.054+y*.965
    else:X,Y=.065+x*.675,.193+y*.675
    rng=np.random.default_rng(32111+s)
    seed,turn=rng.random((2,n))
    z=(.5-phase)*.31+.14*np.sin(13*phase)+.043*np.sin(x*44+y*29)+.13*(turn-.5)
    spark=smooth(color[sel],.43,.96)
    return np.c_[X,Y,z,c,phase,seed,turn,spark].astype('f')

class Magic:
    def __init__(self,c,s):
        self.c=c;self.s=s
        data=deproject(s)
        self.grains=len(data)
        self.p=c.program(vertex_shader=SPLAT,fragment_shader=POINT)
        self.cloud=c.vertex_array(self.p,[(c.buffer(data),'3f 3f 4f','location','col','attr')])
        self.b=c.program(vertex_shader=BILL,fragment_shader=SPRITE)
        self.buf=c.buffer(reserve=40*60000,dynamic=True)
        self.batch=c.vertex_array(self.b,[(self.buf,'2f 3f 4f 1f /i','xy','col','shape','icon')])
        self.rng=np.random.default_rng(447+s).random((16,50000)).astype('f')
        self.colors=V([[.35,.74,1],[.48,.5,1],[.9,.98,1],[.19,.86,1],[.74,.4,1]] if s else
                      [[1,.66,.16],[1,.38,.08],[1,.94,.64],[.12,.96,.52],[1,.05,.045]])
        self.col=self.colors[(self.rng[7]*5).astype(int)]
        self.warm=self.colors[0]
        self.pale=self.colors[2]
        print('projected particles',self.grains,flush=True)
    def add(self,x,y,r,c,power,kind=0,b=0,stretch=1):
        x,y,r,power,kind,b,stretch=np.broadcast_arrays(x,y,r,power,kind,b,stretch)
        n=x.size
        a=np.empty((n,10),'f')
        a[:,:2]=np.stack((x,y),-1).reshape(-1,2)
        a[:,2:5]=c
        a[:,5:]=np.stack((r*stretch,r,b,power,kind),-1).reshape(-1,5)
        self.draws.append(a[(a[:,8]>.001)&(a[:,6]>.00004)])
    def flare(self,x,y,r,f):
        self.add(x,y,r,self.warm,.42*f)
        self.add(x,y,r*.34,self.pale,.74*f,1,.22)
        self.add(x,y,r*.007,self.warm,.56*f,0,0,1.27/.007)
    def charge(self,t):
        s=self.s;x,y,z=tracks[s](t)
        j=smooth(t,.02,1.17)
        a=j*(1-smooth(t,1.43,1.7))
        if a>0:
            self.add(x,y,.63,self.warm,.147*a)
            q,w,e,h,g,k,b=self.rng[:7,:3800]
            angle=q*6.283+t*(1.17+2.76*j)+.5*np.sin(w*7+t*3)
            d=(.26+.29*(w**3))*(1-.16*j)+.04*np.cos(t*5+g)
            low=.16-.43*j
            yy=y+np.sin(angle)*.095+low+.051*(e-.5)+w*.31
            xx=x+np.cos(angle)*d*.5625
            self.add(xx,yy,.0006+.0033*k**5,self.col[:len(q)],a*(.2+h)*(.65+.35*np.sin(19*t+q*60)),np.where(k>.978,1,0),angle*.42)
            for i in range(3):
                u=np.linspace(0,1,430)
                an=t*(4.7+2.2*j)+i*2*pi/3-u*3.6
                d=(.31-.066*j+.035*np.sin(an*2+t))
                xx=x+d*np.cos(an)*.5625
                yy=y+.13-.12*j+.145*np.sin(an)+.117*u
                self.add(xx,yy,.003*(1-u*.8),self.colors[[0,3,2][i]],a*.52*(1-u),0,0,1.5)
                self.add(xx[0],yy[0],.032,self.pale,1.66*a,3 if s else 1,t*3)
            self.flare(x,y+.12,.57,bell(t,1.421,.071))
        if 1.36<t<2.15:
            v=(t-1.36)/.79
            x,y,_=tracks[s](1.4)
            self.add(x,y,.49*(1-(1-v)**4),self.warm,.44*bell(v,.19,.145),7,0,1.2)
    def wake(self,t):
        s=self.s
        if not 1.25<t<3.35:return
        q,w,e,h,g,k,b,l=self.rng[:8,:12400]
        born=1.345+q*1.11
        age=t-born
        fade=smooth(age,-.015,.1)*(1-smooth(age,.23,.45+.44*w))
        x,y,z=tracks[s](born).T
        rad=(.03+.115*k**3+.105*age)*np.sin(g*12+age*1.1)
        ang=b*6.283+t+age*2.
        x=x+rad*.5625*np.sin(ang)
        y=y+rad*np.cos(ang)+.18*age**2
        size=(.00091+.0023*h**4+.012*h**74)
        kind=np.where(h>.994,3 if s else 1,np.where(h>.958,4 if s else 1,0))
        self.add(x,y,size,self.col[:len(x)],.83*fade*(.48+.45*np.sin(19*t+q*123))*smooth(t,3.24,2.74),kind,ang)
        x,y,z=tracks[s](t)
        self.flare(x,y,.47,bell(t,1.85,.27)*.63)
        x,y=[(.683,.310),(.574,.377)][s]
        self.flare(x,y,.208,bell(t,2.331,.10)*.25)
        # Light strands stream from the last crystalline knot into the hat.
        f=smooth(t,2.045,2.265)*smooth(t,2.727,2.45)
        if f>0:
            u=np.linspace(0,1,480)
            tx,ty,_=tracks[s](t)
            for k in range(3):
                a=t*11+u*3.6+k*2.094
                amp=np.sin(pi*u)*.024
                X=x+u*(tx-x)+.5*amp*np.sin(a)
                Y=y+u*(ty-y)+amp*np.cos(a)
                self.add(X,Y,.003+amp*.1,self.colors[[0,3,2][k]],f*.066)
                self.add(X,Y,.001+amp*.02,self.colors[[0,3,2][k]],f*.18)
                self.add(X,Y,.011+amp*.55,self.colors[[0,3,2][k]],f*.008)
    def burst(self,t):
        dt=t-hit
        s=self.s
        if dt<-.118 or dt>2.5:return
        origin=project(camera(t)[1],V([.5,.057,0]))
        x,y=origin
        power=bell(dt,.062,.099)
        self.flare(x,y,1.24,power*1.91)
        if dt<=0:return
        a,b,c,d,e,g,h,k,u,w=self.rng[:10,:15980]
        tm=dt-.19*a**5
        v=np.maximum(0,tm)
        life=.47+1.44*k*k
        f=smooth(tm,-.001,.039)*(1-smooth(v/life,.17,1.))
        # Six frost branches or five sets of curved fireworks.
        N=6 if s else 5
        angle=2*pi*np.floor(b*N*2)/(N*2)+np.pi*.5+(c-.5)*(.083+1.28*d**2)
        phase=(1-np.exp(-4.6*v))
        angle+=.22*phase*(1 if s else -1)+v*(c-.5)*1.3
        d=(.19+.615*e**1.5)*phase
        X=x+.5625*d*np.cos(angle)
        Y=y+d*np.sin(angle)*.69+.40*v*v-.215*v
        sz=.001+g**4*.004+g**186*.023
        ico=np.where(g>.9982,3 if s else 2,np.where(g>.96,1,0))
        self.add(X,Y,sz,self.col[:len(a)],f*(.32+.57*u+.31*np.cos(v*16+w*51)),ico,angle+v*4)
        p=1-exp(-4.3*dt)
        opacity=smooth(dt,0,.07)*smooth(dt,.73,.15)
        self.add(x,y,.696*p,self.warm,opacity*.57,7,0,1.21)
        self.add(x,y,.435*p,self.warm,opacity*(.54 if s else .26),8 if s else 2,-pi*.5+.18*p)
        a,b,c,d=self.rng[:4,:76]
        ang=np.floor(a*N*2)/(N*2)*pi*2+(b-.5)*.31+pi*.5
        r=(.31+.53*c)*p
        self.add(x+r*np.cos(ang)*.5625,y+r*np.sin(ang),.0016+.0052*d,self.col[:len(b)],
            opacity*.71,0,ang+pi,(.052+.13*c)/(.0016+.0052*d))
        # Side fountains leave an open gap at face level.
        q,b,c,d=self.rng[:4,:2500]
        progress=dt-.53*q
        f=smooth(progress,0,.1)*smooth(progress,1.32,.49)
        width=.19+.36*d
        height=.32+.62*c
        self.add(x+np.sign(b-.5)*width*progress*.64,y+.68*progress**2-height*progress,
          .0016+.0045*b**5,self.col[:len(b)],f*.88,np.where(b>.92,1,0),dt+b)
    def draw(self,t,target):
        target.use();target.clear()
        self.c.enable_only(gl.BLEND|gl.PROGRAM_POINT_SIZE)
        self.c.blend_func=gl.ONE,gl.ONE
        if 1.27<=t<=3.32:
            self.p['time'].value=t;self.p['H'].value=target.height;self.p['ice'].value=float(self.s)
            self.cloud.render(gl.POINTS)
        self.draws=[]
        self.charge(t);self.wake(t);self.burst(t)
        self.flush()
    def flush(self):
        if self.draws:
            a=np.vstack(self.draws);self.buf.write(a)
            if len(a):self.batch.render(gl.TRIANGLE_STRIP,vertices=4,instances=len(a))
        self.c.disable(gl.BLEND)
