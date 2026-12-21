"""Original ornaments, food shading, posed ginger and roasted drumsticks. All local meters after instancing."""
from throws import *
from photon import VERT
RETAKE=TD/'V2'
RETAKE.mkdir(exist_ok=True)
FOOD=VERT.replace('out vec3 world','out vec3 P;out vec3 world').replace('world=M*pos+center;', 'P=pos;world=M*pos+center;')
BAKE="""#version 430
in vec3 P,world,n,color;
in float metallic,emit;
uniform vec3 eye;
uniform float t;
out vec4 C;
float hash(vec3 p){
 p=fract(p*.11369);p+=dot(p,p.yzx+19.19);return fract((p.x+p.y)*p.z);
}
float noise(vec3 p) {
 vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 vec3 a=vec3(1,0,0),b=a.yxz,c=a.yzx;
 return mix(mix(mix(hash(i),hash(i+a),f.x),mix(hash(i+b),hash(i+a+b),f.x),f.y),
 mix(mix(hash(i+c),hash(i+a+c),f.x),mix(hash(i+b+c),hash(i+a+b+c),f.x),f.y),f.z);
}
void main(){
 vec3 N=normalize(n),V=normalize(eye-world);
 if(dot(V,N)<0.)N=-N;
 float rough=.32;
 vec3 base=color;
 float coat=.5;
 if(metallic<.06){
    float a=noise(P*52.);
    float b=noise(P*129.);
    float crust=noise(P*13.7);
    float crumb=.51*crust+.16*b+.33*a;
    N=normalize(N+vec3(a-.5,b-.5,0.)*.294);
    base=mix(vec3(.196,.023,.002),vec3(1.03,.479,.095),smoothstep(.04,.91,crumb));
    base*=.595+.405*smoothstep(.29,.86,abs(N.z));
    base*=.65+.35*smoothstep(.17,.35,b);
    coat=.18;rough=.69;
 }else if(metallic>.94){
    float a=noise(P*8.4);
    float b=noise(P*23.6);
    float c=noise(P*76.1);
    N=normalize(N+vec3(b-.5,c-.5,0.)*.172);
    base=mix(vec3(.206,.022,.006),vec3(1.,.319,.028),smoothstep(.2,.85,.49*a+.314*b+.196*c));
    base*=.836+.192*cos(P.y*4.);
    rough=.242;coat=.79;
 }else if(metallic>.38){
    coat=.77;rough=.21;
 }
 vec3 L=normalize(vec3(-.52,.843,.75)),B=normalize(vec3(.52,.6,-.81));
 float d=max(.0,dot(L,N));
 float rim=pow(1.-abs(dot(N,V)),2.41);
 float spec=pow(max(0.,dot(normalize(V+L),N)),8.+5.6/(rough*rough));
 float back=pow(max(0.,dot(B,N)),3.);
 vec3 R=reflect(-V,N);
 float shine=smoothstep(.924,.983,dot(R,normalize(vec3(.45,.8,.58))));
 float shine2=smoothstep(.925,.994,dot(R,normalize(vec3(-.79,.12,.6))));
 vec3 fill=mix(vec3(.082,.045,.15),vec3(.317,.231,.216),.5+.5*N.y);
 vec3 bounce=mix(vec3(1.,.29,.067),vec3(.37,.74,1.08),smoothstep(.09,.57,t));
 vec3 radiant=vec3(1.0,.27,.042)*max(0.,dot(N,normalize(vec3(-.7,-.7,.0))));
 vec3 c=base*(fill+vec3(.99,.819,.631)*d+.17*radiant+
     .21*max(dot(N,normalize(vec3(.68,-.2,.84))),0.)+emit);
 c+=coat*(vec3(1.,.941,.829)*(spec*1.21+.33*shine+.26*shine2));
 c+=bounce*(back*.93+.51*rim)+vec3(1.,.55,.18)*(.54*pow(rim,3.));
 c+=vec3(1.,.57,.169)*(.29+.71*pow(1.-d,2.))*exp(-pow((t-.124)*10.,2.));
 c=pow(max(c,vec3(0.)),vec3(.469));
 C=vec4(c,1.);
}
"""
class Kitchen:
    def __init__(self,c):
        self.c=c;self.pg=c.program(vertex_shader=FOOD,fragment_shader=BAKE);self.recording=False
        self.cache={}
    def use(self,t,eye,vp):
        matrix(self.pg['vp'],vp)
        self.pg['eye'].value=tuple(eye)
        self.pg['t'].value=float(t)
    def item(self,kind,M):
        if kind not in self.cache:self.cache[kind]=Mesh(self,make(kind))
        self.cache[kind].one(M)
def grid(p,ink,metal=.48,glow=.015,closed=True):
    # Rows are longitudinal. Columns are circumferential, with an exact duplicated seam.
    n=norm(np.cross(np.gradient(p,axis=0),np.gradient(p,axis=1)))
    if closed:n[:,0]=n[:,-1]=norm(n[:,0]+n[:,-1])
    def split(q):
        return np.stack([q[:-1,:-1],q[1:,:-1],q[1:,1:],q[:-1,:-1],q[1:,1:],q[:-1,1:]],2).reshape(-1,3)
    return vtx(split(p),ink,metal,glow,split(n))
def oval(x,y,z,a,b,c,ink,matl=.44,rot=0.,glow=.018):
    u=np.linspace(-pi/2+.0001,pi/2-.0001,19)[:,None]
    v=np.linspace(0,tau,33)
    q=vector(a*np.cos(v)*np.cos(u),b*np.sin(u),c*np.sin(v)*np.cos(u))
    return grid(points(mat(z=rot,p=[x,y,z]),q),ink,matl,glow)
def piping(pts,r,ink='fff9ea',matl=.23):
    p=V(pts)
    T=norm(np.gradient(p,axis=0))
    X=norm(np.cross(T,[0.,0.,1.]))
    Z0=np.cross(X,T);u=np.linspace(0,tau,12)[None,:,None]
    q=p[:,None]+np.broadcast_to(r,(len(p),))[:,None,None]*(X[:,None]*np.cos(u)+Z0[:,None]*np.sin(u))
    return grid(q,ink,matl)
def jelly(g,half,z,ink,matl,be=.018):
    h=g.buffer(-be,quad_segs=3)
    return np.vstack([plates(g,z-half,z+half,ink,matl),bevel(g,h,z+half,z+half+be,ink,matl),cap(h,z+half+be,ink,matl),cap(g,z-half,ink,matl,back=True)])
def drop(x,y,a,b):
    return affinity.scale(Point(x,y).buffer(1.,quad_segs=16),a,b)
def make(name):
    geo=[]
    def add(*a,**kwargs):geo.append(oval(*a,**kwargs))
    if name=='head':
        # Bitten edge, baked cheek, chocolate mouth well, pink tongue, two sugar teeth.
        face=drop(.0,.0,.47,.438)
        for x,y,r in [(.171,.425,.079),(.282,.362,.081),(.364,.266,.081)]:
            face=face.difference(Point(x,y).buffer(r,quad_segs=10))
        geo.append(jelly(face,.097,0,'dc7b21',.021,.041))
        a=np.linspace(0,tau,76)
        p=vector(.183*np.cos(a),-.216+.115*np.sin(a)-.026*np.sin(2*a+.8),.145)
        opening=Polygon(p[:,:2])
        geo.append(jelly(opening,.009,.141,'3a110d',.29,.009))
        geo.append(piping(p,.018,'fff0ce'))
        add(.03,-.298,.161,.088,.032,.012,'ef3b4c',.28,.107)
        for x,y in [(-.109,-.148),(-.042,-.136)]:
            geo.append(jelly(box(x-.026,y-.032,x+.026,y+.014).buffer(.006),.014,.169,'fff8e4',.32,.004))
        for k in [-1,1]:
            add(k*.297,-.115,.143,.073,.037,.012,'c2351b',.17,k*.223)
            for j in range(3):add(k*(.26+j*.035),-.093-.018*(j%2),.16,.009,.01,.005,'ffd09a',.26)
        a=np.linspace(1.89,2.98,32)
        geo.append(piping(vector(.412*np.cos(a),.39*np.sin(a),.136),.024*wave(a,1.88,2.0,2.85,3.0)))
        for j,c in enumerate(['11d8ad','ff2236','ffb705','d83d84']):
            add(-.266-.038*j,.306-.034*j,.158,.012,.035,.012,c,.51,-.47+.73*j)
    elif name=='eye':
        add(0.,-.012,-.022,.174,.174,.069,'773008',.212)
        add(0.,0.,.0,.159,.162,.095,'fff8f1',.52)
    elif name=='iris':
        add(0.,0.,0.,.086,.089,.03,'281715',.28)
        add(0.,0.,.013,.077,.081,.029,'147278',.64)
        add(.0,.0,.024,.057,.067,.031,'0a0617',.18)
        add(-.024,.035,.052,.021,.022,.009,'fffde1',.31,glow=.63)
        add(.027,-.018,.052,.009,.009,.005,'fffee5',.31,glow=.74)
    elif name=='brow':
        v=np.linspace(-1.,1.,24)
        geo.append(piping(vector(v*.123,.039*(1-v*v),.0),.031*(1.-.97*v**4),'fff7de',.23))
    elif name=='chest':
        geo.append(jelly(drop(0.,-.061,.256,.347),.092,0,'d37c23',.02,.038))
        for y,c in [(-.067,'54cbad'),(-.208,'eb1629')]:
            add(0.,y,.136,.054,.052,.042,c,.51)
        for k in [-1,1]:
            add(.084*k,.101,.184,.102,.076,.047,'b80720',.44,k*.17)
            add(.092*k,.113,.217,.069,.024,.022,'ff2534',.54,k*.18)
        add(0.,.096,.198,.055,.057,.057,'ee2229',.52)
    elif name in ('arm','leg'):
        l=.413 if name=='arm' else .477
        g=LineString([(0.,0.),(.009,l*.45),(0.,l)]).buffer(.121 if name=='arm' else .137,quad_segs=10)
        geo.append(jelly(g,.073,0,'cf6820',.01,.031))
        for k in [0,1]:
            x=np.linspace(-.113,.113,32)
            geo.append(piping(vector(x,l-.083+k*.048+.019*np.sin(44*x),.102-.027*(x/.114)**8),.016,'fff7e4' if not k else 'ec1224'))
    elif name=='roast':
        u=np.linspace(0.,1.,64)[:,None]
        v=np.linspace(0,tau,65)
        r=.554*np.sin(u*pi)**.49*(.45+u*.81)*(1.+.049*np.cos(3*v+u*5.)+.024*np.sin(5*v-u*5.))
        q=vector(r*np.cos(v)-.132*np.sin(u*pi),-.544+1.48*u,r*.91*np.sin(v))
        geo.append(grid(q,'efa948',.97))
        add(.014,-.622,0.,.118,.415,.119,'ffefd3',.15)
        for k in [-1,1]:
            add(k*.114,-.973,-.009,.165,.175,.149,'fff1ce',.15,k*.31)
        for j in range(4):
            # Thin highlights on the lacquer, with sesame.
            a=1.18+.126*j;b=.45+.28*sin(j*6.9)
            rr=.554*sin(pi*b)**.49*(.45+b*.81)*(1.+.049*cos(3*a+b*5)+.024*sin(5*a-b*5))
            add(rr*cos(a)-.132*sin(b*pi),-.544+1.48*b,.91*rr*sin(a),.018,.043,.018,'ffcf84',.15,j*.67)
        a=np.linspace(0,tau,57)
        geo.append(piping(vector(.163*np.cos(a),-.524+.014*np.cos(3*a),.163*np.sin(a)),.043,'bb0a22',.43))
        for side in [-1,1]:
            add(side*.109,-.542,.201,.126,.074,.045,'cb0b20',.44,side*.19)
        add(0.,-.549,.237,.056,.061,.045,'ffaf05',.44)
    return np.vstack(geo)
