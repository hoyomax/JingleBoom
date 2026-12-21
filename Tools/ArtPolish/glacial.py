"""Bake thickness, edge frost, scattered bubbles and fine stress lines directly on the ice-shell UVs."""
from pastry import *
def bake(p,f,uv,n,width):
    q=uv*width-.5
    out=np.zeros((width,width,6),'f')
    used=np.zeros((width,width),bool)
    data=np.c_[p,n].astype('f')
    for ix in f:
        t=q[ix]
        x,y=t.min(0).astype(int).clip(0,width-1)
        x1,y1=t.max(0).astype(int).clip(0,width-1)
        Y,X=np.mgrid[y:y1+1,x:x1+1]
        a,b=t[1:]-t[0]
        det=a[0]*b[1]-a[1]*b[0]
        if abs(det)<1.e-9:continue
        qx=X-t[0,0];qy=Y-t[0,1]
        u=(qx*b[1]-qy*b[0])/det
        w=(qy*a[0]-qx*a[1])/det
        k=(u>=0)&(w>=0)&(u+w<=1)
        used[Y[k],X[k]]=True
        out[Y[k],X[k]]=data[ix[0]]+u[k,None]*(data[ix[1]]-data[ix[0]])+w[k,None]*(data[ix[2]]-data[ix[0]])
    for _ in range(12):
        missing=~used
        for offset,axis in [(1,0),(-1,0),(-1,1),(1,1)]:
            near=missing&np.roll(used,offset,axis=axis)
            out[near]=np.roll(out,offset,axis=axis)[near]
            used[near]=True
    return out
def ice():
    S=Scene('clock')
    g=S.g
    v,f,uv,n=geometry(S.path,0)
    n=norm(n)
    W=1024
    d=bake(v,f,uv,n,W)
    p=d[:,:,:3]; x,y,z=p.transpose(2,0,1)
    nx,ny,nz=norm(d[:,:,3:]).transpose(2,0,1)
    # Clear blue belly, denser scattering along the upper lip and at shear planes.
    rng=np.random.default_rng(461)
    sheen=np.abs(nz)
    side=(1-sheen)**1.6
    frost=smooth((ny-.26)/.68)
    dust=rng.normal(0,1,(W,W)).astype('f')
    flow=np.cos(.111*y+.074*x)+.64*np.sin(z*.14-.19*y)+.41*np.cos(.41*x+.16*z-.08*y)
    ridges=smooth((np.abs(.91*nx+.37*ny+.13*nz)-.72)/.24)
    fine=blur(128+dust*24,1.15)-128
    # Hairline fractures taper away, rather than appearing on every facet.
    lines=np.zeros_like(nz)
    for anchor in [(82,9,38),(-69,15,45),(22,-19,46),(-38,-15,43),(98,39,-9),(-93,35,-15),(36,-37,-41),(-33,-10,-44)]:
        origin=v[np.argmin(np.linalg.norm(v-anchor,axis=1))]
        delta=p-origin
        dst=np.sqrt((delta**2).sum(2))
        for j in range(3):
            ang=rng.uniform(-.65,.65)+j*.76
            u=delta[:,:,0]*np.cos(ang)+delta[:,:,1]*np.sin(ang)+delta[:,:,2]*.36
            w=-delta[:,:,0]*np.sin(ang)+delta[:,:,1]*np.cos(ang)
            dev=np.abs(u+.23*np.sin(w*1.75)+.38*np.sin(w*.73)+.8*np.sin(w*.22))
            factor=smooth((.55-dev)/.42)*smooth((rng.uniform(9,25)-dst)/11)*smooth((w+1.4)/3.3)
            lines=np.maximum(lines,factor)
    bubbles=blur(255*(dust>2.93),.58)/123
    light=np.clip(.40*frost+.34*ridges+.16*side+.12*flow+.64*lines+.59*bubbles+.003*fine,0,1)
    facet=np.clip(1.-np.abs(.6*nx-.42*ny+.673*nz-.841)*31,0.,1.)**2
    light=np.clip(light+.31*facet,0,1)
    base=np.array([101,184,226])+light[:,:,None]*[154,71,29]
    alpha=np.clip(.226+.19*side+.24*frost+.20*ridges+.07*flow+.39*lines+.34*bubbles+.004*fine,.148,.89)
    alpha=np.clip(alpha*.92+facet*.32,.135,.9)
    # One front-facing alpha layer works on devices that do not implement the transmission extension.
    mat=g['materials'][0]
    pbr=mat['pbrMetallicRoughness']
    pbr['baseColorFactor']=[1.,1.,1.,1.]
    pbr['baseColorTexture']=S.tex(np.dstack([base,255*alpha]),'T_Glacial_Hoarfrost')
    mat['normalTexture']['scale']=.41
    mat['doubleSided']=False
    mat['extensions']={'KHR_materials_clearcoat':dict(clearcoatFactor=.92,clearcoatRoughnessFactor=.055),'KHR_materials_ior':dict(ior=1.31)}
    mat['emissiveTexture']=pbr['baseColorTexture'].copy()
    mat['emissiveFactor']=[.049,.089,.12]
    S.replace(pbr['metallicRoughnessTexture'],np.stack([np.full_like(nz,255),30+frost*44+lines*52+fine*.71,np.zeros_like(nz)],axis=-1)[::2,::2])
    print('ICE',np.quantile(alpha,[0,.15,.5,.85,1]),np.count_nonzero(lines>.4))
    S.save()
if __name__=='__main__':ice()
