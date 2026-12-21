"""Two new explosions from the cookie and roast GLBs. The first three do not use this module."""
from feast_air import *
def timing(sec):
    q=sec-1.5
    return q if q<0. else q-.509*smooth(q,.128,1.35)
def jet(t,side):
    # The right one lags behind and skims the front of the lens.
    v=np.maximum(0,t-(.061 if side==1 else .013))
    k=1-np.exp(-4.09*v)
    return vector(side*(.558*k+.296*v)+.065*v,.13*k+(1.27 if side==1 else .738)*v-1.104*v*v,
        .4*k+.24*v+(.192 if side==1 else -.104)*k+.197*v*v)
class Gag:
    def __init__(self,s,n):
        self.s=s;self.n=n;self.c=s.c
        self.oven=Kitchen(s.c)
        rng=np.random.default_rng(1981+n)
        self.a=rng.random((14,52000))
        self.v=rng.normal(size=(52000,3))
        self.dir=norm(self.v)
        self.pal=V([rgb(c) for c in (['ff143b','fff4cf','00e5b7','ffae0f','ff7488','9cffff'] if n==4 else ['ff9a00','ffce45','ff3d06','ff7a19','ffdb93','ff3b06'])])
        if n==4:
            s.geo['mint']=Mesh(s,np.vstack([motif('mint'),object_at(motif('mint'),scale=[-1,1,-1])]),18)
            s.geo['crumb']=Mesh(s,special('crumb'),640)
            self.pool=Mesh(self.oven,160000,stream=True)
        else:
            needle=object_at(icosa(),scale=[.24,1.,.18])
            leaf=[object_at(needle,[j*(.126-.014*k),k*.246-.622,.0],scale=[.31,.43,.173],color='6aa624' if k%2 else '2c7a3a',rot=-j*.66) for j in [-1,1] for k in range(6)]
            s.geo['holly']=Mesh(s,np.vstack(leaf),48)
        self.bk=self.dir[-1800:]*col(2.63+6*self.a[1,-1800:])
    def trail(self,t):
        s=self.s;ginger=self.n==4
        if t>.22:return
        # Rolled glazing beads shed by the brick. Heat and embers escape from the roast.
        v=smooth(t,-.84,-.45)
        strength=wave(t,-1.53,-.67,-.04,.22)
        if strength<=.001:return
        u=np.linspace(0.,1.,99)
        for j in [-1,1]:
            d=t-u*.413
            theta=2*pi*d*1.87+.292*j
            side=vector(.08*np.cos(theta),.111*j+.036*np.sin(theta),-.142+.037*np.sin(theta))
            p=path(d)+side*col((1-u*.845)*v)
            p[:,1]-=.031*u*u
            p+=vector(.028*np.sin(14*u+j+6*t),.069*np.cos(9*u+j+7*t),.066*np.sin(8*u+j*1.64+6*t))*col(np.sin(pi*u))
            wide=.0144*(1-u**2)*strength*v*(1.+.256*np.sin(u*15.+t*22))
            s.tube(p,wide,'fff1de' if ginger else 'ff7511',.26 if ginger else 1.73,.22,9)
            a,b,c,e,g,h=self.a[:6,2202+j*2150:4302+j*2150]
            idx=(a*98).astype(int)
            vel=self.dir[:2100]
            pos=p[idx]+self.v[:2100]*col(.007+.049*b**2+.015*a)
            fac=strength*(1-a**2)*(.46+.54*v)
            s.deploy('dust',pos,fac*(.00098+.004*e**7),self.pal[(g*6).astype(int)],.57+2.25*h**5,b*4+7*t,vel,1.64)
        if ginger:
            ix=np.arange(0,len(a),58)
            s.deploy('bead',pos[ix],fac[ix]*.0076,self.pal[(g[ix]*6).astype(int)],.1,e[ix]*11,vel[ix],2.15)
    def fireworks(self,t):
        # Unequal lobes in a three-dimensional shell, followed by decelerating glitter.
        ginger=self.n==4;s=self.s
        a,b,c,d,e,f,g,h,k,l,m,z=self.a[:12,:27400]
        life=.485+1.189*c
        age=np.maximum(0,t-.217*b**3)
        index=np.floor(a*31)
        theta=tau*(index+.63*np.sin(2.32*index)+.9*(d-.5)*g)/31.
        az=1.21*np.cos(index*13.16)+.21*(h-.5)
        x=(1.185+.302*np.cos(1.49*index))*np.cos(theta)
        y=(.885+.189*np.sin(.87*index))*np.sin(theta)+.126
        vel=vector(x,y,az)*col((.64+2.88*e)*(.66+.51*np.sin(index)**4))
        drift=(1.-np.exp(-2.44*age))/2.44
        pos=vel*col(drift)+self.v[:len(a)]*col(.015+.044*d)
        pos[:,1]-=.636*age**2
        pos[:,2]-=.165
        v=vel-Y*col(1.272*age)
        gate=wave(age,.0,.056,.173*life,life)*smooth(np.linalg.norm(pos[:,:2],axis=1),.144,.416)
        flicker=np.sin(c*16+t*18)**8
        ink=self.pal[(k*6).astype(int)]
        size=(.00049+.0017*m**5)*gate
        s.deploy('dust',pos,size,ink,.77+2.31*flicker,theta,v,1.6+4.58*l**4)
        ix=np.arange(0,len(a),170)
        s.deploy('glint',pos[ix],size[ix]*(5.1+9.4*flicker[ix]),[1.,.762,.4],1.79,b[ix]+t*2,None,1.53)
        # Twenty-six strong streaks give the shock front a direction without enclosing the silhouette.
        for j in range(26):
            age=t-.128*(j%4)/4.
            gain=wave(age,.0,.074,.158,.489+.03*(j%6))
            if gain<.01:continue
            d=V([cos(j*2.39)*1.32,sin(j*2.39)*.826+.118,.74*cos(j*3.72)])
            u=np.linspace(0.,1.,16)
            len1=(.66+.32*cos(j*2.62))*(1.-exp(-7.8*age))
            p=col(len1*(1-(.39+.19*sin(j))*(1-u)))*d
            p[:,1]-=.479*age**2*u*u
            p[:,2]-=.201
            r=.0034*gain*u**1.21
            col0=['ffffcb','68ffde','ffcd4b','ff2e49'][j%4] if ginger else ['ff470b','ffcc37','ff9416'][j%3]
            s.tube(p,r,col0,1.74,.55,5)
            s.deploy('glint',p[-1:],.017*gain,rgb(col0),2.33,t*3)
    def ginger(self,t):
        # A cookie actor breaks through the splash. Four independent hinges and two rolling irises.
        f=wave(t,.044,.301,.965,1.496)
        if f<.0001:return
        scale=.327*f*(1+.158*bell(t,.339,.124))
        fly=smooth(t,.94,1.62)
        jolt=bell(t,.657,.071)
        g=V([-.028+.128*sin(5.7*t)+.33*fly,-.083+.194*sin(3.43*t)-.54*fly,.156+.2*f+.22*fly])
        root=mat(x=-.073+.27*cos(t*6.81)+.18*jolt,y=-1.34*(1.-smooth(t,.04,.31))+.33*sin(7.37*t)+.274*t,
            z=.267*sin(7.8*t)-.075+.168*jolt+5.14*fly,p=g,scale=scale*V([1.-.057*jolt,1.+.114*jolt,1.]))
        item=self.oven.item
        for side in [-1.,1.]:
            a=t*18.71+.88*side
            item('leg',root@mat(x=-.19+.35*cos(11*t+side),z=side*(2.417+.29*cos(a)),p=[.119*side,-.29,-.01]))
            item('arm',root@mat(x=.23+.437*sin(7*t+side),z=-side*(1.137+.549*sin(a)),p=[.167*side,.061,0]))
        item('chest',root)
        head=root@mat(x=.059*cos(t*18),z=-.191*sin(12.72*t)-.091,p=[-.012,.532,.084])
        item('head',head)
        for side in [-1.,1.]:
            v=t*12.91+side
            amp=1.08 if side>0 else .91
            scl=amp*(1.+.19*bell(t,.417,.048)+.089*bell(t,.72,.092))
            eye=head@mat(p=[.176*side,.041+.032*side,.169+.075*jolt],scale=scl)
            item('eye',eye)
            item('iris',eye@mat(p=[.039*sin(v)-.026*side,.038*cos(v),.084]))
            item('brow',head@mat(z=.51*side+.18*sin(v),p=[.188*side,.257+.043*cos(17*t)+.067*jolt,.186]))
    def splash(self,t):
        s=self.s
        f=wave(t,0,.136,.474,1.135)
        if f<.001:return
        surface=[]
        # Individual jets of icing. Tapered shafts accelerate into drops, then break and fall.
        R=1.-exp(-7.26*t)
        u=np.linspace(0.,1.,51)
        for j in range(19):
            ang=j*tau/19+.159*sin(j*1.347)
            end=.434+.289*(.5+.5*sin(17.51*j+.93))
            reach=R*end
            tilt=.5*cos(2.39*j)+.35
            v=ang+.112*t+tilt*u*(1.1-u*.36)
            start=smooth(t,.293+.092*cos(j),.911)
            w=start+(1-start)*u
            rad=reach*(.159+.841*w)
            fat=.554+.486*(.5+.5*cos(2.241*j))
            turn=.143*cos(j*2.26)
            p=vector(1.34*rad*np.cos(v),.878*rad*np.sin(v)+.073-.53*t*t+.071*w*w,.0)
            p[:,2]=-.204+turn+.512*cos(3.823*j)*w**2+.041*np.sin(5*w+j)
            # Thick round base and neck, with a detached globule at the leading edge.
            width=f*fat*(.111*(1.-u)**1.99+.021+.029*np.exp(-((u-.955)/.076)**2))
            width*=.85+.11*np.cos(11*u+j)
            width*=smooth(u,.0,.16)*smooth(u,1.,.948)
            width*=1-smooth(t,.36+.159*sin(j),.939)
            if width.max()>.00015:
                surface.append(piping(p,np.maximum(width,.00015),'fff8eb',.32))
                if j%4==1:
                    stripe=p+col(width*.841)*Z
                    surface.append(piping(stripe,np.maximum(.00012,width*.245),'ec0e32',.429))
            k0=p[-2]+V([.044*np.cos(v[-1]),.056*np.sin(v[-1]),.021])
            s.deploy('orb',k0[None],.034*f*fat,[1.,.93,.832],.071,t,norm((p[-1]-p[-3])[None]),1.272)
        if surface:self.pool.dynamic(np.vstack(surface))
        # Spherical pearls and glossy sprinkles fly much farther than the underlying sheet.
        n=1380;a,b,c,d,e,g,h,k=self.a[:8,830:830+n]
        u=.6+t*3.97
        angle=tau*a+.361*t
        radius=(.44+.62*b)*R
        vel=vector(np.cos(angle)*1.15,np.sin(angle)*.819,.79*(c-.5))
        pos=vel*col(radius)+self.v[830:830+n]*col(.056*g)
        pos[:,1]+=.08-.486*t*t;pos[:,2]-=.117
        size=(.0019+.019*d**6)*wave(t,0,.162,.353,.56+e*.876)
        s.deploy('orb',pos[:492],size[:492],rgb('fff8e9'),.125,u,vel[:492],1.28+.91*k[:492])
        s.deploy('bead',pos[492:],size[492:]*.66,self.pal[(6*k[492:]).astype(int)],.16,d[492:]*7+t*9,self.dir[492:n],2.81)
    def candy(self,t):
        s=self.s
        n=388
        a,b,c,d,e,g,h,k=self.a[:8,421:421+n]
        dt=np.maximum(0.,t-.18*g)
        f=wave(dt,0,.121,.36,.81+.584*c)
        w=tau*a+.224
        r=(.27+.87*b)*(1.-np.exp(-3.9*dt))
        p=vector(np.cos(w)*r*1.18,.02+np.sin(w)*r*.77-.74*dt*dt,(e-.44)*1.4*r)
        s.deploy('crumb',p,f*(.006+.028*d**5),1.,.01,w+dt*13,self.dir[:n],1.37,.72)
        ix=np.arange(3,97,8)
        s.deploy('mint',p[ix],f[ix]*(.029+.036*g[ix]),1.,.001,t*4+2*b[ix],vector(np.sin(a[ix]*7+5*t),1.,.3*np.cos(b[ix]*6+t)))
        ix=np.arange(0,n,18)
        s.deploy('star',p[ix]+.1*Z,f[ix]*.025,rgb('ffcd33'),.288,w[ix]+4*t)
    def roast(self,t):
        s=self.s
        for side in [-1,1]:
            dt=t-(.061 if side==1 else .013)
            f=wave(dt,0,.174,.829,1.313)
            if f<.001:continue
            p=jet(t,side)
            scale=.197*f*(1.+.246*bell(t,.337,.146)+.34*smooth(t,.54,.94))
            theta=-side*(.973+.33*sin(6*t)+.21*side+6.81*smooth(t,.556,1.306))
            m=mat(x=-.31+.387*cos(7*t+side),y=3.51*t+side*1.24,z=theta,p=p,scale=scale)
            self.oven.item('roast',m)
            # Sparking wake on the flight arc behind each tumbling drumstick.
            u=np.linspace(0,1,53)
            w=jet(t-u*.47,side)
            w[:,1]-=.079*u*u
            w[:,2]-=.128
            w+=col(.021*np.sin(u*7+t*12))*Y
            w+=col(1.-smooth(u,.0,.29))*(m[:3,3]-m[:3,1]*.574-w[0])
            taper=np.sin(pi*u)**.83*f
            for j in range(3):
                phi=j*tau/3+u*5.+t*7.
                line=w+col(smooth(u,.0,.16))*vector(.035*np.cos(phi),.055*np.sin(phi),.055*np.cos(phi))
                s.tube(line,taper*(.0049+.003*j),['ffe692','ff9208','ff4011'][j],1.24-.38*j,.31,7,width=taper*(.025+.0016*j),twist=phi)
            a,b,c,d,e=self.a[:5,4802+side*4100:8902+side*4100]
            ix=(a*52).astype(int)
            q=w[ix]+self.v[:len(a)]*col(.072*b**2+.007)
            s.deploy('dust',q,taper[ix]*(.001+.0035*b**4),self.pal[(c*6).astype(int)],.39+1.95*d**4,a+5*t,self.dir[:len(a)],1.37)
        n=240
        a,b,c,d,e,g,h,k=self.a[:8,579:579+n]
        dt=np.maximum(0,t-.158*e)
        f=wave(dt,.0,.114,.374,.901+.618*d)
        ang=tau*a+.096
        r=(.344+.85*b)*(1.-np.exp(-3.81*dt))
        p=vector(1.2*r*np.cos(ang),.124+r*np.sin(ang)*.74-.647*dt**2,(g-.421)*1.57*r)
        s.deploy('orb',p[:61],f[:61]*(.009+.025*c[:61]**3),rgb('d70616'),.078,k[:61])
        ix=np.arange(65,201,6)
        s.deploy('holly',p[ix],f[ix]*(.026+.063*h[ix]),1.,.032,ang[ix]+5*t,self.dir[ix])
        s.deploy('star',p[202:],f[202:]*(.01+.027*k[202:]),rgb('ffca62'),.81,ang[202:]+3*t)
    def finishers(self,t):
        s=self.s
        fruity=self.n==4
        for j in [-1,1]:
            birth=(.716+.157*j) if fruity else (.641+.068*j)
            age=t-birth
            if age<0. or age>1.14:continue
            origin=V([j*.52,.213-.14*j,-.04]) if fruity else jet(birth,j)+V([-.08*j,.02,-.065])
            count=3216
            ix=slice(7311+j*count,7311+(j+1)*count)
            a,b,c,d,e,g,h,k=self.a[:8,ix]
            f=wave(age,0,.057,.213,.42+.684*g)
            # Small off-beat bursts blossom at different depths.
            u=(1.-np.exp(-age*2.61))/2.61
            w=tau*np.floor(a*17)/17.
            vel=norm(vector(np.sin(w)+.087*c,np.cos(w)+.087*b,.94*np.sin(3*w)+.134*h))
            vel*=col(.483+1.016*b+.17*np.sin(w*7.))
            p=origin+vel*u+self.v[ix]*col(.004+.021*e)-Y*.442*age**2
            sparkle=np.sin(16*t+23*d)**10
            hue=self.pal[(k*6).astype(int)]
            if not fruity:hue=np.where(col(h>.53),V([1.,.68,.109]),hue)
            s.deploy('dust',p,(.000927+.002*g**7)*f,hue,1.24+sparkle*2.,t+b,vel,1.+2.85*c)
            s.deploy('glint',p[::68],(.002+.013*sparkle[::68])*f[::68],[1.,.77,.321],1.965,a[::68]+2*t,None,1.6)
            s.deploy('glint',origin[None],.059*bell(age,.063,.059),[1.,.862,.593],3.484,t,None,1.632)
    def draw(self,t,eye,vp):
        s=self.s
        self.oven.use(t,eye,vp)
        s.begin(t,eye,vp,path(t),1.42*bell(t,.056,.133))
        s.deploy('dust',self.bk+Y*(-.089*t),.002+.008*self.a[0,-1800:]**6,rgb('8eafff'),.53,t)
        self.trail(t)
        if t>0.:
            self.fireworks(t);self.finishers(t)
            if self.n==4:
                self.splash(t);self.candy(t);self.ginger(t)
            else:self.roast(t)
        s.end()
class Feast(Stage):
    def assets(self,c,num):
        self.prop=Pieces(c,num-1)
        self.shop=Foundry(c,'');self.fx=Gag(self.shop,num)
    def targets(self,c,height,aa):
        super().targets(c,height,aa)
        self.smoke=Smoke(self)
    def draw(self,t,angle=None,view=None):
        if angle is not None:
            a=angle;y=.095+.153*sin(a*1.86)
            focus=V([0.,.092,.08])
            view=look(focus+V([sin(a)*cos(y),sin(y),cos(a)*cos(y)])*2.59,focus,1.372)
        eye,vp=view or cine(t)
        if not view:vp[:2]*=1.-.106*wave(t,.15,.473,.81,1.29)
        self.prop.draw_prop(t,self.ms,eye,vp)
        self.c.enable_only(gl.DEPTH_TEST)
        self.fx.draw(t,eye,vp)
        return self.smoke.finish(t,eye,vp)
def tests():
    for num in (4,5):
        sc=Feast(540,4,num)
        sheet=Image.new('RGB',(3*448,4*252))
        for j,t in enumerate([-.928,-.278,.084,.18,.264,.386,.491,.593,.762,.917,1.101,1.412]):
            im=sc.still(t)
            im.save(RETAKE/f'{num}_{j}.jpg',quality=96)
            sheet.paste(im.resize((448,252),Image.Resampling.LANCZOS),(448*(j%3),252*(j//3)))
            assert sc.c.error=='GL_NO_ERROR'
        sheet.save(RETAKE/f'{num}.jpg',quality=95)
        print(num,'OK',flush=True)
        sc.c.release()
if __name__=='__main__':tests()
