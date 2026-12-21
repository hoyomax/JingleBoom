"""Portable skinned glTF 2.0. Four letter pivots use exactly the same curves as the master.
The procedural metal, rope and dense GPU particle system have a separate, compact PBR interpretation."""
from gilded import *
from model import rot,read_glb
import struct
PACK=GD/'Models'
PACK.mkdir(exist_ok=True)
def tube_geo(r=1.,sides=6):
    a=np.linspace(0,tau,sides+1)
    p=vector(r*np.cos(a),0.,r*np.sin(a))
    x,y=p[:-1],p[1:]
    return vtx(np.stack([x,x+Y,y+Y,x,y+Y,y],1),'ffffff')
def hoop(r=4.,w=1.14):
    a=np.linspace(0,tau,11)
    b=np.linspace(0,tau,6)
    rr=r+w*np.cos(b)
    v=vector(np.cos(a[:,None])*rr,np.sin(a[:,None])*rr,w*np.sin(b))
    return vtx(np.stack([v[:-1,:-1],v[1:,:-1],v[1:,1:],v[:-1,:-1],v[1:,1:],v[:-1,1:]],2),'ffffff')
def move(v,m):
    g=v.copy();g[:,:3]=local_to_world(m,v[:,:3])
    g[:,3:6]=norm(v[:,3:6]@np.linalg.inv(m[:3,:3]))
    return g
def cord(a,b,r):
    d=b-a
    th=np.arctan2(-d[0],d[1])
    tilt=np.arctan2(d[2],np.linalg.norm(d[:2]))
    m=mat(x=tilt,z=th,p=a,scale=[r,max(.0001,np.linalg.norm(d)),r])
    assert np.linalg.norm(m[:3,1]-d)<.001
    return m
def split(m):
    s=np.linalg.norm(m[:3,:3],axis=0)
    z=m[:3,:3]/s
    # Smooth, shortest-path quaternions including the +/- pi branch.
    a,b,c=z[0];d,e,f=z[1];g,h,i=z[2]
    q=V([[1+a-e-i,b+d,c+g,h-f],[b+d,1-a+e-i,f+h,c-g],
         [c+g,f+h,1-a-e+i,d-b],[h-f,c-g,d-b,1+a+e+i]])
    v=norm(q[np.argmax(np.diag(q))])
    assert np.max(np.abs(z-rot(v)))<1.e-5
    return m[:3,3]*.001,v,s
class Set:
    def __init__(self,n,glyph_data=None):
        self.id=n
        self.data=g=glyph_data if glyph_data is not None else np.load(HERE/'input/glyphs'/f'{n:02}.npz')
        boxes=V([g[f'box{j}'] for j in range(4)])
        self.pin=V([g[f'pin{j}'] for j in range(4)])
        self.pin-=.5*V([min(boxes[:,0])+max(boxes[:,2]),min(boxes[:,1])+max(boxes[:,3])])
        h=max(boxes[:,3])-min(boxes[:,1])
        self.offset=.052+h*.001087*.5
        self.base=mat(scale=V([1.57,1.087,1.44]),p=(0,self.offset,-.024))
        self.right=n in (3,4,7,10,12)
        self.bell=n in (1,3,6,7,9,12)
        self.seed=np.random.default_rng(1069+n).random((24,6))
        self.shapes={}
        for j in range(4):self.shapes['Gold_'+str(j)]=(0,g['g'+str(j)])
        line=tube_geo()
        for j in range(15):self.shapes['Cord_'+str(j)]=(1,line)
        for j in range(4):
            self.shapes['Tie_'+str(j)]=(1,line)
            self.shapes['Ring_'+str(j)]=(1,move(hoop(4.,1.04),mat(p=[0.,-1.,2.])))
        for j,hand in enumerate([-1,1]):
            tail=[move(line,cord(V([0.,0.,0.]),V([hand*k,-17.,2.]),1.45)) for k in [11.,21.]]
            self.shapes['Loop_'+str(j)]=(1,np.vstack([hoop(6.7,1.55),*tail]))
        if self.bell:
            self.shapes['Jingle']=(0,np.vstack([move(hoop(5.,1.39),mat(p=[0,-4.,0])),move(bell_form(),mat(x=.167,p=[0,-9.,0]))]))
        else:
            hand=1 if self.right else -1
            needles=[move(diamond(),mat(z=-hand*(1.53-.095*j),p=[hand*(23.-j*.61),-3.-j*1.52,1.],scale=[2.45,17.,1.7])) for j in range(14)]
            self.shapes['Fir']=(3,np.vstack(needles))
            self.shapes['Holly']=(1,np.vstack([move(icosa(),mat(p=p,scale=5.1)) for p in [[0,0,6.],[hand*6.,.1,8.],[hand*2.,-6.,7.]]]))
        for j in range(5):self.shapes['Glint_'+str(j)]=(2,gem(4,.229))
        for j in range(24):self.shapes['Fleck_'+str(j)]=(2,diamond())
        self.samples=V([self.data['g'+str(i%4)][int(u*len(self.data['g'+str(i%4)])),:3] for i,u in enumerate(self.seed[:,0])])
    def pose(self,t):
        local,pins,trail,pull,shake,amp=Wordmark.swing(self,max(.00001,t),mat(),None,None,True)
        amp=max(.0001,amp)
        out={f'Gold_{j}':m for j,m in enumerate(local)}
        for j,(a,b) in enumerate(zip(trail,trail[1:])):
            u=np.linspace(0.,1.,4)
            p=a+col(u)*(b-a)
            p[:,1]-=np.sin(pi*u)*(.074+.069*(1.-pull))*max(b[0]-a[0],0.)*(1.-.6*shake)
            p[:,2]+=np.sin(pi*u)*3.26
            for k in range(3):out[f'Cord_{3*j+k}']=cord(p[k],p[k+1],1.96*amp)
        for j,p in enumerate(pins):
            out[f'Tie_{j}']=cord(p,trail[j+1],1.14*amp)
            out[f'Ring_{j}']=mat(p=p,scale=amp)
        for j,p in enumerate([trail[0],trail[-1]]):out[f'Loop_{j}']=mat(p=p,scale=amp)
        tilt=-.16+.56*shake+.38*cos(7*t)*exp(-1.41*t)+.081*cos(4.7*t)
        p=trail[-1 if self.right else 0]
        if self.bell:out['Jingle']=mat(z=tilt,p=p,scale=amp)
        else:out['Fir']=out['Holly']=mat(z=(1 if self.right else -1)*(.09+.58*tilt),p=p,scale=amp)
        for j in range(4):
            t0=.697+.217*j
            u=max(bell(t,t0+.803*k,.082) for k in range(3))
            p=local_to_world(local[j],self.samples[j])+Z*8.
            out[f'Glint_{j}']=mat(z=.282*t,p=p,scale=V([11.,17.5,6.])*max(.0001,u))
        out['Glint_4']=mat(z=t*.32,p=trail[-1]+Z*9.,scale=V([14.,19.,8.])*max(.0001,wave(t,.015,.185,1.16,1.56)))
        for j,(u,a,b,c,d,e) in enumerate(self.seed):
            birth=.24+.122*(j%4)+a*1.87
            age=max(0.,t-birth)
            v=wave(age,0.,.083,.27,.645+.38*b)
            pos=local_to_world(local[j%4],self.samples[j])+Z*8.+age*V([(c-.5)*124.,(d-.426)*178.-105.*age,(e-.5)*116.])
            out[f'Fleck_{j}']=mat(y=t*3+c,z=age*7+e,p=pos,scale=max(.0001,(1.23+1.9*u)*v))
        return V([out[k] for k in self.shapes])
def material(name,col,metal,rough,emit):
    return dict(name=name,pbrMetallicRoughness=dict(baseColorFactor=[*col,1.],metallicFactor=metal,roughnessFactor=rough),emissiveFactor=emit,doubleSided=True)
class Bundle:
    def __init__(self):
        self.blob=bytearray()
        self.j=dict(asset=dict(version='2.0',generator='XmasSpace FX04'),scene=0,scenes=[dict(nodes=[0,1])],
            nodes=[],bufferViews=[],accessors=[],meshes=[],skins=[],animations=[],materials=[
            material('Burnished Gold',[1.,.59,.084],.89,.249,[.295,.119,.006]),
            material('Carmine Thread',[.82,.009,.023],.12,.48,[.127,.001,.002]),
            material('Fireflies',[1.,.86,.31],.4,.23,[1.,.789,.181]),
            material('Evergreen',[.156,.38,.014],.01,.79,[.027,.059,.001])])
    def acc(self,val,kind='f',target=None):
        v=np.ascontiguousarray(val,dtype=kind).reshape(len(val),-1)
        assert np.isfinite(v).all()
        a=dict(bufferView=len(self.j['bufferViews']),type={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4',16:'MAT4'}[v.shape[1]],count=len(v),componentType={'f':5126,'B':5121,'H':5123}[kind])
        view=dict(buffer=0,byteLength=v.nbytes,byteOffset=len(self.blob))
        if target:view.update(target=target)
        if v.shape[1] in (1,3):a.update(min=v.min(0).tolist(),max=v.max(0).tolist())
        self.blob+=v.tobytes();self.blob+=b'\0'*(-len(self.blob)%4)
        self.j['bufferViews'].append(view)
        self.j['accessors'].append(a)
        return len(self.j['accessors'])-1
    def dump(self,path):
        self.j['buffers']=[dict(byteLength=len(self.blob))]
        data=json.dumps(self.j,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
        data+=b' '*(-len(data)%4)
        path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,len(data)+len(self.blob)+28,len(data),b'JSON')+data+struct.pack('<I4s',len(self.blob),b'BIN\0')+self.blob)
def forged(doc):
    """Periodic microrelief & pigmentation, authored in local stroke units, no letter mask."""
    import io
    N=128
    rng=np.random.default_rng(202612)
    u=np.fft.fftfreq(N)
    def field(x,y):
        a=rng.normal(size=(N,N))
        h=np.fft.ifft2(np.fft.fft2(a)*np.exp(-((u[None,:]/x)**2+(u[:,None]/y)**2))).real
        return h/h.std()
    low=field(.099,.099)
    m=field(.235,.199)
    h=.78*low+.19*m+.09*field(.035,.46)
    dx=np.roll(h,-1,axis=1)-np.roll(h,1,axis=1)
    dy=np.roll(h,-1,axis=0)-np.roll(h,1,axis=0)
    relief=norm(vector(-.35*dx,-.35*dy,1.))
    gold=np.clip(.939+.049*low+.027*m,.79,1.)
    doc.j.update(samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)],images=[],textures=[])
    for k,rgb in enumerate([np.repeat(gold[:,:,None],3,axis=2),.5+.5*relief]):
        mem=io.BytesIO()
        Image.fromarray(np.uint8(rgb*255+.5)).save(mem,format="PNG")
        data=mem.getvalue()
        doc.j['images'].append(dict(bufferView=len(doc.j['bufferViews']),mimeType='image/png'))
        doc.j['textures'].append(dict(sampler=0,source=k))
        doc.j['bufferViews'].append(dict(buffer=0,byteLength=len(data),byteOffset=len(doc.blob)))
        doc.blob+=data;doc.blob+=bytes(-len(doc.blob)%4)
    mat0=doc.j['materials'][0]
    mat0['pbrMetallicRoughness']['baseColorTexture']=dict(index=0)
    mat0['normalTexture']=dict(index=1,scale=.53)
def export(num):
    src=Set(num);doc=Bundle();g=doc.j
    forged(doc)
    names=list(src.shapes)
    keys=np.linspace(0.,4.04,102)
    view=src.pose(2.22)
    poses=[src.pose(t) for t in keys]
    joints=list(range(2,2+len(names)))
    g['nodes']=[dict(name='FX04_'+str(num).zfill(2),skin=0,mesh=0),
        dict(name='Crown',translation=src.base[:3,3].tolist(),scale=np.diag(src.base)[:3].tolist(),children=joints)]
    times=doc.acc(keys)
    anim=dict(name='PullTheWish',channels=[],samplers=[])
    for j,name in enumerate(names):
        bind=split(view[j])
        samples=[split(m[j]) for m in poses]
        node=dict(name=name)
        for k,attr in enumerate(['translation','rotation','scale']):
            node[attr]=bind[k].tolist()
            curve=V([s[k] for s in samples])
            if k==1:
                for r in range(1,len(curve)):
                    if np.dot(curve[r],curve[r-1])<0:curve[r]*=-1.
            if np.max(np.abs(curve-bind[k]))<.000001:continue
            anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=j+2,path=attr)))
            anim['samplers'].append(dict(input=times,output=doc.acc(curve),interpolation='LINEAR'))
        g['nodes'].append(node)
    g['animations'].append(anim)
    bind=view.copy();bind[:,:3,3]*=.001
    # Use a neutral bind scale for hidden sparks to retain submillimetre precision.
    # Joint transforms in the default scene still apply their intended visibility.
    for j,name in enumerate(names):
        if name.startswith(('Glint_','Fleck_')):
            bind[j,:3,:3]=np.eye(3)*3.
    bind=src.base@bind
    inv=np.linalg.inv(bind)
    g['skins']=[dict(name='Tethers',skeleton=1,joints=joints,inverseBindMatrices=doc.acc(inv.transpose(0,2,1)))]
    prim=[]
    tris=0
    for material_id in range(4):
        chunks=[]
        for j,(m,original) in enumerate(src.shapes.values()):
            if m!=material_id:continue
            geo=original.copy()
            geo[:,:3]*=.001
            geo=move(geo,bind[j])
            n=geo[:,3:6]
            n[np.linalg.norm(n,axis=1)<.5]=[0,0,1]
            if m==0:
                var=.85+.15*np.sin(original[:,0]*1.3+original[:,1]*1.86)**2
                tone=var*np.where(original[:,9]<.29,.36,1.)
            else:tone=np.ones(len(geo))
            chunks.append(np.c_[geo[:,:6],tone,np.full(len(geo),j)])
        if not chunks:continue
        total=np.vstack(chunks)
        verts,index=np.unique(total,axis=0,return_inverse=True)
        assert len(verts)<65535
        count=len(verts)
        joints4=np.zeros((count,4),'B');joints4[:,0]=verts[:,7]
        attr=dict(POSITION=doc.acc(verts[:,:3],'f',34962),NORMAL=doc.acc(verts[:,3:6],'f',34962),
          JOINTS_0=doc.acc(joints4,'B',34962),WEIGHTS_0=doc.acc(np.tile([1.,0.,0.,0.],(count,1)),'f',34962))
        if material_id==0:
            attr['COLOR_0']=doc.acc(np.repeat(verts[:,6:7],3,axis=1),'f',34962)
            # Dominant-axis planar coordinates are assigned per flat-shaded face.
            normal=verts[:,3:6]
            axis=np.argmax(abs(normal),axis=1)
            s0=np.eye(3)[(axis+1)%3]
            t0=np.eye(3)[(axis+2)%3]
            uv=vector(np.sum(s0*verts[:,:3],1),np.sum(t0*verts[:,:3],1),0.)[:,:2]/.052
            direction=np.sign(np.sum(normal*np.eye(3)[axis],axis=1))
            tangent=norm(np.cross(t0,normal))*direction[:,None]
            attr['TEXCOORD_0']=doc.acc(uv,'f',34962)
            attr['TANGENT']=doc.acc(np.c_[tangent,direction],'f',34962)
        prim.append(dict(attributes=attr,material=material_id,indices=doc.acc(index.ravel(),'H',34963)))
        tris+=len(index)//3
    g['meshes'].append(dict(name='Pendants',primitives=prim))
    if src.bell:g['materials'].pop()
    path=PACK/f'{num:02}.glb'
    doc.dump(path)
    print(path.name,len(names),tris,path.stat().st_size,flush=True)
    return dict(hat=num,wish=wishes[num-1],asset=path.name,triangles=tris,joints=len(names),materials=len(prim),bytes=path.stat().st_size)
if __name__=='__main__':
    items=[export(n) for n in range(1,13)]
    (PACK/'manifest.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf8')
