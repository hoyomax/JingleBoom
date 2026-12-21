"""Retain the four game materials and transfer only 02's restored cane + closed hand."""
from detail_material import *
from contact import intersects
import hashlib


def embed(w,binary,name):
    w.blob.extend(b'\0'*(-len(w.blob)%4))
    view=dict(buffer=0,byteOffset=len(w.blob),byteLength=len(binary))
    w.blob.extend(binary)
    w.g['bufferViews'].append(view)
    w.g['images'].append(dict(bufferView=len(w.g['bufferViews'])-1,mimeType='image/png',name=name))
    w.g['textures'].append(dict(sampler=0,source=len(w.g['images'])-1))
    return dict(index=len(w.g['textures'])-1)


def pixels(w,i):
    image=w.g['images'][w.g['textures'][i]['source']]
    buf=w.g['bufferViews'][image['bufferView']]
    a=buf.get('byteOffset',0)
    return w.blob[a:a+buf['byteLength']]


def glaze(w):
    # A scalar scattering weight from the cream-coloured atlas regions. Disallow metal and candy red.
    src=w.g['materials'][0]
    atlas=src['pbrMetallicRoughness']['baseColorTexture']['index']
    img=Image.open(io.BytesIO(pixels(w,atlas))).convert('RGB').resize((1024,1024),Image.Resampling.BOX)
    rgb=np.asarray(img,'f')/255
    lum=np.clip((rgb[:,:,2]-.50)/.235,0,1)*np.clip((rgb[:,:,1]-.59)/.23,0,1)
    lum*=np.clip((.43-np.ptp(rgb,axis=-1))/.22,0,1)
    mask=np.full((1024,1024,4),255,np.uint8)
    mask[:,:,3]=np.rint(255*lum).astype('u1')
    output=io.BytesIO()
    Image.fromarray(mask).save(output,format='PNG',compress_level=7)
    tex=embed(w,output.getvalue(),'VanillaScatterWeight')
    ext='KHR_materials_diffuse_transmission'
    if ext not in w.g['extensionsUsed']:w.g['extensionsUsed'].append(ext)
    for mat in [src,next(q for q in w.g['materials'] if q['name']=='MAT_VanillaGlaze')]:
        info=dict(diffuseTransmissionFactor=.31,diffuseTransmissionColorFactor=[1.,.765,.5])
        if mat is src:info['diffuseTransmissionTexture']=tex
        else:
            mat['pbrMetallicRoughness']['roughnessFactor']=.29
        mat.setdefault('extensions',{})[ext]=info
        mat.setdefault('extras',{})['vanillaScatteringRadiusMm']=[2.8,1.7,.92]


def build():
    old=NEW/'hat_4.glb'
    # Start from the reindexed V3 copy every time; this also resets the grip mapping.
    repack(4)
    w=Writer(old)
    m=Hat(4,old)
    given=next((ROOT/'output/christmas_hats_v2_cartoon/atelier_v7').glob('04_*/*.glb'))
    meta=json.loads((given.parent/'ready.json').read_text(encoding='utf-8-sig'))
    assert meta['glb_sha256']==sha(given)
    v=Hat(4,given)
    donor=Writer(given)
    assert np.allclose(m.inv,v.inv,atol=1e-6) and np.array_equal(m.order,v.order)
    parts=w.g['meshes'][0]['primitives']
    sources=donor.g['meshes'][0]['primitives']
    hand=next(c for c in components(v) if len(c)==1360 and (v.pos[v.f[c],0]<0).all())
    removed=next(c for c in components(m) if len(c)==444)
    prim=parts[0]
    vals=w.read(prim['indices']).reshape(-1,3)
    keep=np.ones(len(vals),bool)
    keep[removed]=False
    ix,faces=np.unique(vals[keep],return_inverse=True)
    faces=faces.ravel().astype('u2')
    count=len(w.read(prim['attributes']['POSITION']))
    def filt(attr):
        return {k:w.add(w.read(a)[ix],where=34962) for k,a in attr.items()}
    parts[0]=dict(attributes=filt(prim['attributes']),indices=w.add(faces,where=34963),
                  targets=[filt(t) for t in prim['targets']],material=0)
    mapping=np.load(NEW/'remap04.npy')
    mapping=np.r_[mapping[ix],mapping[count:]]
    def append(src,material,selected=None):
        triangles=donor.read(src['indices']).reshape(-1,3)
        if selected is not None:triangles=triangles[selected]
        ids,f=np.unique(triangles,return_inverse=True)
        attrs={k:w.add(donor.read(a)[ids],where=34962) for k,a in src['attributes'].items()}
        blank=w.add(np.zeros((len(ids),3),'f'),where=34962)
        parts.append(dict(material=material,attributes=attrs,indices=w.add(f.ravel().astype('u2'),where=34963),
                          targets=[dict(POSITION=blank,NORMAL=blank) for _ in prim['targets']]))
        return len(ids)
    narm=append(sources[0],0,hand)
    candy=next(p for p in sources if donor.g['materials'][p['material']]['name']=='MAT_Peppermint')
    mat=copy.deepcopy(donor.g['materials'][candy['material']])
    atlas=mat['pbrMetallicRoughness']['baseColorTexture']['index']
    mat['pbrMetallicRoughness']['baseColorTexture']=embed(w,pixels(donor,atlas),'T_Mint')
    w.g['materials'].append(mat)
    ncan=append(candy,len(w.g['materials'])-1)
    glaze(w)
    w.save(old)
    b=Hat(4,old)
    n=len(mapping)
    assert np.all(b.w[n:,6]>.9999) and b.blink==m.blink
    assert np.allclose(b.pos[:n],model(4).pos[mapping])
    np.save(NEW/'remap04.npy',np.r_[mapping,np.full(narm+ncan,-1,dtype=int)])
    fa=b.f[(b.f[:,0]>=n)&(b.f[:,0]<n+narm)]
    fc=b.f[b.f[:,0]>=n+narm]
    assert len(fa)==1360 and len(fc)==1400 and intersects(b.pos,fa,fc)
    z=np.load(SOFT/'pose04.npz')
    x=b.deform(z['skin'],z['nose'])
    from geometry import components as parts_of
    body=b.f[parts_of(b)[0]]
    grip=[j for j in range(N) if not intersects(x[j],fa,fc)]
    loose=[j for j in range(N) if not intersects(x[j],fa,body)]
    clip=[j for j in range(N) if intersects(x[j],fc,body)]
    report=dict(donor=v.sha,old_hand_and_cane=444,hand=len(fa),cane=len(fc),total=len(b.f),
                loose_hand=loose,loose_cane=grip,cane_hits_head=clip,bones=12,targets=7,sha256=b.sha)
    print('checks',len(loose),len(grip),len(clip),len(b.f),flush=True)
    atomic(NEW/'cane_check.json',json.dumps(report,indent=2).encode())
    info=json.loads((NEW/'materials.json').read_text())
    info[1].update(output=b.sha,faces=len(b.f),vertices=len(b.pos),donor=v.sha,
                   materials=[ma['name'] for ma in w.g['materials']])
    info[1].pop('max_pos_error_m',None)
    atomic(NEW/'materials.json',json.dumps(info,indent=2).encode())


if __name__=='__main__':build()
