"""Two-sided segment / triangle narrow phase. Ignores coplanar tangencies."""
import numpy as np
from geometry import dot


def edges_against_triangles(edge_tri, tris):
    a,b,c=np.moveaxis(tris,1,0)
    u=b-a
    v=c-a
    n=np.cross(u,v)
    plane=dot(edge_tri-a[:,None],n[:,None])
    other=np.roll(plane,-1,1)
    i,j=np.where((plane<0)!=(other<0))
    if not len(i):
        return False
    ratio=plane[i,j]/(plane[i,j]-other[i,j])
    p=edge_tri[i,j]
    hit=p+(edge_tri[i,(j+1)%3]-p)*ratio[:,None]
    e=hit-a[i]
    r=dot(np.cross(e,v[i]),n[i])
    s=dot(np.cross(u[i],e),n[i])
    return bool(np.any((r>=0.)&(s>=0.)&(r+s<=dot(n[i],n[i]))))


def intersects(v, fa, fb):
    """Return whether triangle surfaces cross at any location, excluding coplanar contact."""
    a=v[fa]
    b=v[fb]
    al=a.min(1)
    ah=a.max(1)
    bl=b.min(1)
    bh=b.max(1)
    lo=np.maximum(al.min(0),bl.min(0))
    hi=np.minimum(ah.max(0),bh.max(0))
    if (lo>hi).any():
        return False
    x=np.where(((ah>=lo)&(al<=hi)).all(1))[0]
    y=np.where(((bh>=lo)&(bl<=hi)).all(1))[0]
    if len(x)==0 or len(y)==0:
        return False
    for offset in range(0,len(x),96):
        j=x[offset:offset+96]
        pairs=(ah[j,0,None]>=bl[y,0])&(al[j,0,None]<=bh[y,0])
        pairs&=(ah[j,1,None]>=bl[y,1])&(al[j,1,None]<=bh[y,1])
        pairs&=(ah[j,2,None]>=bl[y,2])&(al[j,2,None]<=bh[y,2])
        ix,iy=np.where(pairs)
        if len(ix):
            ta,tb=a[j[ix]],b[y[iy]]
            if edges_against_triangles(ta,tb) or edges_against_triangles(tb,ta):
                return True
    return False
