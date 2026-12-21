"""Resolve the grazing hidden parcel at late in-between samples against the exact mesh."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from elastic_solve import *
f=np.load(AL/'final.npz')
T=f['frames'];W=f['weights'];Y=f['trayY']
P0=T.copy()
baseline=T[41,[7,10]].copy()
for i in [7,10]:
    T[41,i]=(T[40,i]+T[42,i])*.5
    T[41,i,3:7]/=np.linalg.norm(T[41,i,3:7])
def test():
    for n in [125,124,123,122,121]:
        j=n/3;l=lid_mesh(j)
        r=mix(T,j)
        r[:,3:7]/=np.linalg.norm(r[:,3:7],axis=1)[:,None]
        p,h=contact(r,mix(W,j),l,tree(l,lidF))
        if h:

            return False
    return True
balanced=T[41,[7,10]].copy()
for d in [0,.0006,.0012,.002,.003,.004,.005,.006,.008,.01,.012,.016,.02]:
    for a in [1,-1,2,-2,3,-3]:
        T[41,[7,10]]=balanced
        T[41,7,abs(a)-1]+=np.sign(a)*d
        if test():break
    if test():break
print('lift',d,a,test(),flush=True)
Y[41]=min(surface(i,r,W[41,i])[:,1].min() for i,r in enumerate(T[41]))-.164-.0012
np.savez(AL/'take.npz',frames=T,weights=W,trayY=Y)

