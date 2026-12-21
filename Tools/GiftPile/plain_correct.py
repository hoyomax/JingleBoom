"""Continuous-time checks at the target 90 Hz, with smooth corrections to 30 Hz keys."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from alive_audit import *
def correct():
    f=np.load(AL/'plain_base.npz')
    T=f['frames'];W=f['weights'];Y=f['trayY']
    lp={n:lid_mesh(n/3) for n in range(37,109)}
    lid={n:tree(v,lidF) for n,v in lp.items()}
    active=set(range(37,109))
    initial=T.copy()
    for it in range(22):
        hit=[];dp=np.zeros_like(T[:,:,:3]);ds=np.zeros_like(dp)
        for n in sorted(active):
            t=n/3
            row=mix(T,t);row[:,3:7]/=np.linalg.norm(row[:,3:7],axis=1)[:,None]
            p,H=contact(row,mix(W,t),lp[n],lid[n])
            for i,m,h in H:
                hit.append((n,i,m,len(h)))
                mag=min(.005,.0005+np.sqrt(len(h))*.00037)
                d=row[i,:3]-(row[m,:3] if m>=0 else [0,row[i,1],0]);d/=max(.001,np.linalg.norm(d))
                if m==-1:
                    d=-d
                    if t>=24 and i not in [7,10,8,16,17]:d=np.array([0.,1.,0.])
                if m==-2:
                    d=np.array([0.,-1.,0.])
                for j in range(max(13,int(t)-1),min(36,int(t)+3)):
                    k=max(0,1-abs(j-t)/1.6)
                    dp[j,i]+=k*d*mag*(.52 if m>=0 else 1.2)
                    ds[j,i]+=k*mag*(.48+np.abs(d)*1.02)
                    if m>=0:
                        dp[j,m]-=k*d*mag*.52
                        ds[j,m]+=k*mag*(.48+np.abs(d)*1.02)
        print('substep',it,len(hit),hit[:5],flush=True)
        if not hit:break
        T[:,:,:3]+=dp;T[:,:,7:]*=1-ds
        active={max(37,min(108,x)) for n,i,m,c in hit for x in range(n-8,n+9)}
    T[:13]=T[13]
    for j in range(43):
        Y[j]=min(surface(i,r,W[j,i])[:,1].min() for i,r in enumerate(T[j]))-.164-.00135*(j<42)-.00010
    print('final delta',np.max(abs(T-initial)),np.round(Y[13:43]+.164,3))
    np.savez(AL/'plain.npz',frames=T,weights=W,trayY=Y)
if __name__=='__main__':correct()

