"""Powder snow for PICO. Only shading attributes change. All maps are object-space bakes in the original UV set."""
from throws_pbr import OUT,read,dump,png,np,Image,io,hashlib,json
import shutil
from math import pi
from pathlib import Path

V=OUT/'snow_v3'
V.mkdir(parents=True,exist_ok=True)
OLD=V/'before.glb'
original='193be65bfe21317080c961660adf4908c63c24c2ed74551bf27469fff440c60a'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-8)
def ease(a):
    t=a.clip(0,1)
    return t*t*(3-2*t)
def srgb(c):return 255*np.where(c<.0031308,c*12.92,1.055*np.maximum(c,0)**(1/2.4)-.055)
def sphere(h,w):
    v,u=np.mgrid[0:h,0:w].astype('f')
    p=(v+.5)*(pi/h); t=(u+.5)*(2*pi/w)
    return np.stack([np.cos(t)*np.sin(p),np.cos(p),np.sin(t)*np.sin(p)],-1)
def diffuse(x,mm):
    # Diffusion on a 49 mm sphere. Integrate a normalized radial profile in equal angular sectors,
    # bilinear interpolation in spherical UV, wrapping at the meridian. No view/light direction is baked.
    h,w=x.shape
    dirs=sphere(h//4,w//4)
    ex=unit(np.cross(dirs,np.array([0,1,0],'f')))
    ey=np.cross(dirs,ex)
    f=np.zeros_like(ex[:,:,0])
    def sample(d):
        u=(np.arctan2(d[:,:,2],d[:,:,0])*(w/(2*pi))-.5)%w
        v=np.clip(np.arccos(d[:,:,1].clip(-1,1))*(h/pi)-.5,0,h-1.001)
        i,j=u.astype('i'),v.astype('i'); a,b=u-i,v-j
        ip=(i+1)%w;i=i%w
        return (1-b)*((1-a)*x[j,i]+a*x[j,ip])+b*((1-a)*x[j+1,i]+a*x[j+1,ip])
    for i in range(80):
        # Two exponential scattering paths, 1:3 split, using the same deterministic azimuth sequence.
        t=(i+.5)/80
        a=i*2.39996323
        r=-np.log1p(-t)*mm/49*(1 if i%4==0 else 3)
        f+=sample(dirs*np.cos(r)+(np.cos(a)*ex+np.sin(a)*ey)*np.sin(r))/80
    f=np.pad(f,((0,0),(2,2)),mode='wrap')
    return np.array(Image.fromarray(f).resize((w+16,h),Image.Resampling.BICUBIC))[:,8:-8]
def crystals(d,scale,seed):
    # Randomly oriented facets of submillimetre grains, generated in 3D to continue across the UV seam.
    t=d*scale
    xyz=np.floor(t).astype('i')
    x,y,z=xyz.transpose(2,0,1)
    index=(x*1259+y*2381+z*4973+seed)%65537
    r=np.random.default_rng(seed).random((65537,6),dtype='f')[index]
    delta=(t-xyz)-(.31+.38*r[:,:,:3])
    dist=(np.linalg.norm(delta,axis=-1)/(.18+.18*r[:,:,3]))
    return dist,r[:,:,4],r[:,:,5]
def bake():
    if not OLD.is_file():
        assert sha(OUT/'mobile/snow.glb')==original
        shutil.copyfile(OUT/'mobile/snow.glb',OLD)
    assert sha(OLD)==original
    g,b=read(OLD)
    chunks=[b[v['byteOffset']:v['byteOffset']+v['byteLength']] for v in g['bufferViews']]
    def channel(i):
        return np.array(Image.open(io.BytesIO(chunks[g['images'][i]['bufferView']])),dtype='f')/255
    base=channel(0)
    grain=channel(1)*2-1
    oldrough=channel(2)[:,:,1]
    v=(base[:,:,0]-.67)/.34
    h,w=v.shape; d=sphere(h,w)
    small=diffuse(v,.58)
    wide=diffuse(v,2.25)
    mass=np.clip((small-.49)*2.35+(wide-.49)*1.5,-1,1)
    fine=(v-small)
    dist,rank,az=crystals(d,75,22741)
    glint,level,angle=crystals(d,35,1593)
    shard=ease((1.23-dist)/.6)
    flake=ease((1.1-glint)/.65)*ease((level-.65)/.21)
    spec=np.maximum(shard,flake)
    light=ease((1.27-glint)/.72)*ease((level-.80)/.16)
    pin=np.maximum(shard*ease((rank-.68)/.30),light)
    # More of the bounced energy survives in the blue range than the red.
    powder=(.51+.35*mass+.86*fine).clip(0,1)
    color=np.array([.52,.743,.92])+powder[:,:,None]*[.48,.257,.08]
    frost=(1.-oldrough)*.18+spec*.21
    color=color*(1-frost[:,:,None])+frost[:,:,None]
    # Top layer has low-contrast pores interspersed with flatter shiny crystal faces.
    rough=(.55-.055*mass+.24*(oldrough-.75)-.08*fine).clip(.32,.78)
    rough=rough*(1-spec)+(.085+.12*rank)*spec
    xy=grain[:,:,:2]*.72
    a=np.where(shard>flake,az,angle)*2*pi
    xy=xy*(1-spec[:,:,None])+spec[:,:,None]*np.stack((np.cos(a),np.sin(a)),-1)*.34
    bump=unit(np.dstack((xy,np.ones_like(mass))))
    # Small non-directional diffuse return for headsets. No translucent second shell or billboard.
    scatter=np.array([.067,.155,.238])*(1+.46*mass+.31*fine)[:,:,None]
    scatter+=((.025+.096*rank)*shard+.085*flake+.87*pin**1.38)[:,:,None]*[1.,.98,.96]
    orm=np.stack([np.ones_like(rough),rough,np.zeros_like(rough)],-1)
    for i,(name,tex) in enumerate(zip(('Powder','CrystalNormals','PowderRoughness','DiffuseReturn'),
                                  (srgb(color),127.5*(bump+1),orm*255,srgb(scatter)))):
        if i>=len(g['images']):
            g['images'].append(dict(mimeType='image/png',bufferView=len(chunks)))
            g['bufferViews'].append(dict(buffer=0));chunks.append(b'')
            g['textures'].append(dict(source=i))
        g['images'][i]['name']=name
        chunks[g['images'][i]['bufferView']]=png(tex)
    pts=np.frombuffer(chunks[0],'<f4').reshape(-1,3)
    prev=np.frombuffer(chunks[1],'<f4').reshape(-1,3)
    # Diffusion broadens the light-facing normal, while loose crystals retain their own sharp response.
    normals=prev.copy()
    shell=51*97
    normals[:shell]=unit(.46*prev[:shell]+.54*unit(pts[:shell]))
    chunks[1]=normals.tobytes()
    g['accessors'][1].update(min=normals.min(0).tolist(),max=normals.max(0).tolist())
    mat=g['materials'][0]
    mat['normalTexture']['scale']=.82
    mat.update(emissiveTexture=dict(index=3),emissiveFactor=[1.,1.,1.])
    g['asset']['generator']='XmasSpace / Snow 3'
    dump(V/'snow.glb',g,chunks)
    print('Average color, ambient return, roughness, glints',color.mean((0,1)),scatter.mean((0,1)),rough.mean(),np.mean(pin>.25))
if __name__=='__main__':bake()
