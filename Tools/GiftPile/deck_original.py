"""Keep the shipped bytes untouched. Build reflectance probe from Art/JingleBell/Source/studio.py."""
from pathlib import Path
import struct, json, hashlib, shutil, numpy as np, math, base64, re, ast
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'Art/JingleBell'
OUT=ROOT/'output/GiftPile/LeftDeck'
D=ROOT/'app/src/main/assets/launcher'
OUT.mkdir(exist_ok=True,parents=True); D.mkdir(exist_ok=True,parents=True)
file=SRC/'HOYO-BooM.glb'
data=file.read_bytes()
j=struct.unpack_from('<I',data,12)[0]
g=json.loads(data[20:20+j])
def get(i):
    a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
    n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    assert not v.get('byteStride')
    return np.frombuffer(data,offset=28+j+v.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*n,dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]).reshape(-1,n)
a=g['animations'][0]
keys=[]
for c in a['channels']:
    samp=a['samplers'][c['sampler']]
    node=g['nodes'][c['target']['node']]['name']
    path=c['target']['path']; x=get(samp['output'])
    assert np.allclose(get(samp['input']).ravel(),np.arange(1,193)/30)
    assert np.isfinite(x).all()
    if node=='SM_Parcel_placeholder' or node=='CTRL_Lift_and_kick': continue
    keys.append((node,path,x))
# Retain the original control transforms and spring weights for event-driven playback, not the showroom root motion.
with (D/'controls.bin').open('wb') as f:
    f.write(struct.pack('>iii',1,len(keys),192))
    for name,path,x in keys:
        b=name.encode('ascii'); f.write(struct.pack('>H',len(b))+b+struct.pack('>B',x.shape[1])+x.astype('>f4').tobytes())
# Softboxes in glTF coordinates. Convert area lamp power to radiance for the equirectangular environment.
w,h=1024,512
Y,X=np.mgrid[:h,:w]
phi=((X+.5)/w-.5)*2*np.pi;theta=((Y+.5)/h-.5)*np.pi
ray=np.stack([np.sin(phi)*np.cos(theta),-np.sin(theta),np.cos(phi)*np.cos(theta)],axis=-1)
rgb=np.ones_like(ray)*np.array([.55,.60,.67])*.38
panels=[]
for line in (SRC/'Source/studio.py').read_text(encoding='utf-8-sig').splitlines():
    if not line.startswith("panel('"):continue
    name,p,width,height,power,color=ast.literal_eval(line[5:])
    pos=np.array([p[0],p[2],-p[1]])*.10
    axis=pos/np.linalg.norm(pos)
    U=np.cross([0,1,0],axis); U/=np.linalg.norm(U)
    V=np.cross(axis,U)
    P=ray*(np.linalg.norm(pos)/np.maximum(ray@axis,1e-5))[:,:,None]
    rad=power*np.array(color)/(np.pi*width*height*.01)
    rgb+=rad*((np.abs(P@U)<width*.05)&(np.abs(P@V)<height*.05))[:,:,None]
    panels.append([name,axis.tolist(),rad.tolist(),np.linalg.norm(pos),width*.05,height*.05])
assert len(panels)==5
# Valid Radiance RGBE RLE scanlines (literal packets).
m,e=np.frexp(rgb.max(2))
rgba=np.concatenate([np.floor(np.ldexp(rgb,8-e[:,:,None])),(128+e)[:,:,None]],2).astype('u1')
with (D/'studio.hdr').open('wb') as f:
    f.write(f'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {h} +X {w}\n'.encode())
    for line in rgba:
        f.write(struct.pack('>BBH',2,2,w))
        for row in line.T:
            i=0
            while i<w:
                n=1
                while i+n<w and row[i]==row[i+n] and n<127:n+=1
                f.write(bytes([128+n,int(row[i])]))
                i+=n
target=D/file.name
if not target.exists() or target.read_bytes()!=data:shutil.copyfile(file,target)
assert target.read_bytes()==data
images=[]
for im in g['images']:
    bv=g['bufferViews'][im['bufferView']];s=28+j+bv.get('byteOffset',0)
    b=data[s:s+bv['byteLength']]
    assert b[:4]==b'\x89PNG'
    images.append([im['name'],*struct.unpack_from('>II',b,16),hashlib.sha256(b).hexdigest()])
report=dict(source=str(file),destination=str(target),byte_identical=True,sha256=hashlib.sha256(data).hexdigest(),images=images,
 materials=len(g['materials']),triangles=sum(g['accessors'][p['indices']]['count']//3 for mesh in g['meshes'] for p in mesh['primitives']),anim=a['name'],frames=192,channels=len(a['channels']),inGameControls=[e[0] for e in keys],panels=panels)
(OUT/'source.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
print(report['sha256'],report['triangles'],len(images),len(keys),np.round(rgb.mean((0,1)),2))

