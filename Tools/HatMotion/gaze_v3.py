"""Four bounded eyelook targets. Fit the existing hemispheres in atlas coordinates."""
import json
import numpy as np
from export_v3 import Writer,DEST,N,read_glb,Hat
from pack_v3 import model,atomic
from drive import vector_rotation,smooth
from model import DT
GAZE=DEST/'gaze'
NAMES=['LookLeft','LookRight','LookUp','LookDown']


def targets(i,p,n,uv):
    pairs=2 if i in (7,9) else 1
    # The Iris atlas is 1024 by 640 per pair. The final 128 pixels of
    # each row are the independent lid shells and must never be rotated.
    tex=uv.astype(float)*[1024,-640*pairs]+[0,640*pairs]
    out=np.zeros((4,len(p),3),'f')
    normals=np.zeros_like(out)
    centers=[]
    masked=np.zeros(len(p),bool)
    for row in range(pairs):
        for col in range(2):
            v=(tex-[512*col+256,640*row+256])/242
            pick=(np.abs(v).max(1)<=1.0001)
            assert pick.sum()>70
            xy=v[pick]
            z=np.sqrt((1-(xy*xy).sum(1)).clip(min=0))
            z[z<.001]=0.
            globe=np.c_[xy,z]
            A=np.c_[np.ones(len(globe)),globe]
            fitted=np.linalg.lstsq(A,p[pick],rcond=None)[0]
            error=np.abs(A@fitted-p[pick]).max()
            assert error<.000002,(i,error)
            centers.append(fitted[0])
            basis=fitted[1:]
            axes=basis/np.linalg.norm(basis,axis=1)[:,None]
            assert np.linalg.det(axes)>.999
            masked|=pick
            for j,d in enumerate([[-1,0,0],[1,0,0],[0,1,0],[0,-1,0]]):
                # Tilt in this particular face's tangent plane, including rolled eyes.
                uvdir=(axes@d)[:2]
                uvdir/=np.linalg.norm(uvdir)
                axis=np.array([-uvdir[1],uvdir[0],0])
                angle=np.deg2rad(20 if j<2 else (9 if i in [3,8] and j==2 else 14))
                # Zero displacement at the socket rim. Inside, move the textured
                # globe along an ellipsoid. Every convex mix remains inside the shell.
                turn=vector_rotation(axis*angle*z[:,None])
                after=np.einsum('vij,vj->vi',turn,globe)
                assert np.abs(np.linalg.norm(after,axis=1)-1).max()<.00001
                assert after[:,2].min()>-.0001
                out[j,pick]=(after-globe)@basis
                nn=np.einsum('vij,vj->vi',turn,n[pick]@axes.T)@axes
                normals[j,pick]=nn-n[pick]
    assert not out[:,~masked].any()
    return out,normals,np.mean(centers,axis=0),masked


def build(i):
    m=model(i)
    w=Writer(m.path)
    mesh,=w.g['meshes']
    count=len(mesh['weights'])
    indices=list(range(count,count+4))
    mesh['weights']+=[0.]*4
    mesh['extras']['targetNames'].extend(NAMES)
    for nd in w.g['nodes']:
        if 'mesh' in nd and 'weights' in nd:
            nd['weights']+=[0.]*4
    for part in mesh['primitives']:
        a=part['attributes']
        p=w.read(a['POSITION'])
        is_eye=w.g['materials'][part['material']]['name']=='MAT_PorcelainEyes'
        if is_eye:
            dp,dn,center,mask=targets(i,p,w.read(a['NORMAL']),w.read(a['TEXCOORD_0']))
            for target in part['targets']:
                assert np.abs(w.read(target['POSITION'])[mask]).max()<1.e-7
        else:
            blank=w.add(np.zeros_like(p),where=34962)
        for j in range(4):
            part['targets'].append(dict(POSITION=w.add(dp[j],where=34962) if is_eye else blank,
                                        NORMAL=w.add(dn[j],where=34962) if is_eye else blank))
    blink=w.g['animations'][0]
    assert blink['name']=='Blink'
    for sm in blink['samplers']:
        base=w.read(sm['output']).reshape(-1,count)
        sm['output']=w.add(np.column_stack([base,np.zeros((len(base),4))]).ravel())
    if i in (5,8):
        from liner import lining
        v,faces=lining(i)
        joints=np.zeros((len(v),4),np.uint8)
        joints[:,0]=int(np.flatnonzero(m.order==0)[0])
        weights=np.zeros((len(v),4),'f')
        weights[:,0]=1
        blank=w.add(np.zeros((len(v),3),'f'),where=34962)
        tone=np.power(v[0,6:9],2.2).tolist()+[1.]
        w.g['materials'].append(dict(name='MAT_CuffLiner',doubleSided=True,pbrMetallicRoughness=dict(
            baseColorFactor=tone,metallicFactor=0.,roughnessFactor=.64)))
        attr=dict(POSITION=w.add(v[:,:3],where=34962),NORMAL=w.add(v[:,3:6],where=34962),
                  JOINTS_0=w.add(joints,where=34962),WEIGHTS_0=w.add(weights,where=34962))
        mesh['primitives'].append(dict(attributes=attr,indices=w.add(faces.ravel().astype('u2'),where=34963),
            material=len(w.g['materials'])-1,targets=[dict(POSITION=blank,NORMAL=blank) for _ in range(count+4)]))
    GAZE.mkdir(exist_ok=True)
    path=GAZE/f'hat_{i}.glb'
    w.save(path)
    b=Hat(i,path)
    assert np.array_equal(m.order,b.order) and np.array_equal(m.w,b.w[:len(m.w)])
    assert np.all(b.w[len(m.w):,0]==1.)
    assert b.blink==[['Blink',4.,count+4]]
    outg,read,_=read_glb(path)
    new=read(outg['animations'][0]['samplers'][0]['output']).reshape(-1,count+4)
    assert np.array_equal(new[:,:count],base) and not new[:,count:].any()
    print('look',i,center.round(4),indices,flush=True)
    return dict(center=center.tolist(),indices=indices)


def weights(center,world,h):
    local=np.linalg.inv(world)@np.c_[h[:,8:11],np.ones(N)][:,:,None]
    relative=local[:,:3,0]-center
    v=relative[:,:2]/np.array([.085,.061])
    amount=np.abs(v).sum(1)
    v/=np.maximum(amount[:,None],1)
    # Distance ramp before grip, held fixation, then an eased return to front.
    distance=np.linalg.norm(h[:,8:11]-world[:,:3,3],axis=1)
    factor=smooth((.43-distance)/.245)
    held=h[:,16]==1
    factor[held]=1.
    factor[h[:,16]>=2]=0.
    v*=factor[:,None]
    for j in range(1,N):
        v[j]=v[j-1]+(v[j]-v[j-1])*(.38 if held[j] else .232)
    return np.stack([-v[:,0],v[:,0],v[:,1],-v[:,1]],axis=-1).clip(0,1)


def attach(m,world,h):
    if m.i==12:
        return
    g,r,_=read_glb(m.path)
    first=0
    for node in g['nodes']:
        if 'mesh' not in node:
            continue
        for part in g['meshes'][node['mesh']]['primitives']:
            a=part['attributes']
            p=r(a['POSITION'])
            if g['materials'][part['material']]['name']=='MAT_PorcelainEyes':
                dp,dn,center,mask=targets(m.i,p,r(a['NORMAL']),r(a['TEXCOORD_0']))
                look=weights(center,world,h)
                for j in range(4):
                    m.morph.append((first+np.flatnonzero(mask),look[:,j],dp[j,mask]))
                m.look=(first+np.flatnonzero(mask),look,dn[:,mask])
                return
            first+=len(p)
    raise ValueError('Missing eye material')


def generate():
    meta=[build(i) for i in range(1,12)]
    atomic(GAZE/'meta.json',json.dumps(meta,indent=2).encode('utf8'))


if __name__=='__main__':
    generate()
