from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from elastic_solve import *
d=np.load(AL/'take.npz')
T=d['frames'];W=d['weights'];Y=d['trayY']
def poses(n):
    t=n/3;r=mix(T,t);r[:,3:7]/=np.linalg.norm(r[:,3:7],axis=1)[:,None]
    return r,mix(W,t)
def resolve(index):
    tests={}
    for n in range(103,108):
        r,w=poses(n)
        tests[n]=[makeT(surface(i,q,w[i]),i) for i,q in enumerate(r) if i!=index]+[shell]
    def clear():
        for n in [107,106,105,104,103]:
            r,w=poses(n);b=surface(index,r[index],w[index]);o=makeT(b,index)
            if any(o.overlap(other) for other in tests[n]):return False
        return True
    prior=T[35,index,:3].copy()
    for mag in np.arange(.001,.032,.001):
        for q in np.vstack([np.eye(3),-np.eye(3)]):
            T[35,index,:3]=prior+mag*q
            if clear():
                print(index,mag,q)
                return
    raise RuntimeError(str(index))
resolve(4);resolve(7)
Y[35]=min(surface(i,r,W[35,i])[:,1].min() for i,r in enumerate(T[35]))-.164-.0012
np.savez(AL/'take.npz',frames=T,weights=W,trayY=Y)
