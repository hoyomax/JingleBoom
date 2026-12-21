"""Check all default catalogue poses and live transitions in perspective."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,'Tools/FXVolume')
from model import read_glb,rot
out=Path('output/OpeningQA')
assets=Path('app/src/main/assets/opening')
racks=np.fromfile(out/'loop.f32','<f4').reshape(432,18,8).astype(float)
dims=np.array(json.loads((assets/'docks.json').read_text()))
R=rot(racks[:,:,3:7])
center=racks[:,:,:3]+np.einsum('tnij,nj->tni',R,dims[:,:3])*racks[:,:,7:8]
sc=racks[:,:,7:8]/dims[None,:,3:4]
pose=np.concatenate([center,racks[:,:,3:7],np.repeat(sc,3,axis=-1)],axis=-1)
pose.astype('<f4').tofile(out/'carousel.f32')
def verts(i):
    g,read,_=read_glb(assets/f'mini/{i}.glb')
    return np.unique(np.vstack([read(p['attributes']['POSITION']) for p in g['meshes'][0]['primitives']]),axis=0)
metrics={}
P=[verts(i) for i in range(18)]
for angle in [0,13]:
    p=np.radians(angle);c,s=np.cos(p),np.sin(p)
    boxes=[]
    for i,v in enumerate(P):
        a=v@R[:,i].transpose(0,2,1)*sc[:,i,None,:]+center[:,i,None,:]-[0,1.6,0]
        x,y,z=a.transpose(2,0,1)
        xy=np.stack([x,y*c-z*s],axis=-1)/(-y*s-z*c)[:,:,None]
        boxes.append(np.stack([xy.min(1),xy.max(1)],axis=-2))
    b=np.stack(boxes,axis=1)
    print(angle, 'frustum x/y',b[:,:,0].min((0,1)),b[:,:,1].max((0,1)))
    print('vertical fov required',2*np.rad2deg(np.arctan(np.abs(b[:,:,:,1]).max())))
    area=np.prod(b[:,:,1]-b[:,:,0],axis=-1)
    i,j=np.triu_indices(18,1)
    ol=np.maximum(0,np.minimum(b[:,i,1],b[:,j,1])-np.maximum(b[:,i,0],b[:,j,0]))
    ratio=np.prod(ol,axis=-1)/np.minimum(area[:,i],area[:,j])
    for index in [np.arange(0,432,36),np.arange(432)]:
        k,m=np.unravel_index(ratio[index].argmax(),ratio[index].shape)
        print('max box overlap',round(ratio[index[k],m],3),'ids',i[m],j[m],'frame',index[k])
    metrics[str(angle)]={'limits':[b[:,:,0].min((0,1)).tolist(),b[:,:,1].max((0,1)).tolist()],
        'max_box_overlap':float(ratio.max()),'max_stationary_box_overlap':float(ratio[::36].max())}
(out/'carousel.json').write_text(json.dumps(metrics,indent=2))
