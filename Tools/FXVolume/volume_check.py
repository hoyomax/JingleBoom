"""Evaluate the bytes that ship, independently of the DCC preview."""
from model import read_glb,rot
from pathlib import Path
from hashlib import sha256
import json, numpy as np
BASE=Path(__file__).resolve().parents[2]
DST=BASE/'app/src/main/assets/volume04'
OUT=BASE/'output/FXVolume/runtime'
def check(index):
    g,r,digest=read_glb(DST/f'{index}.glb')
    assert not any(g.get(key) for key in ('images','textures','cameras'))
    for k,a in enumerate(g['accessors']):
        assert np.isfinite(r(k)).all()
    assert len(g['animations'])==len(g['skins'])==1
    anim=g['animations'][0];skin=g['skins'][0]
    nodes=g['nodes'];names=[node['name'] for node in nodes]
    assert len(set(names))==len(names) and all('-' not in k for k in names)
    assert len(skin['joints'])<=63
    if index!=12:assert all('Gold_'+str(k) in names for k in range(4))
    n=109 if index!=12 else 43
    parent={j:i for i,node in enumerate(nodes) for j in node.get('children',[])}
    curves={}
    for c in anim['channels']:
        s=anim['samplers'][c['sampler']];k=c['target']['node'];path=c['target']['path']
        times=r(s['input']);values=r(s['output']).astype(float)
        assert values.shape[0]==len(times) and (np.diff(times)>0).all()
        assert abs(times-np.arange(len(times))*.04).max()<1e-5
        assert (k,path) not in curves
        curves[k,path]=values[np.arange(n).clip(0,len(times)-1)]
    def matrix(i):
        nd=nodes[i]
        def attr(name,default):
            return curves.get((i,name),np.tile(nd.get(name,default),(n,1)))
        s=attr('scale',[1]*3)
        q=attr('rotation',[0,0,0,1])
        assert s.min()>0 and np.max(abs(np.linalg.norm(q,axis=-1)-1))<1e-4
        out=np.broadcast_to(np.eye(4),(n,4,4)).copy()
        out[:,:3,:3]=rot(q)*s[:,None,:]
        out[:,:3,3]=attr('translation',[0]*3)
        return matrix(parent[i])@out if i in parent else out
    mats=np.stack([matrix(i) for i in skin['joints']],axis=1)
    inv=r(skin['inverseBindMatrices']).astype(float)
    palette=mats@inv
    tris=0;peak=0;extent=0
    for primitive in g['meshes'][0]['primitives']:
        a={k:r(v) for k,v in primitive['attributes'].items()}
        idx=r(primitive['indices'])
        assert len(idx)%3==0 and idx.max()<len(a['POSITION'])
        assert np.abs(np.linalg.norm(a['NORMAL'],axis=1)-1).max()<.0001
        assert a['COLOR_0'].min()>=0 and a['COLOR_0'].max()<=1
        tris+=idx.size//3
        assert (a['WEIGHTS_0'][:,0]==1).all()
        ids=a['JOINTS_0'][:,0]
        assert ids.max()<len(inv)
        for joint in np.unique(ids):
            verts=a['POSITION'][ids==joint]
            points=np.c_[verts,np.ones(len(verts))]
            p=points@palette[:,joint,:3,:].transpose(0,2,1)
            assert np.isfinite(p).all()
            peak=max(peak,float(abs(p).max()))
            assert np.max(np.ptp(p,axis=0))>.001 or names[joint+2].startswith(('Tie','Ring','Fleck'))
            if names[joint+2].startswith('Gold_'):
                bounds=np.ptp(p,axis=1)
                assert bounds[:7].max()<.001 and bounds[-1].max()<.001
                # The first glyph of 一路顺风 really is one horizontal stroke.
                min_height=.03 if index==2 and joint==0 else .068
                assert bounds[55,1]>min_height and bounds[55,0]>.068 and bounds[55,2]>.002
                extent=max(extent,float(bounds[55,1]))
    assert peak<1.6,(index,peak)
    return dict(id=index,sha256=digest,tris=tris,joints=len(inv),keys=n,channels=len(curves),
                maxAbsMetres=round(peak,4),largestGoldLetterHeight=round(extent,4))
if __name__=='__main__':
    rows=[check(i) for i in range(18)]
    assert len(np.fromfile(DST/'heights.bin',dtype='<f'))==12
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'geometry.json').write_text(json.dumps(rows,indent=2))
    print('PASS',len(rows),'GLB',sum(x['keys'] for x in rows),'samples',sum(x['channels'] for x in rows),'TRS channels')
