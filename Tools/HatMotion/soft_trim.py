"""Refine tinsel-card contacts against both edges of the actual brass hanger and its alpha mask."""
from soft_pass import *
from export_v3 import TREE,read_glb
from PIL import Image
import io,struct


def intersections(tri,other):
    p=tri
    rays=np.roll(tri,-1,0)-tri
    n=np.cross(other[1]-other[0],other[2]-other[0])
    denom=rays@n
    keep=abs(denom)>1.e-15
    a=((other[0]-p)[keep]@n)/denom[keep]
    points=p[keep]+a[:,None]*rays[keep]
    u,v=np.linalg.lstsq((other[1:]-other[0]).T,(points-other[0]).T,rcond=None)[0]
    return points[(a>=0)&(a<=1)&(u>=0)&(v>=0)&(u+v<=1)]


def check():
    m=model(1)
    z=np.load(SOFT/'pose01.npz')
    v=m.deform(z['skin'])
    g,r,_=read_glb(m.path)
    raw=m.path.read_bytes()
    uv=np.empty((len(m.pos),2))
    start=0
    for nd in g['nodes']:
        if 'mesh' not in nd:continue
        for p in g['meshes'][nd['mesh']]['primitives']:
            count=len(r(p['attributes']['POSITION']))
            mat=g['materials'][p['material']]
            if 'Tinsel' in mat['name']:
                uv[start:start+count]=r(p['attributes']['TEXCOORD_0'])
                ix=mat['pbrMetallicRoughness']['baseColorTexture']['index']
                rec=g['images'][g['textures'][ix]['source']]
                view=g['bufferViews'][rec['bufferView']]
                off=28+struct.unpack_from('<I',raw,12)[0]+view.get('byteOffset',0)
                alpha=np.asarray(Image.open(io.BytesIO(raw[off:off+view['byteLength']])).convert('RGBA'))[:,:,3]/255.
                cutoff=mat['alphaCutoff']
            start+=count
    trims=m.f[np.char.startswith(m.mat[m.f[:,0]],'M_01_Tinsel')]
    T=z['skin'][:,0]@np.load(SOFT/'ornaments.npy')[:,0]
    g,r,_=read_glb(TREE/'ball01.glb')
    p=g['meshes'][0]['primitives'][1]
    pts=r(p['attributes']['POSITION'])
    faces=r(p['indices']).astype(int).reshape(-1,3)
    out=pts@T[:,:3,:3].transpose(0,2,1)+T[:,None,:3,3]
    logs=[]
    for j in range(540):
        tr=v[j,trims].astype(float)
        hook=out[j,faces].astype(float)
        keep=(tr.min(1)<=hook.max((0,1))).all(1)&(tr.max(1)>=hook.min((0,1))).all(1)
        prev=[]
        for ix in np.flatnonzero(keep):
            f=tr[ix]
            b=hook[(hook.min(1)<=f.max(0)).all(1)&(hook.max(1)>=f.min(0)).all(1)]
            for other in b:
                hits=np.concatenate([intersections(f,other),intersections(other,f)])
                if len(hits)<2:continue
                line=np.linspace(hits[0],hits[-1],129)
                u,w=np.linalg.lstsq((f[1:]-f[0]).T,(line-f[0]).T,rcond=None)[0]
                xy=np.array([1-u-w,u,w]).T@uv[trims[ix]]
                X,Y=(xy*np.array(alpha.shape[::-1])-.5).T
                x=np.floor(X).astype(int);y=np.floor(Y).astype(int)
                X-=x;Y-=y
                a=sum(abs(1-dx-X)*abs(1-dy-Y)*alpha[(y+dy)%len(alpha),(x+dx)%alpha.shape[1]]
                      for dx in (0,1) for dy in (0,1))
                prev.append([a.max(),np.linalg.norm(hits[0]-hits[-1])*1000,
                             np.linalg.norm(hits-T[j,:3,3],axis=1).max()*1000])
        if prev:
            a,length,offset=np.asarray(prev).T
            logs.append(dict(frame=j,opaque=bool(a.max()>cutoff),peak_alpha=float(a.max()),
                             length_mm=float(length.sum()),from_hook_mm=float(offset.max())))
    print('hook and trim',logs)
    atomic(SOFT/'trim_contact.json',json.dumps(logs,indent=2).encode('utf8'))
    return logs


if __name__=='__main__':check()
