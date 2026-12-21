"""Offline positional contact iteration using the actual triangulated surfaces."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from puff import *
from art_seat import tree,ff,shell
lidV,lidF=mesh(ASSET/'lid.glb')
cloth=np.load(AL/'bow.npz')
bow=cloth['keys'];wb=cloth['weights'];lidF=lidF.tolist()
def lid_mesh(t):
    x,R,b,C=lid_pose(t)
    q=lidV+np.einsum('a,aij->ij',mix(wb,t),bow)
    return (q@R.T*.75+x-b)@C
def makeT(p,i):return tree(p,ff[i])
def objects(row,w):
    p=[surface(i,r,w[i]) for i,r in enumerate(row)]
    b=[(v.min(0),v.max(0)) for v in p]
    return p,b,[makeT(v,i) for i,v in enumerate(p)]
def contact(row,w,lp,lid):
    p,b,trees=objects(row,w)
    hits=[]
    for i,a in enumerate(trees):
        if b[i][0][1]<.855:
            k=a.overlap(shell)
            if k:hits.append((i,-1,k))
        if b[i][1][1]>=lp[:,1].min() and b[i][1][0]>=lp[:,0].min():
            k=a.overlap(lid)
            if k:hits.append((i,-2,k))
        for j in range(i):
            if (b[i][0]>b[j][1]).any() or (b[j][0]>b[i][1]).any():continue
            k=a.overlap(trees[j])
            if k:hits.append((i,j,k))
    return p,hits
def key(t):return max(0,min(95,int(t)))
def solve():
    q=np.load(AL/'export.npz')
    T,W=q['frames'],q['weights']*0
    T[:14]=T[13];W[:14]=W[13]
    ideal=T.copy()
    Lp=[lid_mesh(j) for j in range(43)]
    Ltree=[tree(v,lidF) for v in Lp]
    contactScale=np.zeros((96,18,3))
    dp=np.zeros((96,18,3))
    cache={};active=set(range(13,36));fluid=np.array([7,10,8,16,17])
    for it in range(42):
        hits=[];step=np.zeros_like(dp);dq=np.zeros_like(dp)
        for j in sorted(active):
            row=T[j]
            p,H=contact(row,W[j],Lp[j],Ltree[j])
            cache[j]=p
            for i,m,h in H:
                hits.append((j,i,m,len(h)))
                c=np.mean(p[i][F[i][np.array(h[:50])[:,0]]],axis=(0,1))
                size=min(.018,.0012+np.sqrt(len(h))*.00104)
                if m==-1:
                    axis=np.array([row[i,0],0,row[i,2]])
                    norm=axis/max(.001,np.linalg.norm(axis))
                    if j>=24 and i not in [7,10,16,8,17] and c[1]>.753:
                        d=np.array([0,1.,0])-.20*norm
                    else:d=-norm
                    step[j,i]+=d*size
                    dq[j,i]+=np.abs(d)*size*.58
                elif m==-2:
                    # Flight direction of lid normal.
                    d=lid_pose(j)[1][:,1]
                    d[1]=max(.45,d[1]);d/=np.linalg.norm(d)
                    step[j,i]-=d*size*1.27
                    dq[j,i]+=np.abs(d)*size*.6
                else:
                    d=row[i,:3]-row[m,:3]
                    d/=max(.01,np.linalg.norm(d))
                    d[1]*=.92
                    a=.48
                    if i==1 and j<20:a=.08
                    if m==1 and j<20:a=.92
                    step[j,i]+=d*size*a
                    step[j,m]-=d*size*(1-a)
                    dq[j,i]+=size*(.34+np.abs(d)*.76)*(.6+.6*soft[i])
                    dq[j,m]+=size*(.34+np.abs(d)*.76)*(.6+.6*soft[m])
        if it<12 or it%5==0:print(it,len(hits),sorted(hits,key=lambda q:-q[-1])[:3],flush=True)
        if not hits:break
        dp+=step
        contactScale+=dq
        contactScale=np.minimum(.235,contactScale)
        # Smooth changes to the pressure multipliers over neighbouring time samples.
        if it<14:
            dp[12]=dp[13];contactScale[12]=contactScale[13]
            weight=.34 if it<7 else .19
            for arr in [dp,contactScale]:
                arr[13:42]=(1-weight)*arr[13:42]+.5*weight*(arr[12:41]+arr[14:43])
        T[:,:,:3]=ideal[:,:,:3]+dp
        T[:,:,7:]=ideal[:,:,7:]*(1-contactScale)
        if it>=14:active={j for j,i,m,l in hits}
    T[:13]=T[13];W[:13]=W[13]
    tray=np.array([min(surface(i,r,W[j,i])[:,1].min() for i,r in enumerate(row))-.00012 for j,row in enumerate(T)])
    print('max position delta',np.abs(dp).max(),'strain',contactScale.max(),'tray',tray[13:43].round(3))
    np.savez(AL/'plain_base.npz',frames=T,weights=W,trayY=tray-.164)
if __name__=='__main__':solve()
