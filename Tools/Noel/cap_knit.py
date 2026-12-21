"""Bake the four original nozzle top faces into one Fair Isle knit draw.
Run after pack.Rig.build. The C optics and all node transforms stay byte-identical.
"""
from pathlib import Path
import json, math, hashlib, struct, io
import numpy as np
from PIL import Image

def knit():
    # Yarn intersections are evaluated at twice the final map resolution.
    # Signed coordinates follow the grain of each ply of the V stitch.
    n=1024
    y,x=np.mgrid[:n,:n].astype('f4')
    x=(x+.5-n*.5)*(33/n)
    y=(y+.5-n*.5)*(39/n)
    rng=np.random.default_rng(122108)
    x+=.03*np.sin(y*.65+x*.4)
    y+=.032*np.sin(x*.7-y*.32)
    H=np.full(x.shape,-3.,'f4')
    tint=np.zeros((*x.shape,3),'f4')
    for over in (0,1,-1):
        j=np.rint(y)+over
        i=np.rint(x)
        u=abs(x-i)
        v=y-j
        # The legs cross beneath the next row at the base and curl over at the crown.
        mid=.227-.113*np.sin(v*1.72)+.025*np.sin(j*.9+i*.6)
        a=(u-mid)/.226
        b=(v+.04)/.78
        d=a*a+(b*b)**2
        t=np.arcsin(a.clip(-1,1))
        ply=np.cos(10*t+v*17+.4*np.sin(i*3.1+j))
        fibre=np.sin(t*37+v*36+i*.31)
        height=np.sqrt((1-d).clip(0,1))-.24*v+.058*ply+.014*fibre-.55*d.clip(1,2)+.55
        m=height>H
        H[m]=height[m]
        # Paired crimson bands, spruce and scarlet diamonds, a small Nordic star.
        I=abs(i);J=abs(j)
        idx=np.zeros(x.shape,'i4')
        idx[((J==8)|(J==14)) & ((i+j)%2==0)]=1
        idx[(J==9)|(J==13)]=2
        idx[(J==11)&(i%4==0)]=3
        idx[(J==10)|(J==12)]=1
        idx[(J==11)&(i%4==2)]=2
        idx[((I%4==2)&(J==16))]=2
        idx[((I%4==0)&(J==17))]=3
        X=abs((i+8)%16-8)
        star=((X+J<=6)&((np.minimum(X,J)<=1)|(abs(X-J)<=1))) | ((X==J)&(X<=4))
        idx[star]=2
        idx[(X+J<=1)|((X==J)&(X==3))]=3
        idx[(X+J==5)&(np.minimum(X,J)==0)]=3
        idx[(X+J==7)&(J<7)]=1
        idx[(X==7)&(J==0)]=3
        colors=np.array([[22,107,67],[46,148,87],[196,38,47],[255,219,148]],'f4')
        tint[m]=colors[idx[m]]
    H+=rng.normal(0,.026,H.shape)
    shade=.85+.24*H+.045*np.cos(x*90+y*28)+rng.normal(0,.04,H.shape)
    base=tint*shade[:,:,None]
    dy,dx=np.gradient(H*.96)
    norm=np.stack([-dx*3.8,dy*3.8,np.ones_like(H)],axis=2)
    norm/=np.linalg.norm(norm,axis=2,keepdims=True)
    def baked(rgb):
        return Image.fromarray(rgb.clip(0,255).astype('u1')).resize((512,512),Image.Resampling.LANCZOS)
    return baked(base),baked(127.5*(norm+1))

def axes(n):
    x,y,z,w=n['rotation']
    return np.array([[1-2*(z*z+y*y),2*(x*y-w*z),2*(x*z+w*y)],
                     [2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],
                     [2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])

def apply(path,report,proof=None):
    blob=path.read_bytes()
    header=struct.unpack_from('<I',blob,12)[0]
    doc=json.loads(blob[20:20+header])
    buf=bytearray(blob[28+header:])
    def load(i):
        a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
        width={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]
        return np.frombuffer(buf,dtype={5126:'<f4',5123:'<u2'}[a['componentType']],
            offset=v.get('byteOffset',0)+a.get('byteOffset',0),count=width*a['count']).reshape(-1,width).copy()
    def view(b):
        buf.extend(bytes(-len(buf)%4))
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=len(b)))
        buf.extend(b)
        return len(doc['bufferViews'])-1
    def add(a,typ):
        a=np.array(a,dtype='<u2' if typ=='SCALAR' else '<f4')
        item=dict(bufferView=view(a.tobytes()),componentType=5123 if typ=='SCALAR' else 5126,
                  count=len(a),type=typ)
        if typ=='VEC3':
            item.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        doc['accessors'].append(item)
        return len(doc['accessors'])-1
    def texture(name,im):
        png=io.BytesIO()
        im.save(png,'PNG')
        doc['images'].append(dict(name=name,mimeType='image/png',bufferView=view(png.getvalue())))
        doc['textures'].append(dict(source=len(doc['images'])-1,sampler=1))
        return {'index':len(doc['textures'])-1}
    nodes={n['name']:n for n in doc['nodes']}
    parts=doc['meshes'][nodes['Batch_CTRL_Hover']['mesh']]['primitives']
    p,=[p for p in parts if doc['materials'][p['material']]['name']=='M_03 Pine']
    pos=load(p['attributes']['POSITION'])
    normal=load(p['attributes']['NORMAL'])
    idx=load(p['indices']).reshape(-1,3)
    take=np.zeros(len(idx),bool)
    uv=np.zeros((len(pos),2))
    for side in ('L_Front','L_Rear','R_Front','R_Rear'):
        jet=nodes['CTRL_Jet_'+side]
        local=(pos-jet['translation'])@axes(jet)
        rim=np.linalg.norm(local[:,[0,2]],axis=1)
        top=(abs(local[:,1]-.336)<.001)&(rim<.108)
        pick=top[idx].all(1)
        assert pick.sum()==26 and not (take & pick).any(),(side,pick.sum())
        take|=pick
        uv[top]=local[top][:,[0,2]]/.216+.5
    assert take.sum()==104
    used,remap=np.unique(idx[take].ravel(),return_inverse=True)
    assert len(used)==112
    p['indices']=add(idx[~take].ravel(),'SCALAR')
    base,bump=knit()
    if proof:
        proof.mkdir(exist_ok=True,parents=True)
        base.save(proof/'PineStitch.png')
        bump.save(proof/'PineNormal.png')
    doc['materials'].append(dict(name="MAT_YuleKnit",doubleSided=True,
        pbrMetallicRoughness=dict(baseColorTexture=texture("PineStitch",base),metallicFactor=0,roughnessFactor=.89),
        normalTexture=dict(**texture("PineNormal",bump),scale=.83)))
    parts.append(dict(material=len(doc['materials'])-1,indices=add(remap.ravel(),'SCALAR'),
                      attributes=dict(POSITION=add(pos[used],'VEC3'),NORMAL=add(normal[used],'VEC3'),
                                      TEXCOORD_0=add(uv[used],'VEC2'))))
    buf.extend(bytes(-len(buf)%4))
    doc['buffers'][0]['byteLength']=len(buf)
    j=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode()
    j+=b' '*(-len(j)%4)
    packed=struct.pack('<4s4I',b'glTF',2,28+len(j)+len(buf),len(j),0x4e4f534a)+j+struct.pack('<II',len(buf),0x004e4942)+buf
    path.write_bytes(packed)
    report['capKnit']=dict(caps=4,triangles=104,addedTriangles=0,maps=[512,512],baseRig=hashlib.sha256(blob).hexdigest())
    report['packed']=hashlib.sha256(packed).hexdigest()
    report['rig']['primitives']+=1
