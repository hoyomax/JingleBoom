"""Individual art directions for the twelve numbered events. Geometry and SI units only."""
from solstice import *
from shapely import box
import solstice
wishes='圣诞快乐 岁岁平安 一路顺风 甜甜蜜蜜 好事成双 好运升温 喜乐常伴 惊喜连连 平安喜乐 心愿成真 福气满满 红红火火'.split()
names='圣诞树 雪人 驯鹿 姜饼人 拐杖糖 冰晶温度计 铃铛贝雷 弹簧礼盒 苹果糖 圣诞球 圣诞袜 圣诞烟囱'.split()
choices='BDDBADBCBDBD'
palettes=[s.split() for s in [
 'ffba27 ffe899 db071a 09a951','5acbff e5fcff 8f8aff 3a62ec','ff6c18 ffd469 ff1b0b a51312',
 'ff9b30 fff6d1 c54509 ff3551','ff1734 fffff0 04e4a8 b70d19','0c95ff b3edff ff370e ff8e34',
 'ffc531 fff0a4 e06e07 03b979','ef13c7 ffc24b 6126ff 19bfff','fa210e ffa12a 9be435 9a0310',
 '30c7fd fbbd64 fd40ad 643de8','0de287 ffef9e ed0d26 068879','ff4406 ffc13a a51116 462887']]
motifs=['star','snow','hoof','cookie','mint','shard','note','gift','apple','planet','sock','brick']

def solid(g,z,c='ffffff',metal=.44):
    h=g.buffer(-.032,quad_segs=2)
    return np.vstack([plates(g,-z,z,c,metal),bevel(g,h,z,z+.045,c,metal),cap(h,z+.045,c,metal),cap(g,-z,c,metal,back=True)])

def object_at(geo,p=(0,0,0),scale=1,color='ffffff',rot=0):
    a=geo.copy()
    M=mat(z=rot,p=p,scale=scale)
    a[:,:3]=points(M,a[:,:3])
    a[:,3:6]=norm(a[:,3:6]@np.linalg.inv(M[:3,:3]))
    a[:,6:9]*=rgb(color)
    return a

@lru_cache(None)
def motif(shape):
    ball=icosphere()
    drop=lambda p,r,c:object_at(ball,p,r,c)
    bead=lambda x,y,r:Point(x,y).buffer(r,quad_segs=5)
    if shape=='snow':return crystal()
    if shape=='shard':return object_at(diamond(),scale=[.32,1.,.29])
    if shape=='brick':return solid(box(-.93,-.4,.93,.4),.32,'dc4c20',.13)
    if shape=='hoof':
        toe=affinity.rotate(affinity.scale(bead(.3,0,.36),.57,1.72),-16)
        return solid(union_all([toe,affinity.scale(toe,xfact=-1,origin=(0,0))]),.09)
    if shape=='cookie':
        g=union_all([bead(0,.58,.377),bead(0,-.09,.42),LineString([(-.69,.12),(0,.078),(.69,.12)]).buffer(.173,quad_segs=4),
             LineString([(-.41,-.747),(0,-.12),(.41,-.747)]).buffer(.215,quad_segs=5)])
        return np.vstack([solid(g,.12,'d67624',.17),drop([0,.105,.17],.11,'ff1539'),drop([0,-.174,.17],.105,'06c549'),
          *[drop([x,.644,.191],.058,'411411') for x in [-.119,.119]],
          object_at(solid(LineString([(-.167,.5),(-.028,.432),(.078,.439),(.155,.503)]).buffer(.048,quad_segs=2),.028),[0,0,.193])])
    if shape=='note':
        g=union_all([affinity.rotate(affinity.scale(bead(-.23,-.53,.4),1.1,.78),25),box(.038,-.56,.19,.932),
             Polygon([(.09,.93),(.63,.55),(.60,.22),(.1,.577)])])
        return solid(g,.105)
    if shape=='gift':
        return np.vstack([solid(box(-.72,-.672,.72,.6),.64,'d80875'),solid(box(-.778,.36,.778,.644),.704,'fc4997'),
             solid(box(-.133,-.68,.133,.65),.72,'ffdf52'),object_at(solid(box(-.735,-.68,.735,.636),.127,'ffcd28')),
             *[object_at(ball,[j*.24,.794,0],[.342,.144,.108],'ffcc33',j*.48) for j in [-1,1]]])
    if shape=='sock':
        g=LineString([(0,.654),(0,-.472),(-.614,-.58)]).buffer(.34,quad_segs=5)
        return np.vstack([solid(g,.138,'ef1231',.23),solid(box(-.449,.469,.449,.91),.184,'ffffdf',.14),drop([-.65,-.583,0],[.314,.346,.202],'ffeed3')])
    if shape=='apple':
        return np.vstack([*[object_at(ball,[k*.251,-.148,0],[.594,.709,.679],'f21816',k*-.184) for k in [-1,1]],
          drop([0,.636,0],[.054,.307,.045],'642617'),object_at(ball,[.244,.789,0],[.376,.153,.115],'7aea15',.46)])
    if shape=='mint':
        items=[solid(bead(0,0,.93),.15,'ff112a')]
        for i in range(7):
            u=np.linspace(.025,.931,12)
            a=i*tau/7+.96*u
            q=np.c_[u*np.sin(a),u*np.cos(a)]
            q2=np.c_[u*np.sin(a+.41),u*np.cos(a+.41)]
            items.append(object_at(solid(Polygon(np.vstack([q,q2[::-1]])),.015,'fff5d7'),[0,0,.193]))
        return np.vstack(items)
    if shape=='planet':
        return np.vstack([drop([0,0,0],[.874,.874,.874],'5443ae'),drop([0,.912,0],[.251,.195,.251],'ffcb34'),
          *[drop([.872*sin(a),0,.872*cos(a)],.109,'ffd969') for a in np.arange(15)*tau/15]])
    return gem()

class Festival(Spells):
    def __init__(self,shop,num):
        super().__init__(shop)
        self.id=num
        self.hex=palettes[num-1]
        self.C=V([rgb(i) for i in self.hex])
        self.kind=motifs[num-1]
        self.col=self.C[(self.seed[9]*4).astype(int)]
        self.shop.geo['mark']=Mesh(shop,motif(self.kind),520)
        self.shop.geo['brick']=Mesh(shop,motif('brick'),1200)
        self.shop.geo['flake']=Mesh(shop,motif('shard'),9400)
        self.shop.geo['sweet']=Mesh(shop,motif('mint'),90)
        # Tint the solid title recesses and bevels while keeping a bright porcelain face.
        for m in shop.words:
            v=np.frombuffer(m.vbo.read(),dtype='f').copy().reshape(-1,11)
            face=v[:,8]>.4
            edge=(v[:,6]>.23)&(v[:,8]<.07)
            gold=edge&(v[:,7]>.11)
            v[edge,6:9]=self.C[2]*.24
            v[gold,6:9]=self.C[0]*.69
            v[face,6:9]=.57+.31*self.C[1]
            v[:,10]*=.19
            m.vbo.write(v)
    def palette(self):
        for name,c in zip(('gold','warm','cream','ruby','mint','fir'),[self.C[0],self.C[1],self.C[1],self.C[2],self.C[3],self.C[3]]):
            setattr(solstice,name,c)
    def charge(self,t,H):
        i=self.id
        if i==1:return super().charge(t,H)
        f=wave(t,-.1,1.19,1.38,1.77)
        if f<=.002:return
        s=self.shop
        n=[3,2,4,3,2,5,5,2,4,3,3,2][i-1]
        for j in range(n):
            u=np.linspace(0.,1.,145)
            phi=t*(3+i*.33)+j*tau/n+1.9*t*t-(3.94 if i in [2,5,9,10] else 2.36)*u
            r=.159+.064*(1-f)+.026*np.sin(phi*(i%3+1)+t*2)
            h=.114+.094*np.sin(phi*(1+i%2)+j+.4*t)+.031*u
            if i in (4,7,11):h=.024+j*.049+.063*(1-f)+.027*np.cos(t*5+u*4)
            if i in (3,6,12):h=.204-.198*u+.047*np.sin(phi*2+j)
            p=points(H,vector(r*np.cos(phi),h,r*np.sin(phi)))
            s.tube(p,.00168*(1-u)*f,self.hex[j%4],1.1)
            s.deploy('mark',p[:1],.021*f,1 if i in [4,5,8,9,10,11,12] else self.C[j%2],.23,np.sin(phi[:1]),V([[.21*sin(t*4),1.,.3*cos(j)]]))
            a,b,c,d,g=self.seed[:5,j*1500:j*1500+1500]
            k=(a*144).astype(int)
            q=p[k]+self.normal[j*1500:j*1500+1500]*col(.003+.023*b**3)
            s.deploy('dust',q,(.00046+.0018*c**7)*f,self.col[:len(k)],.68+1.73*g**4,t*2+a,np.gradient(p,axis=0)[k],1.64)
    def ribbons(self,t):
        i=self.id
        if i==1:return super().ribbons(t)
        if t<1.316 or t>3.1:return
        lo,hi=max(1.402,t-1.24),min(t,2.777)
        if hi-lo<.025:return
        s=self.shop
        u=np.linspace(lo,hi,296)
        age=t-u
        g=wave(t,1.313,1.54,2.597,3.027)
        tap=g*smooth(u,lo,lo+.147)*smooth(age,.004,.058)
        if i in [4,5,6,9,10]:tap*=.36+.64*smooth(age,1.05,.09)
        p=track(u)
        T=norm(track(u+.002)-track(u-.002));v=norm(np.cross(T,Z));w=norm(np.cross(T,v))
        p=p+col(.051*age*np.sin(u*7+t+i))*w-col(.105*age*age)*Y
        # Lead, coil rate, radius and drift are specific to the spell.
        rate=[0,5,14,28,23,9,7,12,15,8,31,11][i-1]
        arc=(u-1.318)*rate-t*(1.8+i%3)
        width=[0,.122,.052,.072,.045,.046,.076,.098,.061,.131,.053,.119][i-1]
        C=self.C
        p-=col((.077 if i==2 else .16)*(1.-smooth(age,.0,.259)))*(X*.94+Z*.74-Y*.02)
        if i==2:
            # Curl back upwards at the far end to form an ice wave.
            p+=col(.122*np.sin(age*6.17))*v+col(.173*np.sin(age*5.68))*w
            p+=col(smooth(age,.42,.96))*(.274*Y+.07*X)
        elif i==3:p+=col(.036*np.abs(np.sin(arc)))*Y
        elif i==4:p+=col(.024*np.cos(arc))*v
        elif i==7:p+=col(.114*np.cos(arc))*v+col(.08*np.sin(arc))*w
        elif i==9:
            p+=col(.112*np.sin(u*5.31)*age)*Y+col(smooth(age,.49,1.01))*(.31*X+.096*Y-.233*Z)
        elif i==10:p+=col(.074*np.sin(arc))*Y
        elif i==11:p+=col(.054*np.sin(arc))*Z
        elif i==12:
            p+=col(.083*np.sin(arc))*v+col(.131*np.cos(arc))*w
            width=.036
        if i in (2,4,9,12):
            T=norm(np.gradient(p,axis=0));v=norm(np.cross(T,Z));w=norm(np.cross(T,v))
        # The youngest portion of the wake stays inside the moving hat,
        # then peels away. Strong lateral motion must never disconnect the tip.
        foot=track(u)-.062*Z-.017*X
        fix=col(smooth(age,.182,.0))
        p=p*(1.-fix)+foot*fix
        width=width*(1.-fix[:,0]*.87)
        lines=[]
        for j in range([0,6,6,3,4,5,5,6,5,3,6,3][i-1]):
            az=arc+j*[0,.72,1.22,2.09,pi/2,1.25,.22,1.042,1.21,2.094,1.047,2.09][i-1]
            rad=width*(.79+.22*np.sin(4.4*u+1.36*t))*(.48+.52*smooth(age,0,.24))
            q=p+(v*col(np.sin(az))+w*col(np.cos(az)))*col(rad)
            if i==2:
                q+=col(.026*np.sin(u*18+4*t+j))*Y
                s.tube(q,.0011*tap,['2196fb','6dbaff','7980de','3273d6','39a4fa','b6b5fc'][j],.127,.53,8,width=tap*(.0026+.009*np.cos(az)**4),twist=u*3+j)
            if i==3:
                q=q[::5]+self.normal[j*80:j*80+len(q[::5])]*.009
                s.tube(q,tap[::5]*.00117,self.hex[j%3],1.82)
                for k in [13,29,42]:
                    pp=np.linspace(0,1,13)
                    branch=q[k]+col(pp)*(.121*Y-.129*T[5*k]+(j-2.5)*.06*Z)+.008*self.normal[j*73:j*73+13]
                    s.tube(branch,tap[k*5]*(1-pp)*.00148,'ffb430',1.62)
                q=np.repeat(q,5,axis=0)[:len(u)]
            if i==4:
                s.tube(q,tap*(.009 if j==0 else .0045),['fff1d6','d76514','ffe4ba'][j],.031,.19,10)
            if i==5:
                q=p+(v*col(np.sin(az))+w*col(np.cos(az)))*col(rad*.63)
                s.tube(q,tap*.018,['e80321','fff8de'][j%2],.059,.34,12)
            if i==6:
                if j==0:q=p
                s.tube(q,tap*(.006 if j==0 else .0012),'ff2107' if not j else self.hex[j%2],1.24 if not j else .26)
                if j in (1,3):
                    k=np.arange(j,296,5)
                    s.deploy('flake',q[k],tap[k]*.017,C[j%2],.204,az[k],T[k]+.46*w[k],3.72)
            if i==7:
                q=p+(v*col(np.sin(.73*arc))+w*col(np.cos(.73*arc)))*col((j-2)*.024*(1.-fix[:,0]*.88))
                s.tube(q,tap*.00178,'ffb134',.69)
                if j==2:
                    for k in [56,137,219]:
                        ar=np.linspace(0,tau,76)
                        for r in [.087,.114]:
                            s.tube(p[k]+r*(col(np.sin(ar))*v[k]+col(np.cos(ar))*w[k]),.00123*tap[k],'ffc041',.62)
            if i==8:
                s.tube(q,tap*.00155,self.hex[j%4],.104,.52,9,width=tap*.012,twist=1.8*az,edge=j%3==0)
            if i==9:
                r=tap*(.002+.009*np.sin(17*u+j+t)**4)
                s.tube(q,r,['fa2409','ff9c1b','ff7140','ffd075','b50000'][j],.39,.76,10)
            if i==10:
                s.tube(q,tap*.00156,self.hex[j],.83)
                for k in np.arange(33+j*15,274,72):
                    ar=np.linspace(0,tau,67)
                    s.tube(q[k]+.065*(col(np.sin(ar))*v[k]+col(np.cos(ar))*w[k]),.00089*tap[k],self.hex[(j+1)%4],1.21)
            if i==11:
                for k in range(3):
                    a=az*3+k*tau/3
                    s.tube(q+.0051*(col(np.sin(a))*v+col(np.cos(a))*w),.00313*tap,['16754a','c40729','009468'][j%3],.061,.28,6)
            if i==12:s.tube(q,tap*.0056,self.hex[j],1.24,.36)
            lines.append(q)
        if i!=1:
            # Thin incandescent wires drawn into the wake. Their near and far
            # ends are embedded along the whole curve, with oscillating light.
            for j in range(7):
                ang=u*(10+.44*j)+j*2.67-t*4.68
                rad=(.018+.063*np.cos(4*u-j)**4)*tap
                q=lines[j%len(lines)]+col(rad)*(col(np.sin(ang))*w+col(np.cos(ang))*v)
                c={2:'87c9ff',3:'ffa80c',6:'ff6316',9:'ffad19',10:'99deff',11:'18ffb1',12:'ff7317'}.get(i,self.hex[1 if j%2 else 0])
                s.tube(q,tap*(.00032+.0007*np.cos(9*u-j+t)**4),c,.76+1.18*np.cos(18*u+t+j)**6,.74,5)
        n=56800
        a,b,c,d,e,f,h,k,l,m=self.seed[:10,:n]
        # Material advection along the moving curves and turbulent wake.
        born=1.402+a*1.375
        trail_key=np.clip((born-lo)/(hi-lo)*295.,0.,295.)
        ix=trail_key.astype(int)
        frac=col(trail_key-ix)
        nxt=np.minimum(295,ix+1)
        ix2=(len(lines)*b).astype(int)
        t0=np.maximum(t-born,0.)
        speed=1.-np.exp(-3.51*t0)
        force=self.normal[:n]*col(.008+.065*e**3+.029*speed)
        vel=T[ix]*col(.18*(d-.5)+.11)+.22*force
        drift=force+col(speed)*vel-col(.055*t0**2)*Y
        lines=V(lines)
        pts=lines[ix2,ix]*(1.-frac)+lines[ix2,nxt]*frac+drift
        intensity=tap[ix]*(1.-smooth(t0,.43+.39*h,1.37))
        fac=(.00052+.00128*c**6)*intensity
        colors=self.col[:n]
        if i==2:colors=colors*.6
        if i==3:fac*=.68
        if i==5:colors=np.where(col(h>.52),rgb('0eed82'),colors)
        if i==9:colors=np.where(col(h>.45),rgb('ffb025'),colors)
        if i==10:
            colors=np.where(col(h>.53),rgb('71e8ff'),colors)
            fac*=1.31
            arcpos=np.arange(10,n,390)
            s.deploy('star',pts[arcpos],fac[arcpos]*5.4,C[1],1.43,t+b[arcpos],self.normal[arcpos])
        if i==12:
            colors=np.where(col(h>.4),rgb('ff8b0a'),colors)
            fac*=1.4
        if i in (3,6,12):vel+=T[ix]*col(1.+3*c)
        if i==2:
            s.deploy('flake',pts[::26],fac[::26]*6,C[1],.62,arc[ix[::26]],self.normal[:n:26],1.52)
        if i==12:
            # Deep violet ash, lit embers and an orange core of turbulent jets.
            u0=col(.076+.068*k)
            ash=pts+u0*self.normal[16000:16000+n]+.035*Y-.069*Z
            s.deploy('dust',ash,intensity*(.00092+.00288*l**3),rgb('65359f'),.055,t+d,self.normal[:n],1.7)
            s.deploy('flake',pts[::61],fac[::61]*4.5,rgb('ff8327'),1.77,arc[ix[::61]],vel[::61],2.7)
        if i==9:
            s.deploy('orb',pts[::88],fac[::88]*8.44,C[0],.1,t+d[::88],vel[::88],1.64)
        self.dust(pts,vel,fac,.35+2.4*k**6,colors,t)
        ix1=np.arange(27,n,478)
        size=fac[ix1]*(4+6*b[ix1])
        s.deploy('glint',pts[ix1],size,colors[ix1],2.15,t*2+b[ix1],self.normal[ix1],1.69)
        if i==8:
            ix1=np.arange(0,n,117)
            s.deploy('bead',pts[ix1],fac[ix1]*4.91,colors[ix1],.17,arc[ix[ix1]],vel[ix1],1.98,.22)
        # Independently spinning, closed thematic objects.
        idx=np.arange(18,289,[14,31,32,34,35,34,24,38,35,38,29,26][i-1])
        z=arc[idx]
        q=p[idx]+col(.106*np.cos(z))*v[idx]+col(.128*np.sin(z))*w[idx]
        if i==3:q=p[idx]+col(.051*(-1.)**np.arange(len(idx)))*w[idx]
        ht=[0,.039,.028,.038,.042,.032,.042,.035,.03,.038,.035,.031][i-1]
        if i==2:
            center=track(hi)+.128*Y-.224*X-.066*Z
            s.deploy('mark',center[None],g*.071,C[0],.195,.57*sin(t*5.),V([[.42*sin(5*t),1.,.16]]))
        if i==10:ht=ht*(.67+.44*np.sin(z)**4)
        if i==12:q-=.076*Z
        s.deploy('mark',q,ht*tap[idx],C[1] if i in [2,3,6,7] else [1,1,1],.19 if i!=7 else .74,
           .728*np.cos(z+t),vector(.41*np.cos(z),1,.53*np.sin(z+t)),1.3 if i==6 else 1.)
    def burst(self,t):
        if self.id==1:return super().burst(t)
        i=self.id
        s=self.shop
        dt=t-hit
        if not -.04<dt<2.63:return
        origin=V([.5,.082,-.016])
        n=33600
        a,b,c,d,e,g,h,k,l,m,j=self.seed[:11,:n]
        delay=[0,.24,.12,.4,.19,.083,.28,.18,.257,.29,.343,.45][i-1]
        age=np.maximum(0,dt-delay*k**3)
        nt=[0,6,10,7,8,15,6,16,9,5,7,14][i-1]
        an=np.floor(a*nt)*tau/nt+(b-.5)*(.12+.83*c**2)
        y=np.sin(an)
        spiral=0.
        if i==2:an+=pi/6
        if i==3:y=np.abs(y)*1.21
        if i==4:y+=.45*np.sin(3*an)
        if i==5:spiral=age*4
        if i==6:y=np.sin(an)*(1.38-.46*d)
        if i==7:an+=age*2.49
        if i==8:y+=.24
        if i==9:y+=.53*np.cos(2*an)
        if i==10:spiral=age*2+.67*np.floor(d*4)
        if i==11:y=.4+np.abs(y)
        if i==12:y=.28+np.abs(y);an+=age*.99
        if i not in [3,4,6,8,9,11,12]:y=np.sin(an)
        v=vector(np.cos(an)*np.cos(spiral)+(.51-d)*np.sin(spiral),.247+.88*y,
                  np.cos(an)*np.sin(spiral)+(d-.48)*1.53*np.cos(spiral))*col(.512+2.244*e**1.21)
        u=(1-np.exp(-3.19*age))/3.19
        acc=[0,.44,1.,.92,.46,.74,.32,1.04,.97,.19,.85,.98][i-1]
        p=origin+col(u)*v-col(acc*age**2)*Y+.033*self.normal[:n]*col(smooth(age,0,.23))
        p[:,2]-=.068
        life=.51+1.54*h**2
        alpha=smooth(age,0,.038)*smooth(age/life,1.,.47)
        alpha*=1-.995*smooth(p[:,2],-.012,.093)*smooth(abs(p[:,0]-.5),.218,.107)
        size=(.00056+.00191*g**6)*alpha
        color=self.col[:n]*.79+.21*self.C[0]
        self.dust(p,v-col(2*acc*age)*Y,size,.63+2.*np.sin(9*t+17*m)**8,color,t)
        idx=np.arange(0,n,1043)
        scale=alpha[idx]*(.012+.036*j[idx]**3)
        s.deploy('mark',p[idx],scale,color[idx] if i in (2,3,6,7) else [1.,1.,1.],.24,an[idx]+age[idx]*3,
             vector(.6*np.sin(an[idx]+dt*4),1.,.4*np.cos(an[idx])))
        if i in [4,5,8,11]:
            idx=np.arange(0,n,77)
            s.deploy('bead',p[idx],alpha[idx]*.0043,color[idx],.3,dt*5+an[idx],v[idx],2.87,.158)
        if i in [2,6]:
            idx=np.arange(0,n,64)
            s.deploy('flake',p[idx],alpha[idx]*.011,color[idx],.45,an[idx],v[idx],1.53)
        if i in [3,9,12]:
            idx=np.arange(0,n,87)
            s.deploy('orb',p[idx],alpha[idx]*(.006+.014*l[idx]**2),color[idx],.36,dt*5+an[idx],v[idx],1.66)
        # Different expanding silhouettes in 3D. XY lobes and depth waves.
        u=np.linspace(0,tau,260)
        for h0 in range(3 if i not in (7,10) else 6):
            life0=dt-h0*.056
            f=wave(life0,-.001,.106,.245,.789)
            if f<=.001:continue
            r=(.147+.394*(1-exp(-5*life0)))
            r*=1.+[0,.24,.12,.16,.04,.28,.0,.07,.107,0.,.17,.21][i-1]*np.cos(u*nt+dt*(i%3)*4)
            a=dt*1.15+h0*.42
            q=vector(r*np.cos(u),r*np.sin(u)*(.77 if i!=7 else .95),.08*np.cos(u*3+h0))
            if i==3:q[:,1]=abs(q[:,1])
            if i==9:q[:,1]+=.113*np.cos(2*u)
            if i==10:q[:,1]*=.52
            if i==5:q[:,2]+=.12*np.cos(u*4+dt*6)
            if i==12:q[:,1]=abs(q[:,1])-.061
            p=points(mat(x=.87*sin(a*2),y=.54*cos(a),z=a*(.02 if i in (3,9,12) else 1.),p=origin-.103*Z),q)
            s.tube(p,.00241*f,self.hex[h0%4],.99)
            if i in [5,7,10]:
                s.deploy('bead',p[::9],.008*f,self.C[1],.51)
    def draw(self,t,eye,vp,H):
        self.palette()
        super().draw(t,eye,vp,H)
