"""Approximate space available between box and lid for all sampled orientations."""
from loop_review import *
import numpy as np
m,sk=skin_for(8)
vs=islands(m)
P=m.pos[vs[3]]*1000
r=np.linalg.eigh(np.cov(P.T))[1]
low=(P@r).min(0)-.6
high=(P@r).max(0)+.6
j=np.argsort(m.order)[9]
allpose=np.concatenate([np.linalg.inv(u[:,0])@u[:,j] for u in (sk,skin_for(8,'tap')[1],skin_for(8,'still')[1][:1])])
A=allpose[:,:3,:3]@r
offset=allpose[:,:3,3]*1000
def ceiling(points):
    # first point on the bottom of each tilted bounding box, seen from below
    output=[]
    for start in range(0,len(points),400):
        xz=np.array(points[start:start+400])
        P=np.c_[xz[:,0],np.zeros(len(xz)),xz[:,1]]
        z=np.einsum('ijk,ikl->ijl',P[None,:,:]-offset[:,None,:],A)
        a=A[:,None,1,:]
        a=np.where(abs(a)<1e-7,1e-7,a)
        u=(low-z)/a
        v=(high-z)/a
        lower=np.minimum(u,v).max(-1)
        upper=np.maximum(u,v).min(-1)
        output.extend(np.where(lower<upper,lower,400).min(0))
    return np.array(output)

if __name__=='__main__':
    X=np.arange(-160,161,10)
    Z=np.arange(-140,141,20)
    h=ceiling(np.array([[x,z] for z in Z for x in X])).reshape(len(Z),len(X))
    print('    ',''.join(f'{x:4d}' for x in X))
    for z,r in zip(Z,h):print(f'{z:4d}', ''.join(f'{int(y):4d}' if y<300 else '   -' for y in r))

