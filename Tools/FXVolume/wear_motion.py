"""Full hat performance on the FX flight path. A 90 Hz presentation rig and a separate 60 Hz camera."""
from gilded import *
from model import rot
from antlers import Aurora
import space
import wave as pcm
LIVE=OUT/'Full'
LIVE.mkdir(exist_ok=True)
SRC=HERE/'input/acting'
class Costume:
    def __truediv__(self,k):
        return (SRC/k) if (SRC/k).exists() else HERE/'input'/k
meta=json.loads((SRC/'catalogue.json').read_text())
DT=1/90
seconds=np.arange(901)*DT
stamps=hermite([[0,0],[.35,33],[.53,46],[1.076,99],[1.42,131],[2.24,156],[2.8,181],[3.6,253],[6.78,539],[10,539]])
# After takeover by the wearer, move through both profiles and finish with a springy nod.
acting=hermite([[0,0,0,0],[3.25,0,0,0],[3.84,.137,-.049,-.021],[4.54,-.109,.085,.07],
 [5.12,-.15,-.046,.021],[5.74,.156,-.116,-.086],[6.28,.22,-.09,.019],[6.86,.069,.109,.001],
 [7.23,-.023,.062,-.072],[7.66,.584,-.077,.145],[7.86,.531,-.091,.126],
 [8.346,-.527,.055,-.212],[8.58,-.467,.036,-.152],[8.96,.084,-.16,.093],
 [9.245,.127,.255,-.069],[9.56,-.07,-.079,.047],[9.83,.022,.014,.0],[10,0,-.021,0]])
def actor_root(t):
    root,head=body(t)
    yaw,pitch,lean=acting(t)
    root=root@mat(p=(.021*lean,-.021*bell(t,9.22,.167),.009*bell(t,8.51,.43)))
    return root,root@np.linalg.inv(body(t)[0])@head@mat(pitch,yaw,lean,pivot=V([0.,-.126,.0]))
def world(t,n):
    if t<hit:return hat_pose(t,n-1)
    x,y,z,s=meta['hats'][n-1]['fit']
    return actor_root(t)[1]@mat(p=V([x,y,z])*.001,scale=s)
def rv(v):
    a=np.linalg.norm(v,axis=-1,keepdims=True)*.5
    return rot(np.concatenate([v*(.5*np.sinc(a/np.pi)),np.cos(a)],-1))
def filt(p,limit,tau0):
    v=np.diff(p,axis=0,prepend=p[:1])/DT
    a=np.clip(np.diff(v,axis=0,prepend=v[:1])/DT,-limit,limit)
    for i in range(1,len(a)):a[i]=a[i-1]+DT/(DT+tau0)*(a[i]-a[i-1])
    return a
def oscillate(drive,omega,damp,impulse=None,hard=0.):
    out=[];p=np.zeros_like(drive[0]);v=0*p
    for i,d in enumerate(drive):
        if impulse is not None:v+=impulse[i]
        for _ in range(6):
            v+=(d-omega*omega*p*(1.+hard*p*p)-2.*damp*omega*v)*(DT/6.)
            p+=v*(DT/6.)
        out.append(p.copy())
    return V(out)
def baubles(h,W,R):
    values=[]
    for j,b in enumerate(meta['tree']['balls']):
        anchor=V(b['xyz'])
        a=filt(W[:,:3,3]+W[:,:3,:3]@anchor,28,.024)+9.81*Y
        fx,_,fz=-np.einsum('fji,fj->if',R,a)
        rx=[.469472,-.559193,-.961262][j];rz=[.882948,.829038,.275637][j]
        target=np.c_[.91*np.tanh((rz*fx-rx*fz)/8.6),.39*np.tanh((rx*fx+rz*fz)/8.6)]
        impulse=np.zeros_like(target)
        impulse[[46,128,252],0]=V([10.6,-5.8,8.5])*(-1 if j==1 else 1)
        impulse[252,1]=5.4
        w=np.sqrt(9.81/b['length'])*(.78+.057*j)*V([1.,1.32**.5])
        swing,lift=oscillate(target*w*w,w,V([.16,.24/1.32**.5]),impulse).T
        tangent=.74*np.tanh(swing/.74)
        radial=[.833,.615,1.086][j]+.137*np.tanh(lift/.24)
        values.append(affine(rv(vector(rx*tangent-rz*radial,0.,rz*tangent+rx*radial)),anchor))
    return values
def coil(m,W,R):
    # GiftSpring parameters, 3 finite segments. Limit force before integration.
    a=filt(W[:,:3,3]+.23*R[:,:,1],26,.051)+1.35*Y
    force=1.35*Y-np.einsum('fji,fj->fi',R,a)
    limit=V([2.2,4.5,2.2])
    v=V([.91,.86,.72])*limit*np.tanh(force/limit)
    push=np.zeros_like(force);push[252,1]=-.245
    dx,dy,dz=oscillate(v,V([2.17,2.73,2.14])*tau,V([.092,.115,.13]),push,680.).T
    d=np.where(dy>0,.034,.0155);dy=d*np.tanh(dy/d)
    theta=vector(15.*dz,0.,-26.*dx)
    l=np.maximum(1e-9,np.linalg.norm(theta,axis=-1,keepdims=True))
    theta*=.798*np.tanh(l/.798)/l
    ph=theta[:,None]*V([0,.185,.555,1.])[None,:,None]
    rotations=rv(ph)
    pts=m.pivot[5:9]
    steps=np.einsum('fkij,kj->fki',rv((ph[:,:-1]+ph[:,1:])*.5),np.diff(pts,axis=0))
    rim=V([[-.11694,-.02443,-.07797],[.11037,.01211,.06869],[-.06907,-.04164,.10831],[.06336,.02677,-.11828],
        [-.0944,-.03459,-.00214],[-.11423,-.02711,-.07777],[-.09116,-.03645,.03093]])
    y=(rotations[:,3,1,:]@rim.T).min(1)+pts[0,1]+steps[:,:,1].sum(1)
    gap=.178-y-dy
    extension=dy+.5*(gap+np.sqrt(gap*gap+.000016))
    steps[:,:,1]+=np.outer(extension,[.17,.35,.48])
    sites=pts[0]+steps.cumsum(axis=1)
    mats=np.tile(np.eye(4),(len(W),12,1,1))
    for j in range(3):mats[:,6+j]=affine(rotations[:,j+1],sites[:,j]-pts[j+1],pts[j+1])
    mats[:,9:]=mats[:,8:9]
    return mats
def fill_skin(h):
    n=h.s+1;m=h.hat;t=seconds
    W=V([world(s,n) for s in t])
    R=W[:,:3,:3]/np.linalg.norm(W[:,:3,0],axis=1)[:,None,None]
    bank=np.fromfile(SRC/'motion.f32','<f4').reshape(12,540,12,7)[n-1].astype(float)
    if n==12:
        fr=stamps(t)[:,0]
        fr=np.where(fr<535,fr,182+(fr-182+(t-6.78).clip(0)*90)%357)
    else:fr=stamps(t)[:,0]
    j=np.minimum(fr.astype(int),538);x=(fr-j)[:,None,None]
    v=bank[j]*(1.-x)+bank[j+1]*x
    if n==12:
        handoff=fr<250
        w=smooth(fr,182,220)[:,None,None]
        v=np.where(((t>6.64)&handoff)[:,None,None],bank[534]*(1-w)+w*v,v)
    if n==6:
        v[:,1,:3]=col(smooth(t,hit,hit+3.)+.24*bell(t,1.23,.17))*V(meta['shift'])
    rest=m.bind.copy();rest[1:]=m.inv[m.parent[1:]]@rest[1:]
    local=affine(rest[None,:,:3,:3]@rot(v[:,:,3:]),rest[None,:,:3,3]+v[:,:,:3])
    tremor=np.fromfile(SRC/'fear.f32','<f4').reshape(12,90,7)[n-1,np.arange(len(t))%90]
    reaction=wave(t,.29,.67,1.31,1.83)
    local[:,0,:3,3]+=tremor[:,:3]*col(reaction)
    local[:,0,:3,:3]=local[:,0,:3,:3]@rv(tremor[:,3:6]*col(2*reaction))
    G=local.copy()
    for j in range(1,12):G[:,j]=G[:,m.parent[j]]@G[:,j]
    S=G@m.inv
    if n==8:S=S[:,:1]@coil(m,W,R)
    if n==1:h.ornaments=baubles(h,W,R)
    # Inertial layer for the new turn/nod. Anchor is a physical point on the hat.
    a=filt(W[:,:3,3]+.21*R[:,:,1],26,.031)+9.81*Y
    drive=9.81*Y-np.einsum('fji,fj->fi',R,a)
    freq=tau*[1.52,1.97,2.23,2.08,2.15,3.44,1.86,3.54,2.05,2.95,1.48,2.35][n-1]
    q=oscillate(5.*np.tanh(drive/5.),freq,.295)
    q2=oscillate(q*freq**2,freq*1.19,.31)
    q=(.58*q+.42*q2)*col(smooth(t,3.4,4.25))
    h.eng=q
    def flex(parts,anchor,weight):
        if isinstance(parts,int):parts=[parts]
        x,y,z=np.tanh(q/.025).T
        k=weight
        angle=vector(z*.238*k,.118*x*k,-x*.291*k)
        p=V(anchor)*.001
        A=affine(rv(angle),col(.011*y*k)*Y,p)
        S[:,parts]=A[:,None]@S[:,parts]
    if n==1:
        for j,k in enumerate([.015,.11,.53,.91,1.,1.]):flex(6+j,[7,158,7],k)
    if n==2:
        for j,k in enumerate([.1,.58,.94,1.,1.]):flex(7+j,[0,187,37],k)
    if n==3:
        flex(list(range(5,12)),[0,92,0],.58)
        for k,x0 in [(5,-54),(8,54)]:flex([k,k+1,k+2],[x0,161,-5],.63)
    if n==4:
        flex(list(range(5,12)),[0,95,0],.71)
        for j,k in [(6,-1),(7,1)]:flex(j,[92*k,101,9],1.06)
    if n==5:
        for j,k in enumerate([.05,.15,.38,.67,.88,.96,.96]):flex(5+j,[4,119,0],k*.61)
        flex(11,[95,209,-5],1.13)
    if n==6:flex(5,[0,133,0],.25)
    if n==7:
        flex(6,[0,95,0],.93)
        for j,k in [(8,-1),(10,1)]:flex([j,j+1],[33*k,98,127],1.84)
    if n==9:
        for j,k in enumerate([.25,.82,1.15]):flex(j+9,[61,165,62],k)
    if n==10:flex(11,[0,248,0],1.85)
    if n==11:
        for j,k in enumerate([.06,.31,.62,.94,1.,1.,1.]):flex(j+5,[-28,90,10],1.25*k)
    if n==12:
        for j,k in [(5,-1),(8,1)]:flex([j+1,j+2],[k*67,243,4],.56)
    h.skin=S.astype('f');h.frames=fr
    h.kicks=[]
    for f in meta['kicks']:
        start=np.flatnonzero((fr>=3*f)&(np.roll(fr,1)<3*f))
        h.kicks.extend(t[start])
    assert np.isfinite(h.skin).all()
    np.savez_compressed(LIVE/f'{n:02}-pose.npz',skin=h.skin,time=t,world=W,source=fr,forces=q)
def sample(a,t):
    u=np.clip(t*90.,0.,len(a)-1);j=int(u)
    return a[j]*(1.-(u-j))+a[min(j+1,len(a)-1)]*(u-j)

class Performer(objects.Scene):
    def __init__(self,c,n):
        original=objects.ASSET
        objects.ASSET=Costume()
        try:super().__init__(c,n-1)
        finally:objects.ASSET=original
        self.num=n;self.row=meta['hats'][n-1]
        self.blink=V(self.row['blink'])
        fill_skin(self)
        if n==3:self.lamp=Aurora(c,self)
        if n==12:
            self.snow=Foundry(c,'')
            rng=np.random.default_rng(493)
            self.flakes=rng.random((5,82))
    def action(self,t):
        a=sample(self.skin,t)
        p=self.hat.pos.copy();n=self.N.copy()
        if len(self.blink):
            q=t*30.;z=int(q)
            values=self.blink[z%120]*(1.-(q-z))+self.blink[(z+1)%120]*(q-z)
            gaze=.74*bell(t,1.3,.7)-.69*bell(t,4.7,.38)-.59*bell(t,7.5,.21)+.74*bell(t,8.25,.28)
            values[self.row['indices']]=[max(-gaze,0),max(gaze,0),.28*bell(t,5.93,.29),.82*bell(t,3.24,.39)]
            for k,ids,dp,dn in self.targets:
                if abs(values[k])>.00001:
                    p[ids]+=dp*values[k];n[ids]+=dn*values[k]
        fields=(self.weights@a[:,:3,:].reshape(12,12)).reshape(-1,3,4)
        return np.einsum('ijk,ik->ij',fields[:,:,:3],p)+fields[:,:,3],np.einsum('ijk,ik->ij',fields[:,:,:3],n)
    def draw(self,t,target,eye,vp,H):
        root,hd=actor_root(t)
        self.H=H
        p,n=self.action(t)
        self.high=np.max(p@H[1,:3]+H[1,3])
        items=[]
        for geo,sl in self.parts:
            geo.data[:,:3]=p[sl];geo.data[:,3:6]=n[sl]
            geo.buf.write(geo.data);geo.obj=H;items.append(geo)
        for j,ball,anchor in self.baubles:
            ball.obj=H@sample(self.ornaments[j],t)
            items.append(ball)
        # The new snowman already has an integrated snow lip.
        face,eyes,pupils,shut,coat=self.people
        coat.obj=root;face.obj=shut.obj=hd
        items.extend([face,coat])
        blink=max(bell(t,a,w) for a,w in [(.85,.062),(2.88,.158),(4.32,.074),(5.72,.208),(7.18,.075),(8.19,.074),(9.27,.103)])
        if blink>.69:items.append(shut)
        else:
            eyes.obj=hd@mat(scale=[1,1-blink,1],pivot=V([0,-.07,0]))
            pupils.obj=eyes.obj@mat(p=(-.003*(1-smooth(t,1.9,2.35))+.003*bell(t,7.41,.26)-.003*bell(t,8.1,.26),.004*bell(t,2.21,.57)+.002*bell(t,4.5,.8),0))
            items.extend([eyes,pupils])
        self.c.enable_only(gl.DEPTH_TEST)
        self.shadow.use();self.shadow.clear()
        for o in items:o.draw(True)
        target.use();target.clear()
        self.shadow_tex.use(4)
        matrix(self.pg['vp'],vp);self.pg['eye'].value=tuple(eye)
        self.pg['magic'].value=tuple((.7*bell(t,1.45,.25)+.42*bell(t,1.83,.24)+2.9*bell(t,2.866,.15)+.22)*self.bounce)
        for o in items:
            if not o.params['glass']:o.draw(False)
        self.c.enable(gl.BLEND);self.c.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA
        for o in items:
            if o.params['glass']:o.draw(False)
        self.c.enable_only(gl.DEPTH_TEST)
        if self.num==3:self.lamp.draw(t,eye,vp,target)
        if self.num==12:
            s=self.snow;s.begin(t,eye,vp,H[:3,3],0)
            for j,start in enumerate(self.kicks):
                if t<start or t>start+.78:continue
                a,b,c,d,e=self.flakes
                age=t-start-.095*b
                an=a*tau+2*j
                orig=world(start,12)
                seed=vector(.062*np.cos(an)-.0102,.19055,.016+.055*np.sin(an))
                vel=vector(.31*np.cos(an),.195+.39*d,.292*np.sin(an))
                pos=points(orig,seed)+col(age)*(vel@orig[:3,:3].T)-col(.99*age**2)*Y
                s.deploy('orb',pos,(.0016+.005*c**3)*wave(age,0,.02,.19,.59+e*.075),[.82,.93,1.],.15,t+an,None,1.26)
            s.end()
def camera(t):
    eye,vp=main_cam(min(t,7.55))
    if space.VARIANT==7:vp[:2]*=1.-.119*bell(t,1.305,.325)
    go=wave(t,3.06,3.94,6.98,7.55)
    vp[1]-=.083*wave(t,6.05,6.85,7.07,7.52)*vp[3]
    vp[:2]*=1.-go*.079
    vp[1]-=.095*go*vp[3]
    if t<7.14:return eye,vp
    u=smooth(t,7.14,7.95)
    az=-.23+.35*smooth(t,7.7,9.82)
    center=V([.495,.069,0.])
    pos=center+V([sin(az),.058,cos(az)])*(1.151+.066*bell(t,9.48,.48))
    eye=eye*(1.-u)+pos*u
    at=aim(min(t,7.55));at[1]-=.108*smooth(t,5.8,7.45)
    eye,cam=look(eye,at*(1.-u)+center*u,1.475)
    cam[:2]*=1.-go*.079
    cam[1]-=(.095*go+.083*wave(t,6.05,6.85,7.07,7.52))*cam[3]
    return eye,cam
class Complete(Stage):
    def assets(self,c,num):
        self.hat=Performer(c,num)
        self.hat.bounce=rgb(palettes[num-1][0])
        self.shop=Foundry(c,'')
        self.bulbs=Mesh(self.shop,icosphere(),64)
        self.spell=Festival(self.shop,num)
        self.title=Wordmark(c,num)
        self.spell.words=lambda t:None
        if num==1:
            h=self.hat;self.pt=V([x['xyz'] for x in h.lights])
            self.near=np.argmin(np.linalg.norm(self.pt[:,None]-h.hat.pos,axis=2),axis=1)
            self.offset=self.pt-h.hat.pos[self.near]
    def draw(self,t,angle=None,view=None):
        space.VARIANT=self.num
        eye,vp=view or camera(t)
        h=self.hat
        h.draw(t,self.ms,eye,vp,world(t,self.num))
        if t<4.55:self.spell.draw(t,eye,vp,h.H)
        else:
            self.shop.begin(t,eye,vp,h.H[:3,3],0.);self.spell.snow(t);self.shop.end()
        if self.num==1:
            v=np.vstack([g.data[:,:3] for g,sl in h.parts])[self.near]+self.offset
            xyz=points(h.H,v)
            colors0=V([i['color'] for i in h.lights])
            phase=(t*15/2.8-np.arange(15))%7.5
            phase=np.where(phase>5.95,phase-7.5,phase)
            u=np.clip(1.-np.where(phase<0,-phase/1.55,phase/3.5),0,1)
            level=.045+.955*smooth(u)
            self.bulbs.draw(np.c_[xyz,np.tile((np.eye(3)*.00484).ravel(),(15,1)),colors0,4.43*level])
        if 3.174<t<7.214:
            scale=V([.00157,.001087,.00144])
            center=V([.5+.25*(h.H[0,3]-.5),h.high+.052+self.title.height*.5*scale[1],-.024])
            self.title.swing(t-3.174,mat(y=.068*sin(2.3*t),p=center,scale=scale),eye,vp)
        return self.resolve(t,eye,vp,1.+.078*bell(t,1.4,.08)+.204*bell(t,2.874,.067))
def test(ids):
    f=Image.new('RGB',(4*372,210*len(ids)))
    for k,n in enumerate(ids):
        sc=Complete(360,4,n)
        for j,t in enumerate([.81,5.11,7.75,8.46]):
            im=sc.still(t)
            im=im.resize((372,210),Image.Resampling.LANCZOS)
            f.paste(im,(j*372,k*210))
        print(n,sc.c.error,flush=True)
        sc.c.release()
    f.save(LIVE/f'board{ids[0]}.jpg',quality=95)
if __name__=='__main__':test([int(v) for v in sys.argv[1:]] or [1,2,5,8])
