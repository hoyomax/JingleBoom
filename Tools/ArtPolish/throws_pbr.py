"""Author headset PBR maps for the five assembled Christmas throwables. Originals stay outside the build."""
from pathlib import Path
import json,struct,io,hashlib
from PIL import Image, ImageFilter
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output'/'BlessingProps'/'throw_v1'
SRC=Path('T:/PICO/XmasSpace_BlessingProps_01_06/01_Assembled_GLB')
IDS=['snow','pig','clock','cookie','coal','turkey']
def read(p):
    b=p.read_bytes()
    n=struct.unpack_from('<I',b,12)[0]
    return json.loads(b[20:20+n]),b[28+n:]
def dump(p,g,chunks):
    blob=bytearray()
    for v,data in zip(g['bufferViews'],chunks,strict=True):
        v.update(byteOffset=len(blob),byteLength=len(data))
        blob.extend(data)
        blob.extend(b'\0'*(-len(blob)%4))
    g['buffers']=[{'byteLength':len(blob)}]
    a=json.dumps(g,separators=(',',':')).encode()
    a+=b' '*(-len(a)%4)
    p.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(a)+len(blob),len(a),b'JSON')+a+struct.pack('<I4s',len(blob),b'BIN\0')+blob)
def u8(x):
    return np.rint(x).clip(0,255).astype('uint8')
def png(x):
    f=io.BytesIO()
    Image.fromarray(u8(x)).save(f,'PNG',compress_level=3)
    return f.getvalue()
def blur(rgb,r):
    return np.asarray(Image.fromarray(u8(rgb)).filter(ImageFilter.GaussianBlur(r)),dtype='f')
def tune(path,name):
    g,b=read(path)
    chunks=[b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']] for v in g['bufferViews']]
    def slot(key):return g['images'][g['textures'][key['index']]['source']]['bufferView']
    for m in g['materials']:
        key=m['name'].split('Prop')[1].split('_')[0]
        p=m['pbrMetallicRoughness']
        m['doubleSided']=False
        if 'Interior' in m['name']:continue
        size=dict(A=1024,B=512,C=256).get(key[-1],1024)
        def tex(t):
            im=Image.open(io.BytesIO(chunks[slot(t)]))
            im=im.resize((size,size),Image.Resampling.LANCZOS,reducing_gap=2.2).convert('RGB')
            return np.asarray(im,dtype='f').copy()
        def put(t,x):
            chunks[slot(t)]=png(x)
            g['images'][g['textures'][t['index']]['source']]['mimeType']='image/png'
        rt=p['metallicRoughnessTexture']
        orm=tex(rt)
        orm[:,:,0]=255
        rng=np.random.default_rng(int(key[:2])*24+size)
        noise=rng.normal(0,1,(size,size)).astype('f')
        grain=blur(128+noise*34,1.35) - 128
        if key!='02B':
            ct=p['baseColorTexture']
            c=tex(ct)
            c+=(c-blur(c,1.1)).clip(-27,27)*.52+(c-blur(c,4)).clip(-30,30)*.14
            r,gc,bc=c.transpose(2,0,1)
            warm=((r-bc-20)/56).clip(0,1)
            ochre=warm*((gc-bc-10)/52).clip(0,1)
            dark=((95-r)/64).clip(0,1)
            gloss=orm[:,:,1]
            metal=orm[:,:,2]
            relief=noise*.5
            if key in ('01C','04B'):
                metal[:]=np.maximum(metal,185)
                gloss[:]=np.clip(gloss*.72,52,98)
                c*=np.array([1.06,1.015,.91])
            if key=='01A':
                metal[:]=np.maximum(metal,ochre*134)
                gloss[:]=gloss*(1-.36*ochre)+16
                c+=ochre[:,:,None]*[6,2,-4]
            if key in ('01B','04A'):
                fabric=((r-gc-24)/66).clip(0,1)*(1-ochre)
                v,u=np.indices(noise.shape)
                thread=np.sin((v+u*.28)*2.49)*np.sin((u-.23*v)*1.74)
                relief=relief+fabric*(thread*2.6+grain*.19)
                gloss[:]=gloss*(1-fabric)+fabric*191
                metal[:]*=1-fabric
                c+=fabric[:,:,None]*[7,-1,0]
            if key=='02A':
                gloss[:]=gloss*.85+5
                c+=warm[:,:,None]*[5,0,-1]
            if key=='03A':
                crumb=ochre*.78+warm*.22
                relief+=crumb*(grain*.55+noise*1.7-10*(noise<-1.65))
                gloss[:]=np.maximum(gloss,crumb*191)
                metal[:]*=.12
                c+=crumb[:,:,None]*[5,1,-3]
            if key=='03B':
                gloss[:]=43+noise*2
            if key=='04A':
                relief+=dark*(grain*.36+noise*1.5)
                c+=dark[:,:,None]*[4,5,7]
                # The source GLB references the entire albedo for emission. Isolate only hot, non-red cracks.
                ember=((r-146)/72).clip(0,1)*((gc-41)/51).clip(0,1)*((gc-bc-18)/49).clip(0,1)*((r-gc-36)/52).clip(0,1)
                view=len(g['bufferViews'])
                g['bufferViews'].append({'buffer':0})
                chunks.append(png(ember[:,:,None]*[252,104,24]))
                g['textures'][m['emissiveTexture']['index']]['source']=len(g['images'])
                g['images'].append(dict(name='Embers',bufferView=view,mimeType='image/png'))
                m.pop('extensions',None)
                m['emissiveFactor']=[.76,.43,.1]
            if key=='06':
                relief+=warm*(noise*1.6+grain*.31)
                c+=warm[:,:,None]*[6,1,-4]
                gloss[:]=np.clip(gloss*(1-.25*warm)+dark*26,57,226)
            c+=relief[:,:,None]
            put(ct,c)
        else:
            p['baseColorFactor']=[.39,.79,1,.48]
            m.pop('extensions',None)
            m['alphaMode']='BLEND'
            orm[:,:,1]=54+grain*.38
            orm[:,:,2]=0
            relief=grain*.085
        if 'normalTexture' in m:
            nt=m['normalTexture']
            n=tex(nt)/127.5-1
            dy,dx=np.gradient(relief)
            n[:,:,0]=n[:,:,0]*1.08-dx*.021
            n[:,:,1]=n[:,:,1]*1.08+dy*.021
            n[:,:,2]=np.maximum(n[:,:,2],.32)
            n/=np.linalg.norm(n,axis=2,keepdims=True)
            put(nt,127.5*(n+1))
        orm[:,:,1]+=noise*2.7
        put(rt,orm)
    g['extensionsUsed']=sorted({x for m in g['materials'] for x in m.get('extensions',{})})
    if not g['extensionsUsed']:g.pop('extensionsUsed')
    dump(OUT/'working'/(name+'.glb'),g,chunks)
    print(name,'textures ready',flush=True)
if __name__=='__main__':
    (OUT/'working').mkdir(exist_ok=True,parents=True)
    for i,name in zip([1,2,3,4,6],IDS[1:]):tune(next(SRC.glob(f'Prop_{i:02}_*.glb')),name)
