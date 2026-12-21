"""Pulled Under Protest. Individually hinged, hammered-gold letters on an animated red cord."""
from throws import *
from photon import VERT
GD=OUT/'Gold'
GD.mkdir(exist_ok=True)
GV=VERT.replace('out vec3 world','out vec3 local; out vec3 world').replace('world=M*pos+center;', 'local=pos;world=M*pos+center;')
GF="""#version 430
in vec3 world,n,color,local;
in float metallic,emit;
uniform vec3 eye;
uniform float t;
out vec4 C;
float hash(vec2 p){
 vec3 v=fract(p.xyx*vec3(.11369,.13787,.1099));v+=dot(v,v.yzx+19.19);
 return fract((v.x+v.y)*v.z);
}
float noise(vec2 p){
 vec2 a=floor(p),z=fract(p); z=z*z*(3.-2.*z);
 return mix(mix(hash(a),hash(a+vec2(1,0)),z.x),mix(hash(a+vec2(0,1)),hash(a+1.),z.x),z.y);
}
float gauss(float x,float w){return exp(-x*x/(w*w));}
void main(){
 vec3 N=normalize(n);
 vec3 V=normalize(eye-world);
 if(dot(V,N)<0.)N=-N;
 vec2 p=local.xy;
 float grain=noise(p*1.67);
 float b=noise(p*.346)+.34*noise(p*1.22)+.069*noise(p*vec2(.74,4.81));
 vec2 dg=vec2(noise((p+vec2(.28,0.))*.346)-noise((p-vec2(.28,0.))*.346),
              noise((p+vec2(0.,.28))*.346)-noise((p-vec2(0.,.28))*.346));
 N=normalize(N+vec3(dg*.29+(grain-.5)*.023,0.));
 vec3 r=reflect(-V,N);
 // A cool fill, two warm softboxes and a moving strip reflected by the arris.
 float wave=.26*sin(t*2.58)+r.y+.47*r.x+.0031*p.y+.101*b;
 float v=.237+.28*smoothstep(-.45,.21,wave)+.39*gauss(wave+.226,.24)+.19*grain;
 v+=.38*gauss(wave-.45,.199)+.26*gauss(wave+.671,.28);
 float gleam=gauss(wave-.104,.064)+.73*gauss(wave+.666,.042)+.62*gauss(r.x+.69,.057);
 float strip=gauss(world.x*.96+world.y*.294-r.x*.18-(t-1.32)*1.103-emit,.047);
 strip+=.72*gauss(world.x*.96+world.y*.294-r.x*.18-(t-2.64)*.94-emit,.056);
 float q=.39+.61*metallic;
 vec3 gold=mix(vec3(.52,.202,.018),vec3(1.19,.76,.132),smoothstep(.23,1.03,v));
 gold*=.967+.11*b;
 gold+=vec3(.014,.038,.009);
 float horizon=sin(wave*8.+.009*p.y+.61*r.x);
 gold*=.789+.244*smoothstep(-.93,.37,horizon);
 gold+=pow(v,3.)*vec3(.069,.128,.094);
 gold+=vec3(1.,.816,.411)*(.47*gleam+.86*strip);
 gold+=vec3(.23,.27,.26)*gauss(wave-.115,.031);
 if(metallic<.25)gold=gold*.55+vec3(.23,.058,.003);
 if(metallic>.7&&metallic<.95)gold*=.51+.88*smoothstep(-.31,.56,N.y+.74*N.x)+.105*grain;
 float spec=pow(max(0.,dot(r,normalize(vec3(-.53,.662,.84)))),67.);
 C=vec4(gold*q*mix(vec3(1.),color,.001)+spec*vec3(.68,.548,.32),1.);
}
"""
class Forge:
    def __init__(self,c):
        self.c=c;self.pg=c.program(vertex_shader=GV,fragment_shader=GF)
        self.recording=False
    def set(self,eye,vp,t):
        matrix(self.pg['vp'],vp);self.pg['eye'].value=tuple(eye)
        self.pg['t'].value=float(t)

def bell_form():
    # A turned, open bronze bell, flared lip, and clapper.
    a=np.linspace(0,tau,21)
    profile=[(.1,0),(5,-1.6),(9,-4.5),(12,-10),(13,-17),(16,-20),(17,-22),(16,-23.7),(13.9,-23.3),(11,-17),(9,-10),(5,-6),(0,-6)]
    p=V([vector(np.sin(a)*r,y,np.cos(a)*r) for r,y in profile])
    tri=np.stack([p[:-1,:-1],p[1:,:-1],p[1:,1:],p[:-1,:-1],p[1:,1:],p[:-1,1:]],axis=2)
    return np.vstack([vtx(tri,'ffffff',.86,.01),object_at(icosphere(),[0,-23.1,0],4.07)])

def local_to_world(M,xyz):return V(xyz)@M[:3,:3].T+M[:3,3]

class Wordmark:
    def __init__(self,c,n):
        self.forge=Forge(c)
        self.c=c;self.id=n
        g=np.load(HERE/'input/glyphs'/f'{n:02}.npz')
        self.mesh=[Mesh(self.forge,g[f'g{j}']) for j in range(4)]
        self.bell=Mesh(self.forge,bell_form())
        boxes=V([g[f'box{j}'] for j in range(4)])
        self.pin=V([g[f'pin{j}'] for j in range(4)])
        self.center=np.array([(min(boxes[:,0])+max(boxes[:,2]))*.5,(min(boxes[:,1])+max(boxes[:,3]))*.5])
        self.pin-=self.center
        self.bounds=boxes;self.height=max(boxes[:,3])-min(boxes[:,1])
        rng=np.random.default_rng(978+n)
        self.flecks=rng.random((9,1192))
        self.gleam=[]
        for j in range(4):
            v=g[f'g{j}']
            corners=v[v[:,2]>4.85,:3]
            self.gleam.append(corners[rng.choice(len(corners),len(self.flecks[0])//4,replace=True)])
        self.cloud=Foundry(c,'')
    def swing(self,t,root,eye,vp,pose_only=False):
        if t<=0 or t>4.04:return
        if not pose_only:
            s=self.cloud
            self.forge.set(eye,vp,t)
            self.forge.recording=False
            s.begin(t,eye,vp,root[:3,3],.0)
        unit=np.linalg.norm(root[:3,0])
        pull=smooth(t,.032,1.197)
        retreat=smooth(t,3.409,4.02)
        span=.027+.973*pull
        amp=smooth(t,0,.18)*(1.-retreat)
        shake=sin(14.8*(t-1.164))*exp(-2.35*max(0,t-1.164))*smooth(t,.901,1.21)
        pins=[]
        local=[]
        rootx=-244+488*retreat**2
        for j in range(4):
            px,py=self.pin[j]
            k=j/3.
            delay=.116+.147*j
            u=t-delay
            fade=smooth(u,0,.263)*(1.-smooth(t,3.196+.096*j,3.573+.093*j))
            resistance=bell(t,1.469,.111) if j==3 else 0.
            toss=.55*bell(t,1.124+.082*j,.124)
            x=rootx+(px+244)*span*(1.-retreat)+(.035+k)*shake*5+resistance*11.
            y=(py+8.2)*(1.-.29*(1.-pull))+27.*sin(pi*pull+j*.53)*(1.-pull)+11.4*shake*(.33+.67*k)+1.9*sin(3.13*t+j*1.35)-resistance*16.+retreat*62.
            z=4.2*sin(2.38*t+1.36*j)+(1-pull)*23*j
            pin=V([x,y,z])
            pins.append(pin)
            spring=max(u-.25,0.)
            bounce=sin(12.71*spring)*exp(-2.81*spring)
            # Local zero is an actual vertex at the tip of a stroke. Translation
            # and rotation therefore leave the letter attached for its full swing.
            yaw=(1.-smooth(u,0,.666))*(-1.25+.27*j)+.27*bounce+.091*sin(2.52*t+1.33*j)
            swing=-.184*(1-pull)+.203*bounce-.078*shake-.146*resistance+.025*sin(3.4*t+j)+.11*sin(9.*t+.66*j)*exp(-1.79*max(0.,t-1.18))
            pitch=.19*bounce+.039*sin(3.21*t+.68*j)
            sc=max(.0001,fade*span*(1+.067*bounce))
            m=root@mat(x=pitch,y=yaw,z=swing,p=pin,scale=V([sc,sc*(1.-.33*toss),sc]))
            local.append(m)
            if not pose_only and fade>.009:self.mesh[j].one(m,power=float(root[0,3]+.294*root[1,3]))
        start=V([rootx,95.+18.*shake+retreat*51.,0.])
        end=V([rootx+488.*span*(1.-retreat),90.+29.*sin(4.1*t)*(1.-pull)+39.*shake+retreat*41.,4.])
        def tube(pts,r=1.72,ink='c2081c',e=.071,steps=6):
            s.tube(local_to_world(root,V(pts)),r*unit*amp,ink,e,.3,steps)
        ties=[pin+Y*(3.+max(0.,88.-pin[1])*.846*(1.-retreat)) for pin in pins]
        trail=[start,*ties,end]
        if pose_only:return local,pins,trail,pull,shake,amp
        for j,(a,b) in enumerate(zip(trail,trail[1:])):
            v=np.linspace(0.,1.,12)
            seg=a+col(v)*(b-a)
            seg[:,1]-=np.sin(pi*v)*(.074+.069*(1.-pull))*max(b[0]-a[0],0.)*(1.-.6*shake)
            seg[:,2]+=np.sin(pi*v)*3.26
            tube(seg,1.76)
            tube(seg+[0.,.715,1.46],.486,'ff3221',.097,4)
        # Little ties loop around the high stroke points.
        v=np.linspace(0,tau,14)
        for j,pin in enumerate(pins):
            tape=np.linspace(0.,1.,8)
            tube(pin+col(tape)*(ties[j]-pin)+col(np.sin(pi*tape))*(V([1,0,0])*1.8*sin(8.*t+1.6*j)),1.07,'c40912',.098,5)
            tube(ties[j]+vector(3.25*np.sin(v),2.81*np.cos(v),2.16*np.sin(v)),1.17,'e81218',.072,5)
            tube(pin+vector(2.33*np.sin(v),-5.4+6.73*np.cos(v),5.75*np.sin(v)),1.04,'a40213',.04,5)
            tube(pin+vector(4.11*np.sin(v),1.+3.7*np.cos(v),2.52*np.sin(v)),.932,'d90e15',.05,5)
        for sign,pin in [(-1,start),(1,end)]:
            tube(pin+vector(7.39*np.sin(v),6.33*np.cos(v)+4.,1.43*np.sin(v)),1.49)
            u=np.linspace(0,1,11)
            for j in range(2):
                tube(pin+vector(sign*(11.+j*11.)*u,-18*u-.14*j+4.1*np.sin(4*u+t*6),3.+j+5*u),1.26,'d3080b')
        pin=end if self.id in (3,4,7,10,12) else start
        tilt=-.16+.56*shake+.38*cos(7*t)*exp(-1.41*t)+.081*cos(4.7*t)
        bm=mat(z=tilt,p=pin,scale=max(.001,amp))
        if self.id in (1,3,6,7,9,12):
            u=np.linspace(0,tau,14)
            tube(local_to_world(bm,vector(3.24*np.sin(u),-6.6+6.41*np.cos(u),3.04*np.sin(u))),1.15,'ffba13',.27)
            self.bell.one(root@bm@mat(x=.166,p=(0,-11,0)),power=float(root[0,3]+.294*root[1,3]))
        else:
            hand=1 if self.id in (4,10) else -1
            bm=mat(z=hand*(.09+.58*tilt),p=pin,scale=max(.001,amp))
            v=np.linspace(0.,1.,10)
            for k in range(2):
                line=vector(hand*(29.-k*8.)*v,-(6.+k*22.)*v-3.4*v**2,3.3+v*2.)
                tube(local_to_world(bm,line),1.15,'4e811f',.22)
                for side in [-1.,1.]:
                    seeds=line[1:-1]
                    a=norm(np.diff(line,axis=0)[1:])
                    b=norm(np.cross(a,Z))
                    dirs=norm(a*.97+side*b*.69+Z*.225)
                    tips=seeds+dirs*6.
                    s.deploy('bead',local_to_world(root@bm,tips),unit*amp*1.22,[.246,.46,.039] if side>0 else [.117,.32,.061],.155,.46,dirs,6.29,.57)
            fruit=V([[0.,1.,6.],[hand*6.3,.1,9.],[hand*2.,-6.4,7.]])
            s.deploy('orb',local_to_world(root@bm,fruit),unit*amp*4.77,[.92,.007,.015],.178)
        # Gold filings are born on real bevel vertices, with independent ballistic flight.
        a,b,c,d,e,g,h,k,l=self.flecks
        idx=np.arange(len(a))//len(self.gleam[0])
        age=t-(.21+.131*idx)-1.78*a**2
        dt=np.maximum(0.,age)
        fac=wave(age,.0,.038,.184,.414+.825*b)
        p=np.vstack([local_to_world(m,v) for m,v in zip(local,self.gleam)])
        dirs=vector(2*c-1,2*e-.921,2*l-1)
        p+=unit*col(dt)*(dirs*col(46.+115*g)-Y*col(122.*dt))
        s.deploy('dust',p,unit*(.481+1.54*k**5)*fac,[1.,.53,.083],.62+2.56*np.sin(21*t+18*h)**6,t+7*c,dirs,1.58)
        ix=np.arange(0,len(a),28)
        s.deploy('glint',p[ix],unit*fac[ix]*(1.2+3.7*c[ix]),[1.,.62,.19],1.628,a[ix]+t*.6,None,1.42)
        for j,m in enumerate(local):
            for k0 in range(3):
                t0=.697+.217*j+k0*.803
                f=bell(t,t0,.059)
                if f<.022:continue
                p=local_to_world(m,self.gleam[j][k0*31:k0*31+1]+Z*4.)
                s.deploy('glint',p,unit*f*(15.2 if k0==0 else 10.8),[1.,.827,.47],3.73,.28*t,None,1.57)
        # A hot travelling knot and a comet tail. Spawn from the curve at birth.
        pulse=wave(t,.015,.185,1.16,1.56)
        if pulse>.001:
            birth=.021+1.183*b
            tick=t-birth
            path=np.clip((birth-.032)/1.165,0.,1.)
            path=path*path*(3.-2.*path)
            pos=vector(-244+488*(.027+.973*path),90.+29.*np.sin(4.1*birth)*(1.-path),np.full_like(a,4.))
            pos+=col(tick)*(vector(75.*(c-.5),172.*(e-.35)-330.*tick,98.*(a-.5)))
            p=local_to_world(root,pos)
            fade=wave(tick,0,.021,.081,.158+.234*g)
            s.deploy('dust',p,unit*(.52+1.42*h**5)*fade,[1.,.697,.185],2.05,dirs[:,0]+t,dirs,1.48)
            s.deploy('glint',local_to_world(root,end[None]+Z*9.),unit*pulse*(13.+3.*cos(20*t)),[1.,.87,.47],4.,.31*t,None,1.42)
        s.end()

class GoldScene(Stage):
    def assets(self,c,num):
        self.title=Wordmark(c,num)
    def draw(self,t,angle=None,view=None):
        yaw=angle if angle is not None else .135*sin(t*2.-.67)
        camera=V([sin(yaw)*1.62,.053*sin(t*2),cos(yaw)*1.62])
        eye,vp=look(camera,V([0.,.032,0.]),1.60)
        self.ms.use();self.ms.clear()
        self.c.enable_only(gl.DEPTH_TEST)
        self.title.swing(t,mat(scale=V([.00273,.00237,.00277])),eye,vp)
        return self.resolve(t,eye,vp,.968)

class GoldHat(Stage):
    def assets(self,c,num):
        super().assets(c,num)
        self.title=Wordmark(c,num)
        self.spell.words=lambda t:None
        self.top=float(self.hat.hat.pos[:,1].max())
        if num==3:
            from antlers import Aurora
            self.lamp=Aurora(c,self.hat)
    def draw(self,t,angle=None,view=None):
        import space
        space.VARIANT=self.num
        eye,vp=main_cam(t)
        go=wave(t,3.06,3.94,6.98,7.55)
        vp[1]-=.083*wave(t,6.05,6.85,7.07,7.52)*vp[3]
        vp[:2]*=1.-go*.079
        vp[1]-=.095*go*vp[3]
        h=self.hat
        h.draw(t,self.ms,eye,vp,hat_pose(t,h.s))
        self.c.enable_only(gl.DEPTH_TEST)
        self.spell.draw(t,eye,vp,h.H)
        if h.lights:
            p=points(h.H,V([j['xyz'] for j in h.lights]))
            colors0=V([j['color'] for j in h.lights])
            self.bulbs.draw(np.c_[p,np.tile((np.eye(3)*.0052).ravel(),(len(p),1)),colors0,1.6+1.31*np.sin(8*t+np.arange(len(p))*1.15)])
        self.afterglow(t,eye,vp)
        if 3.174<t<7.19:
            peak=max(np.max(part.data[:,:3]@h.H[1,:3]+h.H[1,3]) for part,sl in h.parts)
            scale=V([.00157,.001087,.00144])
            offset=.052+self.title.height*scale[1]*.5
            center=V([.5,peak+offset,-.024])
            self.title.swing(t-3.174,mat(y=.068*sin(2.3*t),p=center,scale=scale),eye,vp)
        return self.resolve(t,eye,vp,1.+.078*bell(t,1.4,.08)+.204*bell(t,2.874,.067))
    def afterglow(self,t,eye,vp):
        if self.num==3:self.lamp.draw(t,eye,vp,self.ms)
def test():
    for n in [1,2,3,8]:
        a=GoldScene(720,4,n)
        for i,t in enumerate([.47,1.22,2.18,2.56]):
            a.still(t).save(GD/f't{n}_{i}.jpg',quality=97)
        print(n,a.c.error,flush=True);a.c.release()
        b=GoldHat(540,4,n)
        b.still(5.39).save(GD/f'h{n}.jpg',quality=97)
        print(n,b.c.error,flush=True);b.c.release()
if __name__=='__main__':test()
