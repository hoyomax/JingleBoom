"""Five physical throw studies. Existing snowball is excluded. PC-only."""
from produce import *
from model import rot
from PIL import ImageFont
import io
from shapely import box


TD=OUT/'Throws'
TD.mkdir(parents=True,exist_ok=True)
tags='pig clock coal cookie turkey'.split()
prop_names='金猪存钱罐 冰冻闹钟 幸运煤球 姜饼砖 圣诞火鸡'.split()
prop_titles='金铃开宝 冰封时刻 四叶熔光 糖霜旋风 金羽盛宴'.split()
colors=[s.split() for s in ['ffbd26 fff09c e51225 ff6a01','42caff dcfaff 3842ec 9a94ff','ff4706 ffa31d 20fc78 43475b','ff1d3e fff2b0 00dfb2 e47d21','ff9021 fff1a2 cb0c17 18bd62']]
IMPACT=1.50
COUNT=228
def sim_time(sec):
    dt=sec-IMPACT
    return dt if dt<0 else dt-.61*smooth(dt,.1,1.34)
def path(t):
    f=smooth(t,-.75,0.)
    v=smooth(t,-1.5,-.825)
    wind=bell(t,-.765,.198)
    return vector(-.622*(1-f)-.167*wind+.034*v*(1-f),.011*(1-f)+.055*v*(1-f)+.25*np.sin(pi*f)-.127*wind,.49*(1-f)+.148*wind)
def pose(t,i):
    a=smooth(t,-.74,-.019)
    breath=.066*sin(t*5)*smooth(t,0,-.35)
    w=bell(t,-.766,.167)
    pulse=.19*bell(t,-.034,.039)
    roll=[1,-1,-1,1,1][i]
    return mat(x=breath-.31*sin(a*pi)-.075,y=-.236*(1-a)*sin(4.9*t+.45)+roll*tau*a-.124*(1-a)-.028,
        z=breath+.31*w+roll*.34*sin(a*tau),p=path(t),scale=2.72*V([1.+w*.09+pulse,1.-w*.156-pulse*.72,1.+.05*w+pulse]))
def cine(t):
    a=smooth(t,-.75,.03)
    b=smooth(t,-.304,.315)
    r=smooth(t,1.17,2.45)
    focus=path(t)*V([.88-.315*smooth(t,-.778,-.426),.53,.86])
    focus[0]-=.232*bell(t,-.292,.209)
    focus+=V([.069*(1-a),-.046*sin(a*pi)+.067*b,.0])
    yaw=.122*sin(t*1.77)-.051+.44*smooth(t,.05,1.78)
    radius=1.014+.925*bell(t,-.39,.224)+1.236*b-.26*r
    eye=focus+V([sin(yaw),.077+.094*sin(t*1.68),cos(yaw)])*radius
    eye[1]+=.016*sin(79.*t)*exp(-12*max(t,0))*float(t>0)
    return look(eye,focus,1.426,.068*bell(t,-.398,.187)-.046*bell(t,.13,.136))

class Pieces(objects.Scene):
    """Voronoi bins split actual indexed GLB triangles into independent moving fragments."""
    def __init__(self,c,i):
        super().__init__(c,i,lighting_only=True)
        path=HERE/'input'/'throws'/(tags[i]+'.glb')
        g,read,_=read_glb(path)
        buf=path.read_bytes()
        data=buf[28+int.from_bytes(buf[12:16],'little'):]
        @lru_cache(None)
        def tex(k):
            v=g['bufferViews'][g['images'][g['textures'][k]['source']]['bufferView']]
            start=v.get('byteOffset',0)
            im=Image.open(io.BytesIO(data[start:start+v['byteLength']])).convert('RGBA')
            tx=c.texture(im.size,4,im.tobytes());tx.build_mipmaps();tx.anisotropy=8.
            return tx
        self.items=[];self.broken=[];self.i=i
        rng=np.random.default_rng(403+i)
        cells=norm(rng.normal(size=(29,3)))*col(rng.uniform(.029,.051,29))
        def visit(n,m):
            node=g['nodes'][n]
            R=rot(V(node.get('rotation',[0,0,0,1])))*V(node.get('scale',[1,1,1]))
            M=m@affine(R,V(node.get('translation',[0,0,0])))
            if 'mesh' in node:
                for pr in g['meshes'][node['mesh']]['primitives']:
                    a=pr['attributes']
                    pos=points(M,read(a['POSITION']));nr=norm(read(a['NORMAL'])@np.linalg.inv(M[:3,:3]))
                    geo=np.c_[pos,nr,np.ones_like(pos),read(a['TEXCOORD_0'])]
                    idx=read(pr['indices']).reshape(-1,3).astype('i')
                    material=g['materials'][pr['material']]
                    self.items.append(objects.Shape(self,(geo,idx.ravel()),material,tex))
                    p=pos[idx].mean(1)
                    key=np.argmin(((p[:,None]-cells[None])**2).sum(-1),1) if len(idx)>5100 else np.full(len(idx),29+n)
                    for k in np.unique(key):
                        tri=idx[key==k].ravel()
                        unique,rev=np.unique(tri,return_inverse=True)
                        part=objects.Shape(self,(geo[unique],rev),material,tex)
                        center=pos[unique].mean(0)
                        impulse=norm(center+rng.normal(size=3)*.004)
                        speed=rng.uniform(.8,2.16)
                        impulse=impulse*speed+V([0.,.48,.0])
                        impulse[2]*=.56
                        self.broken.append((part,center,impulse,rng.uniform(-9,9,3),rng.uniform(.47,1.12)))
            for j in node.get('children',[]):visit(j,M)
        for node in g['scenes'][g.get('scene',0)]['nodes']:visit(node,mat())
        self.H=pose(0,i)
    def draw_prop(self,t,target,eye,vp):
        if t<0:
            items=self.items
            M=pose(t,self.i)
            for ob in items:ob.obj=M
        else:
            items=[]
            for part,center,v,spin,life in self.broken:
                if t>=life:continue
                # The shared front breaks apart first. Ejected surface fragments then tumble out.
                h=points(self.H,center)
                pos=h+v*((1-exp(-2.64*t))/2.64)-.83*Y*t*t
                S=(1.-smooth(t/life,.0,.98))*(1.-.65*smooth(t,.0,.144))
                part.obj=mat(*(spin*t),p=pos,scale=S)@mat(p=-h)@self.H
                items.append(part)
        self.c.enable_only(gl.DEPTH_TEST)
        self.shadow.use();self.shadow.clear()
        for o in items:
            if not o.params['glass']:o.draw(True)
        target.use();target.clear()
        self.shadow_tex.use(4)
        matrix(self.pg['vp'],vp);self.pg['eye'].value=tuple(eye)
        self.pg['magic'].value=tuple(rgb(colors[self.i][0])*(.31+.36*bell(t,-.5,.18)+4.4*bell(t,.056,.121)))
        for o in items:
            if not o.params['glass']:o.draw(False)
        self.c.enable(gl.BLEND)
        self.c.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA
        for o in items:
            if o.params['glass']:o.draw(False)
        self.c.disable(gl.BLEND)

def disc(rad,thick,c,metal=.74):
    return solid(Point(0,0).buffer(rad,quad_segs=10),thick,c,metal)
def ring_mesh(outer,inner,z,c):
    return solid(Point(0,0).buffer(outer,quad_segs=13).difference(Point(0,0).buffer(inner,quad_segs=13)),z,c,.9)
def petal(sign=1):
    t=np.linspace(-pi,pi,61)
    shape=Polygon(np.c_[16*np.sin(t)**3,13*np.cos(t)-5*np.cos(2*t)-2*np.cos(3*t)-np.cos(4*t)]/33.)
    return affinity.translate(shape,0,.515)
@lru_cache(None)
def special(tag):
    if tag=='coin':
        return np.vstack([disc(1.,.106,'e68a08'),ring_mesh(1.013,.856,.139,'ffd046'),
            object_at(gem(),[0.,0.,.141],scale=[.742,.742,.294],color='ffdd73'),
            object_at(gem(),[0.,0.,-.098],scale=[.742,.742,.294],color='ffc351')])
    if tag=='clover':
        leaf=petal()
        g=union_all([affinity.rotate(leaf,i*90,origin=(0,0)) for i in range(4)]+[Point(0,0).buffer(.12)])
        return np.vstack([solid(g,.07,'ffb60f',.87),object_at(solid(g.buffer(-.067),.027,'19bc48',.36),[0.,0.,.12]),
            object_at(icosphere(),[0.,0.,.13],.156,'ffdd5b')])
    if tag=='gear':
        c=Point(0,0).buffer(.772,quad_segs=18)
        g=union_all([c]+[affinity.rotate(box(-.103,.67,.103,.945),j*30,origin=(0,0)) for j in range(12)])
        return solid(g.difference(Point(0,0).buffer(.44)),.076,'ffc856',.89)
    if tag=='rock':
        v=icosa()
        v[:,6:9]=rgb('241b2c');v[:,9]=.09
        return v
    if tag=='crumb':
        v=icosa()
        v[:,6:9]=rgb('cb7823');v[:,9]=.08
        return v
    if tag=='feather':
        u=np.linspace(0,1,32)
        r=.224*np.sin(u*pi)**.65
        mid=.159*u*u
        a=np.c_[mid-r*(.94+.06*np.sin(u*79)),u*1.93-.92]
        b=np.c_[mid+r,u*1.93-.92]
        return np.vstack([solid(Polygon(np.vstack([a,b[::-1]])).buffer(0),.035,'fff2bc',.15),
            object_at(solid(LineString(np.c_[mid,u*1.79-1.12]).buffer(.023),.024,'ffc073'),[0,0,.071])])
    if tag=='drum':
        ge=icosphere()
        return np.vstack([object_at(ge,[0,.204,0],[.515,.718,.54],'cc5911'),object_at(ge,[0,-.466,0],[.136,.5,.148],'ffe687'),
           *[object_at(ge,[.131*j,-.928,0],[.185,.157,.17],'fff0bc') for j in [-1,1]]])
    if tag=='buckle':
        g=box(-.925,-.61,.925,.61).buffer(.12).difference(box(-.773,-.435,.773,.435).buffer(.068))
        return np.vstack([solid(g,.109,'ffc232',.86),solid(box(-.9,-.066,.24,.066),.093,'e6950e')])
    if tag=='mint':return motif('mint')
    if tag=='cookie':return motif('cookie')
    if tag=='flake':return motif('snow')
    return gem()

class Blast:
    def __init__(self,s,i):
        self.s=s; self.i=i;self.hex=colors[i];self.pal=V([rgb(c) for c in self.hex])
        rng=np.random.default_rng(2512+i)
        self.random=rng.random((16,75000),dtype='f')
        self.n=rng.standard_normal((75000,3)).astype('f')
        self.axes=norm(self.n)
        self.bg=norm(self.n[:4600])*col(2.51+6*self.random[7,:4600])
        for kind in [['coin'],['gear','flake'],['rock','clover'],['crumb','mint','cookie'],['drum','feather','buckle']][i]:
            s.geo[kind]=Mesh(s,special(kind),512)
    def dust(self,t):
        s=self.s
        a,b,c,d,e=self.random[:5,:4600]
        p=self.bg+vector(.08*np.cos(2.*t+17*a),-.072*t+.21*np.sin(2.*b+t),0)
        s.deploy('dust',p,.001+.009*b**7,rgb('85beff'),.13+.51*c,self.random[2,:4600]*tau+t,self.axes[:4600])
    def tail(self,t):
        s=self.s
        if t>.53:return
        f=wave(t,-1.56,-.776,.016,.336)
        if f<=.001:return
        u=np.linspace(0.,1.,205)
        for k in range(4):
            phi=t*5.65+pi*k/2-3.96*u
            pivot=path(np.minimum(0,t-.61*u))
            r=(.18-.107*u)*f
            q=pivot+vector(r*np.cos(phi),.69*r*np.sin(phi*1.38),.92*r*np.sin(phi))
            q+=col(u**2)*vector(-.068,-.052,.0)
            q+=col(smooth(t,-.76,-.46)*(1.-u))*.04*Z
            q+=col(smooth(t,-.76,-.4)*smooth(u,.0,.23)*(1.-u))*.058*Y
            gain=f*(1-u)**1.6
            s.tube(q,.00161*gain,self.hex[k],.85,.6,7,width=.0074*gain,twist=u*4+t*2)
            a,b,c,d=self.random[:4,k*1500:k*1500+1500]
            ix=(a*204).astype(int)
            pts=q[ix]+self.n[k*1500:k*1500+1500]*col(.004+.022*b**3)
            s.deploy('dust',pts,(.00082+.0036*c**4)*gain[ix],self.pal[k],.54+d**4*2.34,phi[ix],self.axes[:1500])
            if k%2==0:
                s.deploy('glint',q[1::32],.011*gain[1::32],self.pal[1],.74,phi[1::32])
    def sparks(self,t):
        if t<0:return
        s=self.s;i=self.i
        n=[38200,44100,57600,36200,32800][i]
        a,b,c,d,e,g,h,k,l,m,z,q=self.random[:12,:n]
        age=np.maximum(0,t-k**3*[.245,.106,.39,.27,.315][i])
        strands=[11,12,12,7,16][i]
        theta=(np.floor(strands*a)+(b-.5)*(.16+1.32*c**3))*tau/strands
        spread=.79+.36*d
        if i==0:theta=.21+.84*np.pi*a+.33*np.sin(7*age+6*b)
        if i==1:theta+=.16*np.sin(5*age)
        if i==2:theta+=pi/4+.22*np.cos(age*2.+q)
        if i==3:theta+=1.54*age+.229
        if i==4:theta=np.where(np.cos(theta)>0.,1.,-1.)*(.37+1.67*c)-1.57+pi
        dv=vector(np.cos(theta)*1.19,.893*np.sin(theta)*spread+[.22,.04,.42,.17,.09][i],.9*(e-.49)*1.72+.31*np.sin(theta*3.))
        speed=(.39+2.632*g**1.26)
        vel=dv*col(speed)
        u=(1.-np.exp(-3.065*age))/3.065
        grav=[.92,.38,.93,.745,.59][i]
        p=vel*col(u)+self.n[:n]*col(.014+.042*smooth(age,.0,.23))
        p[:,1]-=grav*age**2
        if i==1:p*=col(1-.86*smooth(age,.64,1.03))
        life=.39+1.2*h
        gain=smooth(age,0,.039)*smooth(age/life,1.,.31)
        gap=smooth(age,.092,.32)*(1.-smooth(np.linalg.norm(p[:,:2],axis=1),.22,.425))
        gain*=1.-gap*[.65,.978,.889,.569,.732][i]
        fac=(.000532+.00196*m**7)*gain
        ink=self.pal[(4*l).astype(int)]
        if i==2:ink=np.where(col(z>.34),rgb('ff6109'),ink)
        if i==4:ink=np.where(col(z>.56),rgb('ffe193'),ink)
        v=vel-col(2*grav*age)*Y
        s.deploy('dust',p,fac,ink,.51+2.17*np.sin(12*t+14*k)**6,theta,v,1.18+speed*[.81,1.73,1.31,.68,.83][i])
        idx=np.arange(0,n,131)
        s.deploy('glint',p[idx],fac[idx]*4.2,ink[idx],1.09+1.36*z[idx],t+theta[idx],self.axes[idx],1.28)
        idx=np.arange(0,n,53)
        s.deploy('bead',p[idx],fac[idx]*(4.15 if i==3 else 2.5),ink[idx],.17,t+theta[idx],self.axes[idx],2.19 if i==3 else 1.5)
        # A second lower-speed halo follows the first shock front.
        n=8900
        a,b,c,d,f,h=self.random[:6,-n:]
        dt=np.maximum(0,t-.42*b)
        w=dt*(2+3*d)+tau*a
        r=(.07+.41*h)*(1.-np.exp(-5.45*dt))
        pos=vector(r*np.cos(w),(-.16+.52*c)*dt+.09*np.sin(w*2),r*np.sin(w))
        size=(.00045+.0025*d**5)*wave(dt,.00,.17,.38,.82+1.07*f)
        s.deploy('dust',pos,size*.78,self.pal[(h*3).astype(int)],.8+1.64*d**3,w,self.axes[:n],1.63)
    def fly(self,t,kind,n,r,spd,life=1.21,gravity=1.22,shape='sphere',tint=1,shine=.14,stretch=1,flatten=1,start=.0,wide=1.):
        s=self.s
        ix=slice(99+len(kind)*356,99+len(kind)*356+n)
        a,b,c,d,e,g,h,k,m=self.random[:9,ix]
        age=np.maximum(0,t-start-.225*d**3)
        axis=self.axes[ix]
        v=axis.copy()
        v[:,2]*=.8
        v[:,0]*=wide
        if shape=='fountain':v[:,1]=.37+.82*abs(v[:,1])
        if shape=='wing':
            v[:,0]=np.sign(v[:,0])*(.58+.64*b)
            v[:,1]=.25+1.15*(a-.28)
        vel=col(spd*(.39+.65*e))*v
        u=(1-np.exp(-1.68*age))/1.68
        p=vel*col(u)-Y*col(gravity*age**2)
        if self.i==1:
            p+=v*col(.313*smooth(age,.012,.242))
            p[:,2]-=.182*smooth(age,0,.224)
        axis=norm(axis+.55*vector(np.sin(a+5*age),np.cos(b+6*age),np.sin(8*age)))
        size=r*(.32+.68*c)*wave(age,.0,.082,.39*life,(.69+.53*h)*life)
        s.deploy(kind,p,size,tint,shine,5*k+age*(5+9*m),axis,stretch,flatten)
    def halo(self,t):
        i=self.i;s=self.s
        u=np.linspace(0,tau,241)
        for j in range(3):
            age=t-j*.049
            f=wave(age,0,.052,.142,.51)
            if f<.002:continue
            ang=u+t*1.71
            r=(.072+(.49+.058*j)*(1-exp(-6.4*age)))*(1.+[.041,.106,.182,.157,.049][i]*np.sin(ang*[5,12,4,7,2][i]))
            p=vector(np.cos(ang)*r,np.sin(ang)*r,.074*np.cos(ang*(j+2)))
            p=points(mat(x=[1.31,.012,.17,.41,1.05][i]-.25*j,y=.37*j-.36,z=.44*j),p)
            s.tube(p,.00241*f,self.hex[j%2],1.33,.7,8)
    def rays(self,t):
        s=self.s;i=self.i
        count=[12,12,16,14,11][i]
        u=np.linspace(0,1,80)
        for j in range(count):
            age=t-.022*(j%5)
            f=wave(age,.01,.116,.252,.7+.069*(j%4))
            if f<.003:continue
            a=j*tau/count
            ph=a+.16*np.sin(pi*u+a)
            if i==0:ph=.05+pi*j/count+.14*u
            if i==3:ph+=u*2.94+t*1.74
            if i==4:ph=pi*(.05+.92*j/count)+.22*np.sin(u*5+j)
            v=vector(np.cos(ph)*1.24,np.sin(ph)+.087,.6*np.sin(a*4+1)+.216*np.sin(7*u+j))
            r=(.08+(.44+.19*cos(a*3+.7))*(1-exp(-5*age)))*(.18+.82*u)
            p=col(r)*v-Y*col((u*age)**2*(.077 if i==1 else .52))
            if i==2:p+=.011*self.n[99*j:99*j+len(p)]*col(u)
            c=self.hex[j%2]
            s.tube(p,.00149*f*u**1.43,c,1.33,.74,7)
            s.deploy('star' if i!=1 else 'dust',p[-1:],.0125*f,rgb(c),1.41,t*4+a,self.axes[j:j+1])
    def coins(self,t):
        s=self.s
        self.fly(t,'coin',147,.046,2.01,1.45,1.27,'fountain',wide=1.24)
        self.fly(t,'star',86,.027,1.98,1.35,1.06,'sphere',rgb('ffdc39'),.78)
        f=wave(t,.016,.283,.619,1.68)
        if f<=0:return
        for j in [-1,1]:
            u=np.linspace(0,1,196)
            angle=j*(u*5.86+1.29*t)+pi*.5
            r=(.205+.361*u)*(.32+.68*smooth(t,0,.386))
            y=.51*u-.126+.08*np.cos(angle*1.93)-.37*(t-.375)**2
            p=vector(r*np.cos(angle),y,r*np.sin(angle))
            width=.016*f*np.sin(u*pi)**.61
            s.tube(p,.143*width,'ce0a14',.028,.55,9,width=width,twist=.5+u*3.43+t,edge=True)
            idx=np.arange(14,193,18)
            s.deploy('coin',p[idx]+.055*Y,.035*f,rgb('fff5d4'),.056,angle[idx]+6*t,vector(.19*np.cos(angle[idx]),1.,.29*np.sin(angle[idx])))
        # Large spinning jackpot token with a star stamped on both faces.
        p=V([[.02*sin(4*t),.144+.228*sin(2.64*t)-.068*t,.24]])
        axis=V([[.29*sin(5*t),1.,.29*cos(3*t)]])
        s.deploy('coin',p,.113*f,1,.105,.62*sin(t*6),axis)
    def clock(self,t):
        s=self.s
        self.fly(t,'flake',29,.044,1.64,1.36,.26,'sphere',rgb('a6ebff'),.36)
        self.fly(t,'gear',27,.044,1.53,1.13,.69)
        self.fly(t,'dust',186,.018,1.836,1.06,.51,'sphere',rgb('44a0fb'),.258,3.85)
        f=wave(t,.025,.236,.857,1.43)
        if f<=0:return
        R=.312*f*(1+.19*bell(t,.252,.097))
        M=mat(x=.21*cos(4.1*t),y=.387*sin(4.7*t),z=.12*sin(t*2.45),p=[0,.043,-.03])
        u=np.linspace(0,tau,241)
        for j in range(3):
            p=points(M,vector(np.sin(u)*(R+.014*j*f),np.cos(u)*(R+.014*j*f),.015*j*f))
            s.tube(p,[.0086,.002,.003][j]*f,['0156da','69c3ff','dbfaff'][j],[.065,.47,.83][j],.82,10)
        a=np.arange(60)*tau/60
        axes=vector(np.sin(a),np.cos(a),0.)@M[:3,:3].T
        featured=np.arange(60)%5==0
        r=np.where(featured,.012,.006)*f
        s.deploy('bead',M[:3,3]+axes*col(R-2.54*r),r,np.where(col(featured),rgb('ffc328'),rgb('68e8ff')),.45,a,axes,2.15,.81)
        for j in range(2):
            a=[1.57+.54*smooth(t,.12,.782),-.16+tau*smooth(t,.05,.68)-1.74*smooth(t,.74,1.35)][j]
            l=np.linspace(-.041,.164+.097*j,52)*f
            p=points(M,vector(l*sin(a),l*cos(a),.051+.02*j))
            s.tube(p,(.011-.005*j)*f,['fb1314','ffc32a'][j],.26,.48,12)
            s.deploy('bead',p[-1:],.018*f,rgb('ff5639'),.39,a)
        s.deploy('orb',points(M,[[0,0,.083]]),.03*f,rgb('ffb72b'),.16)
        s.deploy('flake',points(M,[[0,0,-.122]]),.281*f,rgb('187cba'),.057,t*.55,V([[0.,1.,-.28]]))
    def coal(self,t):
        s=self.s
        self.fly(t,'rock',148,.039,1.69,1.216,1.24,'sphere',1,.003,1.19)
        self.fly(t,'clover',38,.046,1.785,1.65,.639,'fountain',1,.086,start=.16)
        self.fly(t,'dust',332,.0091,2.26,1.135,.726,'fountain',rgb('ff8d0a'),1.12,2.92)
        f=wave(t,.104,.346,.75,1.56)
        if f<=0:return
        a=np.linspace(0,tau,340)
        radius=f*(.301-.097*np.cos(4*a))*(1.+.133*bell(t,.336,.097))
        for j in range(2):
            p=points(mat(y=.54*sin(4*t),z=.77+.16*sin(t*4)),vector(radius*np.sin(a),radius*np.cos(a),.051*np.sin(4*a+j)))
            p=p*(1.+j*.088)+Y*.129
            s.tube(p,.0037*f,['ffab11','10e470'][j],.88,.77)
        s.deploy('clover',V([[0.,.132+.031*sin(4*t),.151]]),.212*f,1,.015,-.124+.231*sin(6*t),V([[.044,1.,.163]]))
    def sugar(self,t):
        s=self.s
        self.fly(t,'crumb',431,.021,1.62,1.19,1.08,'sphere',1,.01,1.3)
        self.fly(t,'mint',57,.044,1.947,1.29,.89)
        self.fly(t,'cookie',16,.06,1.845,1.47,.95,'fountain')
        f=wave(t,.011,.194,.531,1.38)
        if f<=0:return
        u=np.linspace(0,1,139)
        for j in range(8):
            ang=j*tau/8+3.71*u+2.39*t
            r=(.041+.436*u)*(.62+.38*f)
            y=np.sin(ang)*r+.085
            p=vector(r*np.cos(ang),y,.095*np.cos(j*2+u*4.)-.1)
            radius=f*(.0091+.024*np.sin(np.pi*u)**.78)*smooth(u,1,.8)
            s.tube(p,radius,'fff3d6' if j%2==0 else 'ea0a1d',.063,.189,12)
            s.tube(p+Z*.023*f,.00251*f*np.sin(pi*u),'ef1e3f' if j%2==0 else 'fff5e1',.22,.32)
        s.deploy('mint',V([[0.,.09,.212]]),.158*f,1,.019,.45*sin(4*t),V([[0,1.,.31*sin(t*4)]]))
    def turkey(self,t):
        s=self.s
        self.fly(t,'drum',23,.059,1.795,1.48,1.25,'fountain')
        self.fly(t,'feather',91,.068,1.892,1.66,.82,'wing',1,.083)
        self.fly(t,'orb',109,.017,1.74,1.13,.952,'sphere',rgb('ce1816'),.087)
        f=wave(t,.073,.347,.705,1.546)
        if f<=0:return
        for j in [-1,1]:
            u=np.linspace(0,1,141)
            q=vector(j*(.036+.518*u),.035+.247*u**1.6+.079*np.sin(u*4.8),.122*np.sin(4*u+j*.38)-.126)
            q=q*f+Y*(.097-.326*(t-.648)**2)
            s.tube(q,.004*f,'5d1f0c',.02,.19,11,width=.038*f*(1-u**3),twist=.52+j*1.51*u,edge=True)
            k=np.arange(12,132,13)
            v=vector(j*(.18+u[k]),.942-.653*u[k]+.167*sin(8*t),.19*np.sin(u[k]*4))
            s.deploy('feather',q[k]+norm(v)*.086*f,.117*f*(1+.49*u[k]),vector(1.,.57+.43*u[k],.26+.61*u[k]),.046,.31*j+u[k],v)
            s.deploy('orb',q[k[::3]]-.035*Y,.025*f,rgb('e4061f'),.071)
        s.deploy('buckle',V([[0,.124-.326*(t-.648)**2,.128]]),.149*f,1,.081,.23*sin(8*t),V([[.13,1.,.32*sin(7*t)]]))
        s.deploy('star',V([[0,.124-.326*(t-.648)**2,.171]]),.059*f,rgb('fff293'),.58,t*4.)
    def draw(self,t,eye,vp):
        self.s.begin(t,eye,vp,path(t),1.17*bell(t,.051,.125))
        self.dust(t)
        self.tail(t)
        if t>0:
            self.sparks(t)
            self.halo(t)
            self.rays(t)
            [self.coins,self.clock,self.coal,self.sugar,self.turkey][self.i](t)
        self.s.end()

class Shot(Stage):
    def assets(self,c,num):
        self.prop=Pieces(c,num-1)
        self.shop=Foundry(c,'')
        self.fx=Blast(self.shop,num-1)
        self.last_time=None
    def draw(self,t,angle=None,view=None):
        if angle is not None:
            a=angle
            y=.145+.139*sin(a*1.86)
            center=V([0,.098,0.])
            view=look(center+V([sin(a)*cos(y),sin(y),cos(a)*cos(y)])*2.28,center,1.37)
        eye,vp=view or cine(t)
        self.prop.draw_prop(t,self.ms,eye,vp)
        self.c.enable_only(gl.DEPTH_TEST)
        if self.last_time==t:self.shop.replay(eye,vp)
        else:
            self.fx.draw(t,eye,vp)
            self.last_time=t
        return self.resolve(t+2,eye,vp,1.035+.314*bell(t,.046,.052)-.046*bell(t,.14,.092))

def tests():
    contact=Image.new('RGB',(4*392,5*220))
    for n in range(1,6):
        scene=Shot(540,4,n)
        for i,t in enumerate([-.93,-.345,.023,.147,.324,.531,.905,1.32,1.86]):
            im=scene.still(t)
            im.save(TD/f'test{n}-{i}.jpg',quality=95)
            if i in (0,1,4,5):contact.paste(im.resize((392,220),Image.Resampling.LANCZOS),([0,1,4,5].index(i)*392,(n-1)*220))
        print(n,scene.c.error,flush=True)
        scene.c.release()
    contact.save(TD/'pilot.jpg',quality=95)
if __name__=='__main__':tests()

