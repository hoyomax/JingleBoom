"""Independent, seamless fear cycle plus a short grab-specific struggle."""
import numpy as np
from model import N,DT,affine,rot,load_trace
from drive import smooth,vector_rotation
from pack_v3 import save,model,vertex,quat
from acting_v3 import world_with_grip
from export_v3 import DEST


def cycle(i):
    # Periodic but non-sinusoidal micro-tremor. Distinct phase and speed by style.
    t=np.arange(90)*DT*2*np.pi
    ph=i*1.72
    hz=[6,8,6,7,6,8,7,6,6,5,7,6][i-1]
    tremor=np.sin(hz*t+ph+.31*np.sin(2*t+ph))+.23*np.sin((hz+3)*t)
    nod=np.sin((hz-1)*t+ph*2+.36*np.cos(t))
    side=np.cos((hz+1)*t+ph)
    gain=[.92,1.17,.88,1.21,.98,.62,.95,.55,1.22,.97,1.28,.85][i-1]
    angle=np.deg2rad(np.column_stack([.93*nod,1.43*side,1.78*tremor])*gain)
    shift=np.column_stack([.0026*side,.0019*nod,.0013*tremor])*gain
    return angle,shift


def bank():
    result=np.zeros((12,90,12,7),'<f4')
    result[:,:,:,6]=1
    for i in range(1,13):
        a,d=cycle(i)
        result[i-1,:,0,:3]=d
        result[i-1,:,0,3:]=quat(vector_rotation(a))
    save('fear',result)


def perform(m,skin,world,h):
    k=vertex(m)
    idx=np.arange(N)
    grab=int(np.flatnonzero(h[:,16]==1)[0])
    release=int(np.flatnonzero(h[:,16]==2)[0])
    age=(idx-grab)*DT
    # Approach is computed before applying fear to avoid self-induced oscillations.
    loc=m.pos[k]
    pin=np.einsum('fij,j->fi',world[:,:3,:3],loc)+world[:,:3,3]
    dist=np.linalg.norm(h[:,8:11]-pin,axis=1)
    fear=smooth((.23-dist)/.205)
    fear[grab:]=1.-smooth(age[grab:]/.19)
    # Short irregular struggle: squeeze, twist free, check, try a second time.
    u=np.maximum(0,age)
    attack=smooth(u/.082)*(1-smooth((u-.51)/.34))
    pulse=attack*(.60+.40*np.cos(2*np.pi*(2.14*u-.20)))
    gain=[1.12,1.02,.98,1.15,.94,.72,.86,.61,1.07,.94,1.15,1.14][m.i-1]
    a=2*np.pi*((4.25+.19*(m.i%3))*u-.87*u*u)
    kick=np.sin(a+.24)*pulse*gain
    lean=np.sin(a+.99)*attack*gain
    turn=np.sin(a*.76+.43)*pulse*gain
    struggle=np.deg2rad(np.column_stack([1.8*lean,3.7*turn,3.25*kick]))
    shift=np.column_stack([.002*turn,.0022*kick,.0016*lean])
    angles,dp=cycle(m.i)
    # Runtime can add the distance-driven layer separately to the base bank.
    S=skin[:,np.argsort(m.order)].astype(float)
    root=S[:,0].copy()
    T=affine(vector_rotation(struggle),shift)
    clean=T[:,None]@S
    base=clean[:,0].copy()
    clean[:,0,:3,:3]=base[:,:3,:3]@vector_rotation(angles[idx%90]*fear[:,None])
    clean[:,0,:3,3]=base[:,:3,3]+dp[idx%90]*fear[:,None]
    D=clean[:,0]@np.linalg.inv(base)
    clean[:,1:]=D[:,None]@clean[:,1:]
    world=world_with_grip(h,m,clean,k)
    assert not (fear[release:]!=0).any()
    return clean[:,m.order].astype('f'),world,base.astype('f'),fear


if __name__=='__main__':
    bank()
