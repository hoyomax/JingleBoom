"""Bake continuous object-space PBR corrections back into the original 4K UV layout."""
import sys,io,struct,json,numpy as np
from pathlib import Path
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon'
qa=root/'finish_v2/_qa'
i=11;f=np.load(qa/f'{i}.npz');xyz=f['xyz'];pos=f['pos'];ids=f['ids']
file=next((root/'eye_studio_v1').glob(f'{i:02d}_*/*.glb'))
b=file.read_bytes();s=struct.unpack_from('<I',b,12)[0]+20;m=json.loads(b[20:s])
maps={}
for name in ('BaseColor','Normal','ORM')+(('Emissive',) if i==3 else ()):
    im=next(z for z in m['images'] if name+'_4K' in z['name'])
    v=m['bufferViews'][im['bufferView']];a=s+8+v.get('byteOffset',0)
    maps[name]=(im['name']+'.png',np.array(Image.open(io.BytesIO(b[a:a+v['byteLength']])).convert('RGB')))
_,color=maps['BaseColor'];_,norm=maps['Normal'];_,orm=maps['ORM']
H,W=color.shape[:2];uv=f['uv']*np.array([W,H],'f')
def ramp(a,b,x):
    v=np.clip((x-a)/(b-a),0,1)
    return v*v*(3-2*v)
def mix(a,b,t):
    return a+(np.asarray(b,'f')-a)*np.asarray(t,'f')[...,None]
def brush(index,j,xzd,world,ng,k):
    x,z,d=xzd.T;X,Y,Z=world.T
    c=color[index].astype('f');q=orm[index].astype('f');n=norm[index].astype('f')
    r,g,b=c.T;nx,ny,nz=ng.T
    # Restore the surviving stockinette from the original atlas, then bridge
    # damaged triangles with a local knit pattern continuous across island seams.
    h=z-.095*x
    R=np.hypot((x-.25)/19.4,h/10.45)
    a=ramp(2.2,1.58,R)*ramp(-16,-3.8,d)*ramp(34,25,abs(x))
    a=np.maximum(a,ramp(2.32,1.69,R)*ramp(-12,2,d)*ramp(24,16,abs(x)))
    noise=np.sin(5.51*x-16.11*z+5*d)*np.sin(6.51*d-3.84*x-4.11*z)
    fx=x+.24*h+.31*np.sin(h*.33)+.105*d
    fh=h+.33*np.sin(.54*x)+.16*d
    stitch=(fx/3.32+.5)%1-.5
    val=np.sqrt(stitch*stitch+.002)
    k=2*np.pi*(fh/2.34-val*1.34+.077*np.sin(.85*fx))
    seam=np.exp(-((val-.45)/.075)**2)*14+np.exp(-(val/.066)**2)*9
    fibres=np.sin(k*2+fx*10.3+.76*np.sin(fh*5.4))*4.1+np.sin(k*3-fx*4.3)*3.2
    shade=14*np.cos(k)+fibres+noise*15-seam+np.sin(fh*2.5+fx*4.52)*3
    sw=np.stack((66+shade*.76,124+shade,75+shade*.81),1)
    keep=ramp(-2,27,g-r)*ramp(38,78,g)
    sw=mix(sw,c,keep*.59)
    # Asymmetric pulled yarn edge with a few unravelling ladders.
    inner=ramp(1.094,.967,R+.052*np.sin(.53*x+.83*h)+.023*np.sin(1.39*x-.49*h)+.034*noise)
    col=mix(sw,np.array([25,31,36])+noise[:,None]*3,inner)
    color[index]=mix(c,col,a).clip(0,255).round().astype('uint8')
    n=mix(n,[128,128,255],a*(.82-.53*keep))
    norm[index]=n.clip(0,255).round().astype('uint8')
    orm[index]=mix(q,[255,222,0],a).clip(0,255).round().astype('uint8')
def raster():
    # Sample barycentric coordinates and include four texels of edge dilation.
    # Record the best coverage first so neighbouring islands cannot overwrite interiors.
    coverage=np.full((H,W),-5,'f');owner=np.full((H,W),-1,np.int32)
    bary=np.zeros((H,W,2),'f')
    for k,t in enumerate(uv):
        (x0,y0),(x1,y1)=np.maximum(t.min(0).astype(int)-5,0),np.minimum(t.max(0).astype(int)+6,[W,H])
        if x0>=x1 or y0>=y1:continue
        m=np.column_stack([t,np.ones(3,'f')])
        if abs(np.linalg.det(m))<.001:continue
        m=np.linalg.inv(m)
        x=np.arange(x0,x1,dtype='f')+.5;y=np.arange(y0,y1,dtype='f')[:,None]+.5
        b=[x*p+y*q+r for p,q,r in m.T]
        h=np.linalg.norm(m[:2],axis=0)
        weight=np.minimum(np.minimum(b[0]/h[0],b[1]/h[1]),b[2]/h[2])
        rect=np.s_[y0:y1,x0:x1];win=weight>coverage[rect]
        coverage[rect][win]=weight[win];owner[rect][win]=k
        for r in [0,1]:bary[rect][:,:,r][win]=b[r][win]
    normal=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    normal/=np.linalg.norm(normal,axis=1,keepdims=True).clip(1e-9,None)
    active=np.ones(len(ids),bool)
    if i in (3,4,11):active=ids==0
    if i==8:active=(ids==0)|(ids==2184)|(ids==1690)
    for y in range(0,H,80):
        row=owner[y:y+80];v,u=np.where((row>=0)&active[row]);k=row[v,u];v+=y
        if len(v)==0:continue
        b=bary[v,u];w=np.column_stack((b,1-b.sum(1))).clip(0,1);w/=w.sum(1)[:,None]
        brush((v,u),ids[k],np.einsum('ij,ijk->ik',w,xyz[k]),np.einsum('ij,ijk->ik',w,pos[k]),normal[k],k)
raster()
def save(pair):
    name,v=pair
    Image.fromarray(v).save((root/'knit_v4/11_sock'/name.replace('T_11','T_Loops11')),compress_level=3)
with ThreadPoolExecutor(3) as pool:list(pool.map(save,maps.values()))
print('Baked',i,flush=True)
