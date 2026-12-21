"""Export a small rest-surface search set with skin weights. Positions stay in GLB metres."""
import numpy as np
import struct
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'HatMotion'))
from model import Hat

def surface(i,path,writer):
    m=Hat(i,path=path)
    # Include centroids / edge midpoints for broad flat faces. Add a barycentric
    # lattice to large ice facets so their centres can be picked too.
    indices=[np.arange(len(m.pos))[:,None].repeat(3,axis=1)]
    bary=[np.tile([1.,0.,0.],(len(m.pos),1))]
    tri=m.pos[m.f]
    span=np.linalg.norm(tri-np.roll(tri,1,axis=1),axis=2).max(axis=1)
    sizes=np.ceil(span/.013).clip(1,40).astype(int)
    for size in np.unique(sizes):
        if size<=1:continue
        grid=np.array([[a,b,size-a-b] for a in range(size+1) for b in range(size+1-a) if max(a,b,size-a-b)<size])/size
        cur=m.f[sizes==size]
        indices.append(np.repeat(cur,len(grid),axis=0))
        bary.append(np.tile(grid,(len(cur),1)))
    idx=np.vstack(indices)
    bc=np.vstack(bary)
    pts=np.einsum('ij,ijk->ik',bc,m.pos[idx])
    vox=np.rint(pts/.011).astype(int)
    score=np.linalg.norm(pts-vox*.011,axis=1).argsort()
    keep=score[np.unique(vox[score],axis=0,return_index=True)[1]]
    pos=pts[keep]
    weights=np.einsum('ij,ijk->ik',bc[keep],m.w[idx[keep]])
    joints=np.argsort(-weights,axis=1)[:,:4]
    wt=np.take_along_axis(weights,joints,axis=1)
    wt/=wt.sum(axis=1,keepdims=True)
    data=np.column_stack([pos,joints,wt]).astype('<f4')
    writer.write(struct.pack('<13i',len(pos),*m.parent.tolist()))
    writer.write(data.tobytes())
    print(i,'contacts',len(pos),pos.min(axis=0).round(3),pos.max(axis=0).round(3),flush=True)

if __name__=='__main__':
    from pack_winter import source,DEST
    with (DEST/'grip.bin').open('wb') as writer:
        for i in range(1,13):surface(i,source(i),writer)

