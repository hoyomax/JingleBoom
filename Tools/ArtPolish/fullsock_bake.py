"""Bake continuous object-space PBR corrections back into the original 4K UV layout."""
import sys,io,struct,json,numpy as np
from pathlib import Path
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon'
qa=root/'finish_v2/_qa'
i=11;f=np.load(qa/f'{i}.npz');xyz=f['xyz'];pos=f['pos'];ids=f['ids']
out=root/'knit_v5/11_sock';src=root/'knit_v4/11_sock'
maps={name:('T_Full11_sock_'+name+'_4K.png',np.array(Image.open(next(src.glob('*_'+name+'_4K.png'))).convert('RGB'))) for name in ['BaseColor','Normal','ORM']}
tb=np.load(out/'review/basis.npz');T=tb['T'];B=tb['B']
_,color=maps['BaseColor'];_,norm=maps['Normal'];_,orm=maps['ORM']
H,W=color.shape[:2];uv=f['uv']*np.array([W,H],'f')
def ramp(a,b,x):
    v=np.clip((x-a)/(b-a),0,1)
    return v*v*(3-2*v)
def mix(a,b,t):
    return a+(np.asarray(b,'f')-a)*np.asarray(t,'f')[...,None]
rng=np.random.default_rng(2525)
# Periodic wool-curl volume, sampled directly at surface positions. Even
# very narrow UV islands receive the same fibres as neighbouring panels.
def volume(N=160):
    t=np.arange(N,dtype=np.float32)
    def field(n):
        v=rng.standard_normal((n,n,n),dtype=np.float32)
        a=t*n/N;j=a.astype(int);b=a-j;b=(b*b*(3-2*b)).astype('f')
        for ax in range(3):
            v=v.swapaxes(ax,0)
            v=v[j]*(1-b[:,None,None])+v[(j+1)%n]*b[:,None,None]
            v=v.swapaxes(ax,0)
        return v
    a=field(10)*.45+field(19)*.23+field(38)*.17+field(66)*.091+field(126)*.064
    b=(1-np.exp(-abs(a)*3.3))*.79 +field(14)*.175+field(35)*.135+field(72)*.087+field(152)*.055
    return np.stack([b]+[(np.roll(b,-1,i)-np.roll(b,1,i))*1.78 for i in range(3)],axis=-1)
wool=volume()
def brush(index,j,xzd,world,ng,k,tw,bw):
    x,z,d=xzd.T;X,Y,Z=world.T
    c=color[index].astype('f');q=orm[index].astype('f');n=norm[index].astype('f')
    r,g,b=c.T.copy()
    N=len(r)
    def pack(grad):
        a=np.einsum('ij,ij->i',grad,tw);b=np.einsum('ij,ij->i',grad,bw)
        v=np.stack((-a,-b,np.ones_like(a)),axis=1)
        return 128+127*v/np.linalg.norm(v,axis=1)[:,None]
    # Soft curls all the way around the white trim, including the lining.
    yoke=ramp(84,78,Z)
    white=yoke*np.maximum(ramp(49,19,r-g),ramp(77,73,Z))
    toe=ramp(63,87,X)*ramp(212,181,Z)*ramp(85,123,Z)
    coal=(np.hypot((X-21)/27,(Z-126)/29)<1.07)&(Y<-42)
    # Approximate sleeve coordinates through the curved back and folded toe.
    py=(X+27)-.13*(Z-139);theta=np.arctan2(py,-Y);dist=np.hypot(Y,py).clip(15)
    foot=ramp(16,74,X)*ramp(162,210,Z)
    palm=np.arctan2(Z-174,-Y)
    fx=theta*83.93;fz=Z+.77*np.sin(fx*.39)+.47*np.sin(X*.88+Y*.62)
    fx=fx+2.45*np.sin(Z*.061+theta*7)+.87*np.sin(Z*.13+theta*2)
    def stitch(u,v):
        x=(u/5.77+.5)%1-.5;y=(v/4.33)
        z=np.sqrt(x*x+.0026);h=6.283185*(y-1.03*z)
        wave=.60*np.cos(h)+.145*np.sin(2*h+.5)
        return wave-.65*np.exp(-((z-.46)/.071)**2)-.42*np.exp(-(x/.067)**2)+.125*np.sin(h*4.5+12*u)
    pat=stitch(fx,fz)
    noise=(np.sin(11.71*X+7.69*Z+16.25*Y)*np.sin(9*Y-4*X-12.52*Z)+.55*np.sin(Z*8.4+X*6.5+Y*10.3))
    blend=np.clip(.24+.82*ramp(159,228,Z)+.63*ramp(23,79,Y),0,1)
    base=(r-164).clip(-38,32)
    stripe=pat*(10.2+blend*9.2)+noise*6.8+base*1.12
    red=np.stack([163+stripe,29+stripe*.40,35+stripe*.34],1)
    # Avoid painting out the underlying cable ridges.
    red+=np.clip((g-31)[:,None],-17,17)*np.array([.19,.38,.31],'f')
    tx=stitch(fx+.28,fz)-stitch(fx-.28,fz)
    ty=stitch(fx,fz+.28)-stitch(fx,fz-.28)
    du=tx*(-Y/dist);dv=tx*py/dist
    grad=np.stack([du,dv,ty],1)
    pnorm=pack(grad*.74)
    protected=(1-ramp(52,68,X)*ramp(218,182,Z))
    protected[g>r+5]=0
    t=(1-white)*protected
    # Dark holes around the old stitch clusters are discarded before new
    # patch, candy and coal geometry is placed.
    replace=(np.hypot((X+66)/15,(Z-115)/13)<1.2)&(Y>67)
    local=(X+27)*.46-Y*.888;rad=-(X+27)*.888-Y*.46
    patch=(local>-82)&(local<66)&(Z>97)&(Z<199)&(rad>59)
    mend=(np.hypot((X-20)/12,(Z-161)/9)<1.19)&(Y<-39)
    mend|=(np.hypot((X-25)/12,(Z-93)/10)<1.19)&(Y<-38)
    mend|=((X>-92)&(X<0)&(Y<-26)&(Z>191))
    clean=replace|patch|mend
    miss=(g>64)|(r<85)|(r-g<67)
    clear=clean&miss
    red[clear]=np.array([155,25,30],'f')+((pat[clear]*15+noise[clear]*7)[:,None]*[1,.43,.37])
    stone=coal&(r-g<36)&(r<98)
    red[stone]=np.array([125,22,27])+((pat[stone]*14+noise[stone]*7)[:,None]*[1,.43,.37])
    clean|=stone
    clear|=stone
    c=mix(c,red,t)
    p=.145+.189*blend
    p[clean]=np.maximum(p[clean],.56);p[clear]=.88
    n=mix(n,pnorm,p*t)
    q=mix(q,[251,202,0],t*.91)
    # Even out highlights in stretched red and green fabrics without
    # flattening the irregular, already-approved face opening.
    green=(g>r+6)&(toe>.05)&(g>52)
    tgreen=green*ramp(1.1,1.61,np.hypot(x/19.4,z/10.45))
    c+=tgreen[:,None]*((noise*7+pat*8)[:,None]+[-5,-9,-7])
    n=mix(n,pnorm,tgreen*.28)
    if white.any():
        fields=wool[tuple(((world*2.63).round().astype(int)%160).T)]
        shade=fields[:,0]*40-18+noise*5.4
        shade+=np.clip(g-221,-22,18)*.22
        col=np.array([232,222,205])+shade[:,None]
        c=mix(c,col,white)
        n=mix(n,pack(fields[:,1:]*1.58),white*.95)
        q=mix(q,[251,233,0],white)
    color[index]=c.clip(0,255).round().astype('uint8')
    norm[index]=n.clip(0,255).round().astype('uint8')
    orm[index]=q.clip(0,255).round().astype('uint8')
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
        brush((v,u),ids[k],np.einsum('ij,ijk->ik',w,xyz[k]),np.einsum('ij,ijk->ik',w,pos[k]),normal[k],k,np.einsum('ij,ijk->ik',w,T[k]),np.einsum('ij,ijk->ik',w,B[k]))
raster()
def save(pair):
    name,v=pair
    Image.fromarray(v).save(out/name,compress_level=3)
with ThreadPoolExecutor(3) as pool:list(pool.map(save,maps.values()))
print('Baked',i,flush=True)
