"""Test non-neighbouring turns of the actual closed coil on both trajectories."""
import json
import numpy as np
from pack_v3 import model,DEST
from export_v3 import playback
from model import N,DT
from geometry import components
from contact import intersects


def test():
    m=model(8)
    triangles=m.f[components(m)[2]]
    ids=np.unique(triangles)
    _,first,rev=np.unique(m.pos[ids],axis=0,return_index=True,return_inverse=True)
    assert len(first)==386
    order=first.argsort().argsort()[rev]
    rings=np.zeros(len(m.pos),int)
    rings[ids]=np.where(order==384,0,np.minimum(63,order//6))
    band=np.minimum(62,rings[triangles].min(1))
    assert np.ptp(rings[triangles],axis=1).max()==1
    groups=[triangles[band==k] for k in range(63)]
    pairs=np.stack(np.triu_indices(63,k=2),axis=1)
    output=[]
    for name,palette in [('close',playback(m,'SoftSpring',np.arange(N)*DT)),('throw',np.load(DEST/'pose08.npz')['skin'])]:
        v=m.deform(palette)
        lo=np.stack([v[:,np.unique(g)].min(1) for g in groups],1)
        hi=np.stack([v[:,np.unique(g)].max(1) for g in groups],1)
        left,right=pairs.T
        overlap=((lo[:,left]<=hi[:,right])&(lo[:,right]<=hi[:,left])).all(2)
        hits=[]
        for j,k in np.argwhere(overlap):
            if intersects(v[j],groups[left[k]],groups[right[k]]):
                hits.append([int(j),int(left[k]),int(right[k])])
        output.append(dict(take=name,non_adjacent_pairs=len(pairs),frames=N,
                           candidates=int(overlap.sum()),hits=hits))
        print(name,'broad',overlap.sum(),'cross',len(hits),'sample',hits[:8])
    (DEST/'turns08.json').write_text(json.dumps(output,indent=2),encoding='utf8')
    return output


if __name__=='__main__':
    test()
