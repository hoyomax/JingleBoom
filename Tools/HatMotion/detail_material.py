"""Create independent, skinned game copies for the antler lamps and gummy sweets."""
from detail_spring import *
from export_v3 import Writer,read_glb
from geometry import components
from PIL import Image
import io,copy


def gel(name,rgb):
    # Use physically transferable material parameters, plus alpha for the mobile preview path.
    return dict(name='MAT_Gel_'+name,alphaMode='BLEND',doubleSided=False,
        pbrMetallicRoughness=dict(baseColorFactor=rgb+[.76],roughnessFactor=.18,metallicFactor=0),
        extensions=dict(KHR_materials_ior=dict(ior=1.41),
                        KHR_materials_clearcoat=dict(clearcoatFactor=.82,clearcoatRoughnessFactor=.115),
                        KHR_materials_transmission=dict(transmissionFactor=.285),
                        KHR_materials_volume=dict(thicknessFactor=.026,attenuationDistance=.042,
                                     attenuationColor=np.sqrt(np.maximum(rgb,.045)).tolist())))


def repack(i,folder=NEW,art=False):
    src=(folder if art else SOFT)/f'gaze/hat_{i}.glb'
    m=Hat(i,src)
    w=Writer(src)
    parts=w.g['meshes'][0]['primitives']
    p=parts[0]
    f=w.read(p['indices']).reshape(-1,3)
    groups=components(m)
    layers=np.zeros(len(f),int)
    recipes=[]
    idslist=[]
    if i==3:
        bulbs=[k for k,c in enumerate(groups) if len(c)==30 and m.pos[m.f[c],1].mean()>.16]
        assert len(bulbs)==14
        layers[np.concatenate([groups[k] for k in bulbs])]=1
        texture=w.g['materials'][p['material']]['pbrMetallicRoughness']['baseColorTexture']
        im=w.g['images'][w.g['textures'][texture['index']]['source']]
        view=w.g['bufferViews'][im['bufferView']]
        offset=view.get('byteOffset',0)
        atlas=np.asarray(Image.open(io.BytesIO(w.blob[offset:offset+view['byteLength']])).convert('RGB'))
        uv=w.read(p['attributes']['TEXCOORD_0'])
        lamps=[]
        for k in bulbs:
            ix=np.unique(m.f[groups[k]])
            verts=m.pos[ix]
            assert np.ptp(m.w[ix],axis=0).max()<1e-7
            point=verts.mean(0)
            x,y=(uv[ix]%1*np.array(atlas.shape[:2])[::-1]).astype(int).T
            color=np.median(atlas[y,x],axis=0)/255
            joints=np.flatnonzero(m.w[ix[0]])
            offsets=m.inv[joints]@np.r_[point,1]*m.w[ix[0],joints,None]
            lamps.append(dict(xyz=point.tolist(),color=color.tolist(),radius=.00465,
                        joints=joints.tolist(),offsets=offsets.tolist(),side='L' if point[0]<0 else 'R'))
        lamps.sort(key=lambda a:(a['side'],a['xyz'][1]))
        assert sum(l['side']=='L' for l in lamps)==7
        atomic(folder/'antler_lights.json',json.dumps(lamps,indent=2).encode())
        recipes=[dict(name='MAT_AntlerBulbs',doubleSided=True,emissiveFactor=[.45,.45,.45],
                      emissiveTexture=texture,pbrMetallicRoughness=dict(baseColorTexture=texture,
                      metallicFactor=0.,roughnessFactor=.24))]
    else:
        recipes=[gel('Lemon',[1.,.55,.014]),gel('Cherry',[1.,.017,.065]),gel('Lime',[.085,.76,.082])]
        for j,k in enumerate([8,5,6] if art else [8,2,3],1):
            selected=groups[k]
            assert m.pos[m.f[selected],1].mean()>.18
            layers[selected]=j
        extensions=w.g.setdefault('extensionsUsed',[])
        for name in recipes[0]['extensions']:
            if name not in extensions:extensions.append(name)

    def sub(keep,mat,smoothed):
        idx,faces=np.unique(f[keep],return_inverse=True)
        idslist.append(idx)
        faces=faces.ravel().astype('uint16')
        def subset(attrs):
            out={}
            for key,acc in attrs.items():
                a=w.read(acc)[idx].copy()
                if smoothed and key=='NORMAL' and attrs is p['attributes']:
                    # Smooth the original sugar grain, retaining the actual gumdrop silhouette and skinning.
                    pts=m.pos[idx]
                    center=(pts.min(0)+pts.max(0))*.5
                    n=(pts-center)/np.ptp(pts,axis=0)**2
                    n/=np.maximum(1.e-9,np.linalg.norm(n,axis=1,keepdims=True))
                    a=.49*a+.51*n
                    a/=np.maximum(1.e-9,np.linalg.norm(a,axis=1,keepdims=True))
                out[key]=w.add(a,where=34962)
            return out
        return dict(material=mat,attributes=subset(p['attributes']),indices=w.add(faces,where=34963),
                    targets=[subset(t) for t in p['targets']])
    revised=[sub(layers==0,p['material'],False)]
    for j,ma in enumerate(recipes,1):
        revised.append(sub(layers==j,len(w.g['materials']),i==4))
        w.g['materials'].append(ma)
    w.g['meshes'][0]['primitives']=revised+parts[1:]
    if i==4 and art:
        from detail_cane import glaze
        glaze(w)
    dst=folder/f'hat_{i}.glb'
    w.save(dst)
    out=Hat(i,dst)
    seq=np.concatenate([*idslist,np.arange(sum(map(len,idslist)),len(m.pos))])
    assert np.array_equal(np.sort(seq),np.arange(len(m.pos)))
    assert m.blink==out.blink and np.array_equal(m.order,out.order)
    assert np.allclose(m.pos[seq],out.pos) and np.allclose(m.w[seq],out.w)
    assert len(m.f)==len(out.f)
    z=np.load(SOFT/f'pose{i:02}.npz')
    dist=abs(m.deform(z['skin'],z['nose'])[:,seq]-out.deform(z['skin'],z['nose'])).max()
    assert dist<.000001
    np.save(folder/f'remap{i:02}.npy',seq)
    print(i,len(out.f),len(out.pos),dist,out.blink)
    return dict(source=m.sha,output=out.sha,faces=len(out.f),vertices=len(out.pos),morph=out.blink,
                max_pos_error_m=float(dist),materials=[r['name'] for r in recipes])


if __name__=='__main__':
    atomic(NEW/'materials.json',json.dumps([repack(i) for i in [3,4]],indent=2).encode())
