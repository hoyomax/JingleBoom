"""Local-space helpers and GLB morph target packer for the opening elastic take."""
from pile import *
AL=OUT/'Alive'; ASSET=AL/'opening'
(ASSET/'mini').mkdir(parents=True,exist_ok=True)
base=np.load(OUT/'pile1114.npz')
hero=base['frames'][-1].copy()
B,L=(np.array(src[k]) for k in ('body','lid'))
def mix(a,t):
    j=np.clip(np.floor(t).astype(int),0,len(a)-2)
    return a[j]+(a[j+1]-a[j])*(t-j)
def smooth(t):
    u=np.clip(t,0,1);return u*u*(3-2*u)
def lid_pose(t):
    b=mix(B,t)
    u=np.clip((t-23)/19,0,1)
    l=mix(L,t if t<23 else 23+10*u if t<42 else t-9)
    b[3:]/=np.linalg.norm(b[3:]);l[3:]/=np.linalg.norm(l[3:])
    return l[:3]*.75+.25*(1.-smooth((t-23)/3))*b[:3]+[0,.35*np.sin(np.pi*u)**2,0],rot(l[3:]),b[:3],rot(b[3:])
def qmul(q,v):
    return np.r_[v[:3]*q[3]+q[:3]*v[3]+np.cross(q[:3],v[:3]),v[3]*q[3]-q[:3]@v[:3]]
def axisrot(w):
    a=np.linalg.norm(w);return np.r_[w*np.sin(a/2)/max(1.e-10,a),np.cos(a/2)]
def glb_shapes(path,dest,shapes,names,weights=None):
    g,read,_=read_glb(path)
    g['nodes'][0]['name']='BakedBow' if 'lid' in path.stem else 'BakedGift_'+str(path.stem)
    raw=path.read_bytes()
    blob=bytearray(raw[28+struct.unpack_from('<I',raw,12)[0]:])
    def add(v):
        z=np.array(v,dtype='<f4')
        assert np.isfinite(z).all()
        g['bufferViews'].append(dict(buffer=0,byteOffset=len(blob),byteLength=z.nbytes))
        if z.ndim==2:g['bufferViews'][-1]['target']=34962
        g['accessors'].append(dict(bufferView=len(g['bufferViews'])-1,componentType=5126,count=len(z),type='VEC3' if z.ndim==2 else 'SCALAR',min=np.atleast_1d(z.min(0)).tolist(),max=np.atleast_1d(z.max(0)).tolist()))
        blob.extend(z.tobytes());return len(g['accessors'])-1
    m=g['meshes'][0];m['weights']=[0.]*len(names);m['extras']=dict(targetNames=names)
    off=0
    for a in m['primitives']:
        n=g['accessors'][a['attributes']['POSITION']]['count']
        v=read(a['attributes']['POSITION']).astype(float)
        normals=read(a['attributes']['NORMAL']).astype(float)
        f=read(a['indices']).reshape(-1,3)
        def vertex_normal(p):
            fa=p[f];fn=np.cross(fa[:,1]-fa[:,0],fa[:,2]-fa[:,0])
            out=np.zeros_like(p)
            for j in range(3):np.add.at(out,f[:,j],fn)
            return out/np.maximum(1e-12,np.linalg.norm(out,axis=1)[:,None])
        old=vertex_normal(v)
        a['targets']=[]
        blank=None
        for dv in shapes[:,off:off+n]:
            if not np.any(dv):
                if blank is None:blank=add(dv)
                a['targets'].append(dict(POSITION=blank,NORMAL=blank));continue
            cur=vertex_normal(v+dv)
            # Rotate the artist normal by the change of the vertex fan.
            k=np.cross(old,cur)
            corr=np.cross(k,normals)
            corr+=np.cross(k,corr)/np.maximum(1e-7,1+(old*cur).sum(1))[:,None]
            a['targets'].append(dict(POSITION=add(dv),NORMAL=add(corr)))
        off+=n
    if weights is not None:
        g['animations']=[dict(name='Open',channels=[dict(sampler=0,target=dict(node=0,path='weights'))],samplers=[dict(input=add(np.arange(len(weights))/30),output=add(weights.ravel()),interpolation='LINEAR')])]
    g['buffers'][0]['byteLength']=len(blob)
    j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
    dest.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(j)+len(blob),len(j),b'JSON')+j+struct.pack('<I4s',len(blob),b'BIN\x00')+blob)
def reduce_keys(delta,count):
    # Signed modes are split into two nonnegative keys for mobile playback.
    a=delta.reshape(len(delta),-1)
    d,u=np.linalg.eigh(a@a.T)
    modes=u[:,-count:][:,::-1]
    s=np.abs(modes).max(0)
    shape=((modes*s).T@a).reshape(count,*delta.shape[1:])
    w=modes/s
    return np.concatenate([shape,-shape]),np.maximum(0,np.hstack([w,-w]))

