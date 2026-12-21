"""Optional removable cloth lining for the two open shells, authored in glTF space."""
import numpy as np
from drive import FIT


def lining(i):
    if i not in (5,8):
        return None
    # Half-dome inset. Covers the test actor's scalp plus hair without a plate below
    # the brim. Recess the rim into the surrounding shell for physical support.
    x,y,z,s = FIT[i-1]
    h = np.linspace(.668, np.pi/2, 13)[:,None]
    a = np.arange(48)[None,:]*np.pi/24
    n = np.stack([np.sin(a)*np.cos(h), np.sin(h)+0*a, np.cos(a)*np.cos(h)],-1)
    r = np.array([.090,.124,.102])
    v = (n*r-[x*.001, .062+y*.001, z*.001])/s
    # Single welded pole.
    v=np.vstack([v[:-1].reshape(-1,3),v[-1,0]])
    n=np.vstack([n[:-1].reshape(-1,3),n[-1,0]])/r
    n/=np.linalg.norm(n,axis=1,keepdims=True)
    j=np.arange(12*48)
    k=j+1-48*((j+1)%48==0)
    pole=len(v)-1
    faces=np.vstack([np.stack([j,k,np.minimum(j+48,pole)],1),
                     np.stack([k,k+48,j+48],1)[:-48]])
    rgb=np.array([.46,.071,.098] if i==5 else [.35,.042,.078])
    return np.column_stack([v,n,np.broadcast_to(rgb,v.shape)]).astype('f'),faces.astype('u4')
