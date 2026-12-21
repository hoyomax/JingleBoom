"""Pack only the two rigid pieces in core glTF 2.0. No source file writes."""
from pathlib import Path
import numpy as np,struct,io,json,hashlib
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[2]
DIR=ROOT/'output/GiftDrop'
APP=ROOT/'app/src/main/assets/opening'
G=json.loads((DIR/'scene.json').read_text(encoding='utf8'))
D=np.load(DIR/'model.npz')
AX=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
BASKET=np.vstack([D[p['key']][:,:3] for p in G['parts'] if 'MainBody' in p['obj']])
S=1.6/np.ptp(BASKET,axis=0)[:2].max()
ORIGIN=np.array([0.,0.,BASKET[:,2].min()])
RIM=float((BASKET[:,2].max()-ORIGIN[2])*S)

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def textures(name):
    spec=G['materials'][name]
    def sample(key):
        with Image.open(spec['images'][key]) as img:
            return img.resize((1024,1024),Image.Resampling.LANCZOS)
    col=sample('Color')
    nx=sample('Normal')
    if 'Ribbon' in name:
        # Reduce the source graph (Hue/Saturation and the G-B gold-thread ramp)
        # to the mobile base colour and packed roughness/metallic textures.
        q=np.array(col,'f')/255
        lin=np.where(q<=.04045,q/12.92,((q+.055)/1.055)**2.4)
        gold=np.clip(((lin[:,:,1]-lin[:,:,2])*4.5-.32)/.30,0,1)
        hsv=np.asarray(Image.fromarray(np.uint8(lin*255)).convert('HSV')).copy()
        hsv[:,:,0]=(hsv[:,:,0].astype(int)-1)%256
        hsv[:,:,1]=np.clip(hsv[:,:,1]*1.32,0,255)
        h=Image.frombytes('HSV',(1024,1024),hsv.tobytes()).convert('RGB')
        a=np.array(h,'f')*.68/255.
        col=Image.fromarray(np.uint8(np.clip(np.where(a<.0031308,12.92*a,1.055*a**(1/2.4)-.055)*255+.5,0,255)))
        r=Image.fromarray(np.uint8((.34-.14*gold)*255))
        m=Image.fromarray(np.uint8((.06+.86*gold)*255))
    else:
        r=sample('Roughness').convert('L')
        m=sample('Metallic').convert('L')
    mr=Image.merge('RGB',(Image.new('L',r.size,255),r,m))
    result=[]
    for a,codec in [(col,'JPEG'),(mr,'PNG'),(nx,'PNG')]:
        stream=io.BytesIO()
        a.save(stream,codec,quality=96,subsampling=0,compress_level=2)
        result.append((stream.getvalue(),'image/'+codec.lower()))
    return result

def build(group,packed):
    blob=bytearray()
    g=dict(asset=dict(version='2.0',generator='XmasSpace GiftDrop'),scene=0,scenes=[dict(nodes=[0])],
           nodes=[dict(name='GiftBasket_'+group,mesh=0)],meshes=[dict(primitives=[])],buffers=[],
           accessors=[],bufferViews=[],materials=[],textures=[],images=[])
    def view(data,target=None):
        blob.extend(bytes(-len(blob)%4))
        v=dict(buffer=0,byteOffset=len(blob),byteLength=len(data))
        if target:v['target']=target
        g['bufferViews'].append(v)
        blob.extend(data)
        return len(g['bufferViews'])-1
    def accessor(a):
        idx=a.ndim==1
        a=a.astype('<u2' if idx else '<f4')
        assert np.isfinite(a).all()
        ac=dict(bufferView=view(a.tobytes(),34963 if idx else 34962),componentType=5123 if idx else 5126,
                count=len(a),type='SCALAR' if idx else 'VEC'+str(a.shape[1]))
        if not idx:ac.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        g['accessors'].append(ac)
        return len(g['accessors'])-1
    def material(name):
        sp=G['materials'][name]
        pbr=dict(metallicFactor=sp['Metallic'],roughnessFactor=sp['Roughness'],baseColorFactor=sp['Base Color'])
        ma=dict(name=name,doubleSided=True,pbrMetallicRoughness=pbr)
        if sp['images']:
            tex=[]
            for content,mime in packed[name]:
                ind=len(g['images'])
                g['images'].append(dict(bufferView=view(content),mimeType=mime))
                g['textures'].append(dict(source=ind))
                tex.append(dict(index=ind))
            pbr.update(baseColorFactor=[1,1,1,1],baseColorTexture=tex[0],metallicFactor=1,roughnessFactor=1,metallicRoughnessTexture=tex[1])
            ma.update(normalTexture=dict(**tex[2],scale=sp['strength']))
        if sp['Sheen Weight']:
            ma['extensions']={'KHR_materials_sheen':dict(sheenColorFactor=[x*sp['Sheen Weight'] for x in sp['Sheen Tint'][:3]],
                                                      sheenRoughnessFactor=sp['Sheen Roughness'])}
            g['extensionsUsed']=['KHR_materials_sheen']
        g['materials'].append(ma)
        return len(g['materials'])-1
    parts=[p for p in G['parts'] if p['group']==group]
    for name in dict.fromkeys(p['material'] for p in parts):
        raw=np.vstack([D[p['key']] for p in parts if p['material']==name])
        a,indices=np.unique(raw.astype('<f4'),axis=0,return_inverse=True)
        p=((a[:,:3]-(ORIGIN if group=='body' else 0))@AX.T)*S
        n=a[:,3:6]@AX.T
        n/=np.linalg.norm(n,axis=1)[:,None]
        uv=a[:,6:8]*[1,-1]+[0,1]
        assert len(a)<65536 and len(indices)%3==0
        attrs=dict(POSITION=accessor(p),NORMAL=accessor(n),TEXCOORD_0=accessor(uv))
        g['meshes'][0]['primitives'].append(dict(attributes=attrs,indices=accessor(indices.ravel()),material=material(name)))
    blob.extend(bytes(-len(blob)%4))
    g['buffers']=[dict(byteLength=len(blob))]
    j=json.dumps(g,separators=(',',':')).encode()
    j+=b' '*(-len(j)%4)
    f=DIR/(group+'.glb')
    f.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(j)+len(blob),len(j),b'JSON')+j+struct.pack('<I4s',len(blob),b'BIN\x00')+blob)
    print(f.name,sum(p['tris'] for p in parts),f.stat().st_size,flush=True)

if __name__=='__main__':
    names=[k for k,sp in G['materials'].items() if sp['images']]
    with ThreadPoolExecutor(max_workers=3) as pool:packed=dict(zip(names,pool.map(textures,names)))
    for group in ('body','lid'):build(group,packed)

