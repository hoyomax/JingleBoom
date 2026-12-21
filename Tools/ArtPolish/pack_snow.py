"""Seamless spherical snow. The baked and real surfaces share the same 3D noise field."""
from throws_pbr import OUT,png,dump,np
from math import pi
import struct
def unit(v):
    return v/np.maximum(1e-10,np.linalg.norm(v,axis=-1,keepdims=True))
def direction(u,v):
    a,b=2*pi*u,pi*v
    return np.stack([np.cos(a)*np.sin(b),np.cos(b),np.sin(a)*np.sin(b)],axis=-1)
def field(d,f):
    q=d*f+34.73
    ij=np.floor(q).astype('i')
    v=q-ij
    v=v*v*(3-2*v)
    ret=np.zeros(v.shape[:-1],dtype='f')
    for i in range(8):
        b=np.array([i&1,(i>>1)&1,(i>>2)&1])
        x,y,z=np.moveaxis(ij+b,-1,0)
        val=np.sin(x*74.93+y*47.13+z*19.91)*43758.545
        ret+=np.prod(np.where(b,v,1-v),axis=-1)*((val%1)*2-1)
    return ret
def bulk(d):
    return field(d,3.8)*.00096+field(d,8)*.00111+field(d,17)*.00083+field(d,24)*.00047
def normal(d):
    t=np.zeros_like(d);t[...,0]=1
    t[np.abs(d[...,0])>.97]=[0,0,1]
    t=unit(np.cross(d,t))
    b=np.cross(d,t)
    def grad(t):return (bulk(unit(d+.025*t))-bulk(unit(d-.025*t)))/.00245
    return unit(d-grad(t)[...,None]*t-grad(b)[...,None]*b)
def surface():
    v,u=np.mgrid[0:51,0:97]
    u,v=u/96,v/50
    d=direction(u,v)
    p=d*(.049+bulk(d))[...,None]
    quads=np.arange(97*51).reshape(51,97)[:-1,:-1]
    ix=np.stack([quads,quads+1,quads+97,quads+1,quads+98,quads+97],-1).reshape(-1,3)
    P=p.reshape(-1,3);A,B,C=P[ix].transpose(1,0,2)
    ix=ix[np.linalg.norm(np.cross(B-A,C-A),axis=1)>1e-11]
    P,N,U,F=list(P),list(normal(d).reshape(-1,3)),list(np.stack([u,v],-1).reshape(-1,2)),list(ix)
    rng=np.random.default_rng(4277)
    # Compact, asymmetrical ice crumbs distributed in clusters. Each sits partly submerged.
    seeds=unit(rng.normal(size=(99,3)))
    dirs=unit(np.repeat(seeds,3,0)+rng.normal(0,.036,(297,3)))
    radii=.049+bulk(dirs)
    for a,r in zip(dirs,radii):
        b=unit(np.cross(a,[0,1,0]));c=np.cross(a,b);s=rng.uniform(.00053,.00134)
        tex=np.array([(np.arctan2(a[2],a[0])/(2*pi))%1,np.arccos(a[1])/pi])
        start=len(P)
        for j in range(6):
            q=(2*pi/6)*(j+.12*rng.random())
            dv=np.cos(q)*b+np.sin(q)*c
            P.append(a*(r-.00029)+s*dv*rng.uniform(.83,1.33))
            N.append(unit(.54*a+dv))
            U.append(tex+.003*np.array([np.cos(q),np.sin(q)]))
        for j in [1,-1]:
            P.append(a*(r+j*s*.8-.00013));N.append(a*j);U.append(tex)
        for j in range(6):
            F.extend([(start+j,start+(j+1)%6,start+6),(start+(j+1)%6,start+j,start+7)])
    return np.array(P,'<f4'),np.array(N,'<f4'),np.array(U,'<f4'),np.array(F,'<u2').ravel()
def maps():
    v,u=np.mgrid[0:512,0:1024]
    d=direction((u+.5)/1024,(v+.5)/512)
    clump=field(d,16)
    granule=field(d,47)
    crystal=field(d,104)
    fleck=field(d,191)
    h=clump*1.8+granule*1.15+crystal*.53+fleck*.25
    sparkle=np.clip((fleck-.33)*3,0,1)
    tint=np.clip(.46+clump*.27+granule*.24+crystal*.24+fleck*.23,0,1)
    albedo=np.array([171,204,226])+tint[...,None]*[86,49,27]+sparkle[...,None]*12
    dy,dx=np.gradient(h)
    dx[:,0]=dx[:,-1]=(h[:,1]-h[:,-2])*.32
    norm=unit(np.stack([-dx/np.maximum(.21,np.sin((v+.5)*pi/512)),dy,np.full_like(dx,1.24)],-1))
    orm=np.stack([np.ones_like(dx)*255,202-96*sparkle-14*granule,np.zeros_like(dx)],-1)
    return [png(albedo),png(127.5*(norm+1)),png(orm)]
g=dict(asset=dict(version="2.0",generator="XmasSpace Snow"),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name="Snowball")],
       accessors=[],bufferViews=[],textures=[dict(source=i) for i in range(3)],images=[])
chunks=[]
for i,x in enumerate(surface()):
    g['bufferViews'].append(dict(buffer=0,target=34962 if i<3 else 34963))
    g['accessors'].append(dict(bufferView=i,componentType=5126 if i<3 else 5123,count=len(x),type=['VEC3','VEC3','VEC2','SCALAR'][i],
                          min=x.reshape(len(x),-1).min(0).tolist(),max=x.reshape(len(x),-1).max(0).tolist()))
    chunks.append(x.tobytes())
for i,x in enumerate(maps()):
    g['images'].append(dict(name=['Frost','Grains','Sparkle'][i],bufferView=len(chunks),mimeType='image/png'))
    g['bufferViews'].append(dict(buffer=0))
    chunks.append(x)
g['materials']=[dict(name='MAT_PressedSnow',normalTexture=dict(index=1,scale=.86),
    pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0,metallicRoughnessTexture=dict(index=2)))]
g['meshes']=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),indices=3,material=0)])]
dump(OUT/'mobile/snow.glb',g,chunks)
print('Snowball triangles',g['accessors'][3]['count']//3)
