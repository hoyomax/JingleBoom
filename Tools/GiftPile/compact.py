"""Keep the Bullet motion. Close false gaps from convex hulls with mesh support maps."""
from pile import *
import moderngl as gl
from PIL import Image
def profile(k):
    T,sizes,soft,mass=motion(k)
    R=rot(T[:,:,3:])
    # Lower layers carry the weight of the pile. Compress the axes aligned with
    # the floor normal, with secondary restitution after the three body impacts.
    load=np.clip((.49-T[:,:,1])/.41,.12,1)
    j=np.arange(96)
    impact=np.zeros(96)
    for at,strength in [(17,1),(25,.48),(32,.25),(38,.12)]:
        dt=j-at
        impact+=strength*np.where(dt>=0,np.cos(dt*1.03)*np.exp(-np.maximum(dt,0)*.48),0)
    strain=soft[None,:]*(load*.037+impact[:,None]*(.087+.049*load))
    strain=np.clip(strain,-.009,.158)
    align=R[:,:,1,:]**2
    squeeze=1-strain[:,:,None]*(align*.92+.08)
    # Keep the original orientation and horizontal inertia from Bullet.
    return np.concatenate([T,sizes[None,:,None]*squeeze],axis=2)

class Maps:
    def __init__(self,res):
        self.n=res
        c=self.c=gl.create_standalone_context(require=330)
        self.p=c.program(vertex_shader="""#version 330
        in vec3 p; out float h; uniform mat4 M;
        void main(){vec4 v=M*vec4(p,1.); h=v.y; gl_Position=vec4(2.*v.x,2.*v.z,0,1);}
        """,fragment_shader="""#version 330
        in float h;layout(location=0) out vec2 q;
        void main(){q=vec2(h,-h);}
        """)
        self.meshes=[c.vertex_array(self.p,[(c.buffer(v.astype('f').tobytes()),'3f','p')],c.buffer(f.astype('i').tobytes())) for v,f in zip(V,F)]
        self.t=c.texture((res,res),2,dtype='f4')
        self.fb=c.framebuffer([self.t])
        self.fb.use()
        c.enable_only(gl.BLEND)
        c.blend_equation=gl.MAX
        c.blend_func=(gl.ONE,gl.ONE)
    def surface(self,i,pose):
        a=np.eye(4)
        a[:3,:3]=rot(pose[3:7])*pose[7:]
        a[:3,3]=pose[:3]
        self.p['M'].write(a.T.astype('f').tobytes())
        p=V[i]@a[:3,:3].T+pose[:3]
        x=(p[:,[0,2]]+.5)*self.n
        lo=np.floor(x.min(0)).astype(int).clip(0,self.n)
        hi=np.ceil(x.max(0)).astype(int).clip(0,self.n)
        self.fb.clear(-8,-8)
        self.meshes[i].render()
        buf=self.fb.read(viewport=(*lo,*(hi-lo)),components=2,dtype='f4')
        q=np.frombuffer(buf,'f').reshape(*(hi-lo)[::-1],2)
        return q,lo[::-1],hi[::-1],p[:,1].min(),p[:,1].max()
    def solve(self,row):
        depth=np.zeros((self.n,self.n),'f')
        culprit=np.full_like(depth,-1,dtype='i')
        shift=np.zeros(18)
        parent=np.full(18,-1)
        for i in np.argsort(row[:,1]):
            p,a,b,low,high=self.surface(i,row[i])
            region=np.s_[a[0]:b[0],a[1]:b[1]]
            field=depth[region]
            owners=culprit[region]
            H=field+p[:,:,1]
            w=np.unravel_index(H.argmax(),H.shape)
            dh=H[w]
            # Adjacent bodies at similar heights can overlap in an orthographic
            # projection without touching. Preserve their lateral separation.
            if dh>.012:
                mask=np.unique(owners[H>.012])
                H[np.isin(owners,mask)]=-8.
                w=np.unravel_index(H.argmax(),H.shape)
                dh=H[w]
            parent[i]=owners[w] if dh>-low else -1
            fit=max(float(dh),-float(low))
            shift[i]=max(-.047,min(.011,fit))
            highmap=p[:,:,0]+shift[i]
            owners[highmap>field]=i
            np.maximum(field,highmap,out=field)
        return shift,parent
def solve(k):
    raw=profile(k)
    maps=Maps(448)
    shift=[];support=[]
    for j,row in enumerate(raw):
        a,b=maps.solve(row)
        shift.append(a)
        support.append(b)
    shift=np.array(shift)
    print('offset mm',np.round(shift[[0,17,95]]*1000,1),flush=True)
    print('parent',support[95])
    print('maxjump',np.abs(np.diff(shift,axis=0)).max()*1000)
    for _ in range(3):
        shift[1:-1]=shift[1:-1]*.5+(shift[:-2]+shift[2:])*.25
    physical=motion(k)[0]
    low=np.stack([(v*raw[:,i,None,7:]*rot(raw[:,i,3:7])[:,None,1,:]).sum(-1).min(1) for i,v in enumerate(V)],axis=1)
    # Objects that have really left their supports during the bounce retain flight.
    air=np.maximum(0,(physical[:,:,1]-physical[15,:,1])*.56)
    air[0:18]=0
    air[34:]=0
    shift+=air*np.clip(-shift/.018,0,1)
    raw[:,:,1]=np.maximum(raw[:,:,1]+shift,-low)
    # Fade submillimetre solver chatter into one stable late pose.
    for j in range(74,96):
        v=(j-74)/21.
        raw[j]=(1-v)*raw[j]+v*raw[95]
    raw[:,:,3:7]/=np.linalg.norm(raw[:,:,3:7],axis=2,keepdims=True)
    sky=np.max(np.stack([(v*raw[:,i,None,7:]*rot(raw[:,i,3:7])[:,None,1,:]).sum(-1).max(1)+raw[:,i,1] for i,v in enumerate(V)],axis=1),axis=1)
    print('height',sky[[0,17,25,95]],'shelf',1.116-sky[:18].max(),'peak dynamic step',np.linalg.norm(np.diff(raw[:,:,:3],axis=0),axis=2).max())
    shelf=float(np.floor((1.115-sky[:18].max())*1000)/1000)
    raw[:,:,1]+=shelf
    np.savez(OUT/f'pile{k}.npz',frames=raw,shift=shift,parent=support,shelf=shelf)
if __name__=='__main__':
    for k in sys.argv[1:]:solve(int(k))

