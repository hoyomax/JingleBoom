"""Solstice / 01B. Deterministic 3D emitters. World +Y up, metre / second units.
Closed-form ballistic drag with gravity and a time-varying helical force.
Each derivative, orientation and emission phase is independent of the lens."""
from photon import *
gold=rgb('ffb332');warm=rgb('ffe480');cream=rgb('fff6c6');ruby=rgb('ff1424')
fir=rgb('09c955');mint=rgb('00ff91');ice=rgb('4ce5ff')
paint=V([cream,warm,gold,cream,warm,ruby,fir,ice])
X=V([1.,0.,0]);Y=V([0.,1.,0]);Z=V([0.,0.,1.])
def vector(x,y,z):return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
def col(v):return np.asarray(v)[...,None]
def wave(t,a,b,c,d):return smooth(t,a,b)*smooth(t,d,c)
def orbit(t):
    if t<=hit:return track(t)
    return points(hat_pose(t),[0,.12,0])

def sweep(t,u,lane=0.):
    # Project the normal frame along the world-space motion, not the camera.
    p=track(u)
    tangent=norm(track(u+.002)-track(u-.002))
    v=norm(np.cross(tangent,Z))
    w=norm(np.cross(v,tangent))
    age=t-u
    dz=smooth(age,0,.41)
    on=smooth(u,1.29,1.79)*smooth(u,2.76,2.42)
    a=6.28*(1.52*u-.36*t)+lane
    rad=(.027+.077*on)*(.78+.24*np.sin(13*u+lane))*(.46+.54*dz)
    p=p+col(rad)*(v*col(np.sin(a))+.92*w*col(np.cos(a)))
    p+=col(dz)*(.048*v*col(np.sin(9*u-3*t))+.036*w*col(np.cos(7*u+t)))
    p[:,1]-=.078*age**2
    return p

class Spells:
    def __init__(self,shop):
        self.shop=shop
        rng=np.random.default_rng(94127)
        self.seed=rng.random((18,148000),dtype='f')
        self.normal=rng.standard_normal((122000,3)).astype('f')
        self.col=paint[np.floor(self.seed[9]*8).astype('i')]
        self.frost=norm(self.normal[:4950])*col(2.5+7*self.seed[1,:4950])
        self.frost[:,1]*=.72
        # Per-grain emission is invariant across views and frame rates.
        self.born=np.linspace(1.402,2.762,114000)
        self.origins=sweep(self.born,self.born,np.floor(self.seed[1,:114000]*4)*pi/2)
        self.forward=norm(track(self.born+.001)-track(self.born-.001))
    def dust(self,p,v,r,energy,c,t,star=True):
        shop=self.shop
        if not len(p):return
        # Angular velocity is seeded at birth. Hot grains have short tails.
        k=self.seed[5,:len(p)]
        L=np.linalg.norm(v,axis=1)
        shop.deploy('dust',p,r,c,energy,t*4+k*6,v,1.18+np.minimum(5.,L*.94))
        if star:
            ix=np.arange(0,len(p),107)
            a=k[ix]*tau+.75*t
            shop.deploy('glint',p[ix],r[ix]*3.45,c[ix],energy[ix]+.2,
                np.sin(a*3)*.48,vector(np.sin(a),np.cos(a),.47*np.cos(a*2)),1.43)
    def snow(self,t):
        a,b,c,d=self.seed[:4,:len(self.frost)]
        p=self.frost+V([.25,.09,.38])
        p[:,1]+=np.sin(t*.31+7*b)*.37-t*.053
        p[:,0]+=.15*np.sin(t*.67+7*d)
        self.shop.deploy('dust',p,.002+.009*c**6,[.26,.56,.91],.09+.36*(.5+.5*np.cos(a*8+t*3)),a+t,self.normal[:len(p)])
    def charge(self,t,H):
        s=self.shop
        f=wave(t,-.14,1.22,1.42,1.89)
        if f<=0:return
        a,b,c,d,e,j,k=self.seed[:7,:10600]
        spin=t*2.5+t*t*1.6
        phase=spin+tau*a
        layer=(np.floor(e*3)-1)
        y=.114+layer*.092+.047*np.sin(phase*1.5-a*pi+layer*2.094-t*2)
        radius=(.235-.076*f)+.052*layer+.194*(1-f)*d**2
        q=vector(radius*np.cos(phase),y,radius*np.sin(phase))
        p=points(H,q+self.normal[:len(q)]*(.004+.028*col(c**6)))
        v=vector(-np.sin(phase),.25+np.sin(b),np.cos(phase))
        self.dust(p,v,(.00035+.0012*j**4)*f,(.52+2*k**3)*f,self.col[:len(p)],t)
        for i in range(3):
            u=np.linspace(0,1,154)
            a=spin*1.24+i*tau/3-3.85*u
            r=(.272-.109*f)*(.911+.14*np.cos(a+u+i))
            h=.03+.206*u+.033*np.cos(a*2+t+i)+.068*(1-f)
            h-=.146*np.maximum(0,np.sin(a))*(1-u)*smooth(t,.8,1.32)
            p=points(H,vector(r*np.cos(a),h,r*np.sin(a)))
            s.tube(p,f*.0015*(1-u)**1.3,['ffbc3f','ffed86','18e16f'][i],1.1+1.6*(1-u))
            s.deploy('star',p[:1],.012*f,[warm,ruby,mint][i],1.54,a[:1],vector(np.sin(a[:1]),np.ones(1),np.cos(a[:1])))
    def ribbons(self,t):
        if t<1.32 or t>3.18:return
        s=self.shop
        lo=max(1.402,t-1.315)
        hi=min(t,2.758)
        if hi-lo<.012:return
        u=np.linspace(lo,hi,384)
        age=t-u
        swell=wave(t,1.32,1.57,2.67,3.08)
        taper=swell*(.38+.62*np.maximum(0,np.sin(pi*(u-lo)/(hi-lo)))**.55)*smooth(age,1.315,1.044)*smooth(u,1.402,1.492)
        for i,c in enumerate(['d20816','007d36','ff281a','14cc6a']):
            p=sweep(t,u,i*pi/2)
            twist=8*u-t*3.1+2.19*i+.65*np.sin(u*11)
            width=[.021,.010,.013,.005][i]*taper
            s.tube(p,.00182*taper,c,.02,.4,12,width,twist,edge=i<3)
            a=np.arange(4+i*3,len(u)-2,10)
            # Coloured glass bulbs and lightly drifting gold chain.
            if i%2:
                q=p[a]
                ink=paint[(np.arange(len(a))+i*5)%8]
                s.deploy('orb',q,taper[a]*.0059,ink,.78+.54*np.sin(t*8+u[a]*14))
                s.deploy('bead',q+.004*Y,taper[a]*.0033,warm,.25)
            for k in range(2):
                fil=sweep(t,u,i*pi/2+.24+.49*k)+vector(.012*np.sin(u*29+t*k),.009*np.cos(u*27+t),.018*np.cos(17*u+i))
                s.tube(fil,taper*(.00054+.00034*k),['ffcd4b','fff4aa'][k],.68+.86*np.sin(16*u+t*4)**4,.6,5)
        # Curling ribbon tips driven out from the leading knot like wrapping ribbon.
        for j in range(5):
            u=np.linspace(0,1,182)
            a=t*3.2+j*tau/5
            up=norm(V([-.38*cos(a),cos(a),sin(a)]))
            root=orbit(t)
            forward=norm(track(hi+.003)-track(hi-.003))
            side=norm(np.cross(forward,up))
            up=norm(np.cross(side,forward))
            hook=smooth(u,.53,1)
            bend=(.024+.141*u**1.5+.058*np.sin(tau*hook))
            p=root-col(.159+.325*u-.132*hook)*forward+col(bend)*up+col(.035*np.cos(8*u))*side
            f=wave(t,1.64+j*.043,2.133,2.438,2.77)
            p=root+(p-root)*f
            if f>.01:
                width=f*.012*np.sin(pi*u)**.49
                s.tube(p,width*.119,['df0f16','08b559','ffb325','e6111a','b80010'][j],.075,.54,10,width,twist=u*5+t*2+j,edge=True)
                s.deploy('orb',p[178:179],.011*f,[ruby,warm,mint,ruby,gold][j],.24)
        # Free particles follow the accelerating strands with inertia; the
        # vortices around the strands decay as gravity takes over.
        ia,ib=np.searchsorted(self.born,[lo,hi])
        ix=slice(ia,ib)
        if ib<=ia:return
        b,c,d,e,j,k,a=self.seed[:7,ix]
        age=t-self.born[ix]
        R=.006+.055*c**4
        y=1.-np.exp(-2.64*age)
        axis=self.forward[ix]
        v=norm(np.cross(axis,Z))
        w=norm(np.cross(axis,v))
        spin=b*tau+age*(4.6+3.4*e)
        swirl=col(np.cos(spin))*v+col(np.sin(spin))*w
        drift=col((j-.48)*.17)*axis+self.normal[ix]*col(.013+.061*d**4)
        p=self.origins[ix]+col(y)*drift+col((.23+.77*y)*R)*swirl
        p+=col(.107*y)*v*col(np.sin(8*self.born[ix]-3*t))
        p[:,1]-=.113*age**2
        velocity=drift*col(2.64*(1.-y))+.36*np.cross(axis,swirl)-col(.226*age)*Y+.24*axis
        life=.61+.74*a
        g=smooth(age,0,.07)*smooth(age/life,1.,.53)*swell
        r=(.000265+.00085*k**4+.0012*d**32)*g
        power=1.+3.64*(.5+.5*np.sin(53*b+t*(8+15*c)))**6
        color=self.col[ix]*.29+.71*np.where(col(e>.48),warm,cream)
        self.dust(p,velocity,r,power,color,t)
        Q=np.arange(0,len(p),226)
        if len(Q):
            s.deploy('star',p[Q],r[Q]*5.8,self.col[ix][Q],power[Q]*.23,spin[Q],axis[Q])
    def burst(self,t):
        s=self.shop
        dt=t-hit
        if dt<-.075 or dt>2.72:return
        base=V([.50,.066,0.])
        a,b,c,d,e,g,h,k,l,m,j=self.seed[:11,:60100]
        age=np.maximum(0,dt-.23*k**8+.016)
        theta=b*tau
        ray=np.floor(a*16)*tau/16+.092*np.sin(b*tau)+.7*(c-.5)*g**4
        offset=vector(.11*np.sin(theta),.01*np.cos(theta),.106*np.cos(theta))
        # Rays form a double star crown. Separate lobes sweep in depth.
        D=vector(np.cos(ray),np.sin(ray)*.84+.31,(d-.5)*1.38+.46*np.sin(ray*3))
        speed=.52+2.12*l**2+.31*np.sin(ray*5)
        vel=D*col(speed)
        u=(1-np.exp(-2.76*age))/2.76
        p=base+offset*col(1.-smooth(age,0,.29)*.95)+vel*col(u)+self.normal[:len(age)]*col(.055*u)
        p[:,1]-=.49*age**2
        p[:,2]+=.094*u*np.sin(age*5+a*14)
        v=vel*col(np.exp(-2.76*age))-Y*col(.98*age)
        life=.45+1.5*e**2
        alpha=smooth(age,0,.041)*smooth(age/life,1.,.43)
        # Open space in front of the recipient's face.
        alpha*=1-.99*smooth(p[:,2],.01,.105)*smooth(abs(p[:,0]-.5),.19,.074)
        size=(.00038+.00124*h**6)*alpha
        color=self.col[:len(a)]*.61+.39*warm
        self.dust(p,v,size,1.14+2.58*np.sin(9*t+17*m)**8,color,t)
        idx=np.arange(0,len(a),449)
        s.deploy('star',p[idx],alpha[idx]*(.006+.021*j[idx]**2),self.col[idx],.22+1.4*g[idx]**4,theta[idx]+t*3.5,v[idx])
        idx=idx[::6]
        s.deploy('snow',p[idx],alpha[idx]*.026,cream,.54,np.sin(t*2+j[idx]*6),v[idx])
        # Three-dimensional shock filament rings, not facing the camera.
        for i,ax in enumerate([0.,.942,-.57]):
            g=wave(dt,-.015,.072,.15,.71)
            r=.082+[.59,.442,.47][i]*(1-exp(-5.3*max(0,dt)))
            angle=np.linspace(0,tau,236)
            q=points(mat(x=ax,y=dt*.79,z=i*1.5,p=base+.082*Y),vector(r*np.sin(angle),.023*np.cos(5*angle+dt*3),r*np.cos(angle)))
            s.tube(q,.00148*g,['ffdd71','ffbd33','ffe692'][i],.4+1.1*g)
        # Converging arc over the crown. Persistent warm glitter falls in the wake.
        for side in [-1,1]:
            u=np.linspace(0,1,242)
            age=dt-.51*u
            f=wave(age,-.04,.092,.22,.58)
            a=u*3.15-1.21
            q=base+vector(side*(.09+.34*np.cos(a)),.22+.246*np.sin(a),.18*np.sin(4.73*u+.54)-.09)
            s.tube(q,.0027*f,'ffc74a',1.45)
            s.deploy('bead',q[::9],.0044*f[::9],warm,1.35)
    def words(self,t):
        if not 3.05<t<6.96:return
        s=self.shop
        for i,m in enumerate(s.words):
            dt=t-3.12-i*.088
            up=smooth(dt,0,.611)
            down=smooth(t,6.194+i*.082,6.784+i*.051)
            size=up*(1-down)
            if size<.002:continue
            x=(i-1.5)
            offset=exp(-4.*max(dt-.49,0))*sin(13.6*(dt-.49))*smooth(dt,.33,.5)
            y=.534-.011*x*x+.005*sin(t*3+i*.76)+.034*offset-.17*(1-up)+.12*down
            a=mat(x=(up-1)*1.4+offset*.28,y=-x*.112+(1-up)*3.8+down*1.52+.104*sin(2.82*t+.63*i),
                 z=-x*.11+offset*.15+.04*sin(3.4*t+.96*i),p=(.5+x*.174*size,y,.02-.041*x*x-.24*(1-up)),
                 scale=.141*size*(1+.104*offset))
            m.one(a,power=.012+.28*bell(t,4.12+i*.129,.084))
        for sign in (-1,1):
            v=np.linspace(0,1,160)
            f=wave(t-.28*v,3.43,3.95,6.02,6.56)
            p=V([.5,.383,-.08])+vector(sign*(.048+.37*v+.027*np.sin(v*6)),.027*np.sin(v*5)+.087*v**4,.086*np.sin(v*6+t))
            s.tube(p,f*(.00098+.003*np.sin(pi*v)**3),'ffbe35',.44,.93,10)
            s.deploy('bead',p[::11]-.015*Y,f[::11]*.0035,cream,.75)
            for j in range(3):
                y=.519+.049*j-.081*(j%2)+.012*sin(3.5*t+j)
                v=V([[.5+sign*(.409+.061*j),y,-.051-.061*j+.062*sin(2.3*t)]])
                g=wave(t,3.68+j*.063,4.08+j*.063,6.17,6.59)
                if g>0:
                    featured=j==0 and self.id not in [1,3,6,12]
                    geo='mark' if featured else ('star' if j!=1 else 'glint')
                    ink=([1.,1.,1.] if self.id not in [2,7] else warm) if featured else warm
                    s.deploy(geo,v,g*[.045,.023,.017][j],ink,.105 if featured else .35,.68*sin(3*t+j),V([[sign*.24,1.,.23]]))
        a,b,c,d,e,j,k=self.seed[:7,118000:121800]
        gain=wave(t,3.08,3.786,6.25,6.93)
        u=((t-3.05)*.88+a)%1
        pos=vector(.5+(b-.5)*1.09,.325+.423*u,(c-.5)*.38-.17)
        r=gain*(.0005+.0024*e**6)*np.sin(u*pi)**1.3
        s.deploy('dust',pos,r,warm,1+2*np.cos(d*16+t*7)**4,t+j*5,self.normal[:len(a)],1.67)
    def draw(self,t,eye,vp,H):
        s=self.shop
        s.begin(t,eye,vp,orbit(t),1.8*bell(t,2.864,.12)+.5*bell(t,1.41,.13))
        self.snow(t)
        self.charge(t,H)
        self.ribbons(t)
        self.burst(t)
        self.words(t)
        s.end()
