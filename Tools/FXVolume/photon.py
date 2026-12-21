"""All surface and particle geometry is in the same world and depth buffer."""
from jewels import *
VERT="""#version 430
uniform mat4 vp;
in vec3 pos,nrm,albedo;
in float metal,em;
in vec3 center,bx,by,bz,tint;
in float light;
out vec3 world,n,color;
out float metallic,emit;
void main(){
 mat3 M=mat3(bx,by,bz);
 world=M*pos+center;
 n=normalize(M*(nrm/max(vec3(1.e-14),vec3(dot(bx,bx),dot(by,by),dot(bz,bz)))));
 color=tint*albedo;
 metallic=metal;
 emit=light+em;
 gl_Position=vp*vec4(world,1.);
}
"""
FRAG="""#version 430
in vec3 world,n,color;
in float metallic,emit;
uniform vec3 eye,focus,flare;
uniform float flash,t;
out vec4 o;
float sqr(float v){return v*v;}
vec3 lamp(vec3 N,vec3 V,vec3 L,vec3 tint){
 float d=dot(N,L);
 vec3 H=normalize(V+L);
 float a=clamp(dot(H,N),0.,1.);
 return tint*(color*(.39+.61*d)*(.99-.46*metallic)+
 (pow(a,49.)*.23+pow(a,185.)*2.)*mix(vec3(.8),.56+.44*color,metallic));
}
void main(){
 vec3 v=normalize(eye-world);
 vec3 N=normalize(n);
 if(dot(N,v)<0.)N=-N;
 vec3 r=reflect(-v,N);
 float stripe=exp(-abs(dot(r,normalize(vec3(.28,1.,.28)))-.33)*13.);
 vec3 sky=vec3(.15,.16,.47)+vec3(.52,.62,.91)*max(r.y,0.)+.88*stripe;
 float rim=pow(1.-abs(dot(N,v)),3.);
 vec3 a=lamp(N,v,normalize(vec3(-.52,.72,.69)),vec3(.89,.71,.47));
 a+=lamp(N,v,normalize(vec3(.31,.6,-.89)),vec3(.44,.67,1.12));
 a+=lamp(N,v,normalize(vec3(.79,-.34,.61)),vec3(.76,.24,.086));
 vec3 j=flare-world;
 a+=lamp(N,v,normalize(j),vec3(1.,.64,.25)*(.004+flash*.022)/(.018+dot(j,j)));
 a+=sky*(.42*rim+metallic*color*(.45+2.32*stripe));
 a+=color*(.16+emit);
 // Gentle focal falloff only for grains close to lens. No flat impostors.
 float dof=smoothstep(.5,1.62,abs(length(world-eye)-length(eye-focus)));
 float top=max(a.r,max(a.g,a.b));
 a=a*inversesqrt(max(.78,top*.7))*1.04;
 a=pow(max(a,vec3(0.)),vec3(.45455));
 a+=color*emit*.24; if(metallic<.5) a*=.90;
 o=vec4(a*mix(1.,.58,dof),1.);
}
"""
class Mesh:
    def __init__(self,shop,data,cap=1,stream=False):
        ctx=shop.c
        self.c=ctx
        self.shop=shop
        self.pg=shop.pg
        self.vbo=ctx.buffer(reserve=11*4*data,dynamic=True) if stream else ctx.buffer(np.ascontiguousarray(data,'f'))
        self.instance=ctx.buffer(reserve=cap*64,dynamic=True)
        self.va=ctx.vertex_array(self.pg,[(self.vbo,'3f 3f 3f 1f 1f','pos','nrm','albedo','metal','em'),
                (self.instance,'3f 3f 3f 3f 3f 1f /i','center','bx','by','bz','tint','light')])
        self.count=0 if stream else len(data)
    def draw(self,arr):
        if len(arr):
            if len(arr)*64>self.instance.size:self.instance.orphan(len(arr)*96)
            self.instance.write(np.ascontiguousarray(arr,'f'))
            self.va.render(vertices=self.count,instances=len(arr))
            if self.shop.recording:self.shop.frozen.append((self,len(arr)))
    def one(self,M,col=(1,1,1),power=0):
        self.draw(np.r_[M[:3,3],M[:3,:3].T.ravel(),col,power][None])
    def dynamic(self,data):
        self.count=len(data)
        if self.count:
            if self.count*44>self.vbo.size:self.vbo.orphan(self.count*66)
            self.vbo.write(np.ascontiguousarray(data,'f'))
            self.one(mat())

def icosa():
    t=(1+5**.5)*.5
    vv=norm(V([[0,x,y*t] for x in [-1.,1.] for y in [-1,1]]))
    v=np.vstack([np.roll(vv,i,axis=1) for i in range(3)])
    from itertools import combinations
    tris=V([p for p in combinations(v,3) if max(np.linalg.norm(a-b) for a,b in combinations(p,2))<1.2])
    return vtx(tris,'ffffff',.85,.01,tris.reshape(-1,3))

def icosphere():
    v=icosa()[:,:3].reshape(-1,3,3)
    a,b,c=v.transpose(1,0,2)
    ab,bc,ca=norm(a+b),norm(b+c),norm(c+a)
    t=np.vstack([np.stack(k,axis=1) for k in [(a,ab,ca),(b,bc,ab),(c,ca,bc),(ab,bc,ca)]])
    return vtx(t,'ffffff',.68,.03,t.reshape(-1,3))

class Foundry:
    def __init__(self,c,phrase):
        surface=FRAG
        if not phrase:
            surface=surface.replace('a=a*inversesqrt(max(.78,top*.7))*1.04;', 'a=a*inversesqrt(max(1.38,top*1.45))*.91;').replace('a+=color*emit*.24;', 'a+=color*emit*.202;')
        self.c=c; self.pg=c.program(vertex_shader=VERT,fragment_shader=surface)
        self.recording=False
        self.geo={k:Mesh(self,g,n) for k,g,n in [
            ('star',gem(5,.47),4000),('glint',gem(4,.263),4000),('snow',crystal(),120),
            ('dust',diamond(),230000),('bead',icosa(),4500),('orb',icosphere(),680)]}
        self.stream=Mesh(self,820000,stream=True)
        self.words=[Mesh(self,v) for v in title_geometry('STXINWEI.TTF',phrase)]
    def begin(self,t,eye,vp,anchor,flash):
        matrix(self.pg['vp'],vp)
        self.pg['eye'].value=tuple(eye)
        self.pg['focus'].value=tuple(anchor)
        self.pg['flare'].value=tuple(anchor+[0,-.05,.109])
        self.pg['flash'].value=float(flash)
        self.frozen=[]
        self.recording=True
        self.queue={k:[] for k in self.geo}
        self.strips=[]
    def deploy(self,kind,pts,r,col,lum=0,angle=0,axis=None,stretch=1,flatten=1):
        n=len(pts)
        a=np.empty((n,16),'f')
        a[:,:3]=pts
        if axis is None:axis=np.broadcast_to([0.,1.,0.],(n,3))
        v=norm(axis)
        w=norm(np.cross(v,[.00001,.00001,1.]))
        u=np.cross(w,v)
        co=np.cos(angle).reshape(-1,1);si=np.sin(angle).reshape(-1,1)
        a[:,3:6]=(co*w+si*u)*np.reshape(r,(-1,1))
        a[:,6:9]=v*np.reshape(r*stretch,(-1,1))
        a[:,9:12]=(co*u-si*w)*np.reshape(r*flatten,(-1,1))
        a[:,12:15]=col;a[:,15]=lum
        keep=(np.broadcast_to(r,(n,))>1.e-5)
        if keep.any():self.queue[kind].append(a[keep])
    def tube(self,p,r,col,light=.02,metal=.68,steps=7,width=None,twist=0,edge=False):
        if len(p)<3 or np.max(r)<.000035:return
        v=norm(np.gradient(p,axis=0))
        # Rotation-minimizing strand frames from consecutive bisectors.
        u=norm(np.cross(v,[0,0,1]))
        w=norm(np.cross(v,u))
        a=np.reshape(twist,(-1,1))
        X=u*np.cos(a)+w*np.sin(a);Z=w*np.cos(a)-u*np.sin(a)
        if width is None:width=r
        r=np.broadcast_to(r,(len(p),))
        width=np.broadcast_to(width,(len(p),))
        if edge:
            for sign in [-1,1]:self.tube(p+X*width[:,None]*sign,r*.71,'ffc247',.63,.89,6)
        ang=np.linspace(0,tau,steps+1)[None,:,None]
        A=X[:,None]*np.cos(ang);B=Z[:,None]*np.sin(ang)
        positions=p[:,None]+A*width[:,None,None]+B*r[:,None,None]
        normals=norm(A*r[:,None,None]+B*width[:,None,None])
        a=np.empty((*positions.shape[:2],11),'f')
        a[:,:,:3]=positions;a[:,:,3:6]=normals
        a[:,:,6:9]=rgb(col);a[:,:,9]=metal;a[:,:,10]=np.reshape(light,(-1,1))
        self.strips.append(np.stack((a[:-1,:-1],a[1:,:-1],a[1:,1:],a[:-1,:-1],a[1:,1:],a[:-1,1:]),axis=2).reshape(-1,11))
    def end(self):
        if self.strips:self.stream.dynamic(np.vstack(self.strips))
        for name,q in self.queue.items():
            if q:self.geo[name].draw(np.vstack(q))
        self.recording=False
    def replay(self,eye,vp):
        matrix(self.pg['vp'],vp)
        self.pg['eye'].value=tuple(eye)
        for mesh,count in self.frozen:mesh.va.render(vertices=mesh.count,instances=count)
