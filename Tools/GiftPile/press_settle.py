from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from art_seat import *
d=np.load(OUT/'pile1113.npz')
group=[15,12,2,11,9,13]
result=[]
T=d['frames'].copy()
for j in range(13,43):
 row=d['frames'][j]
 pts=[V[i]*r[7:]@rot(r[3:7]).T+r[:3] for i,r in enumerate(row)]
 others=[tree(p,ff[i]) for i,p in enumerate(pts) if i not in group]+[shell]
 v=np.concatenate([pts[i] for i in group]); faces=np.concatenate([F[i]+sum(len(pts[k]) for k in group[:n]) for n,i in enumerate(group)]).tolist()
 def hit(dy):
    m=tree(v-[0,dy,0],faces)
    return any(m.overlap(other) for other in others)
 a=0.;b=.038
 if hit(b):
    for _ in range(8):
        m=(a+b)*.5
        if hit(m):b=m
        else:a=m
    offset=max(0.,a-.00068)
    T[j,group,1]-=offset
    result.append([j,round(float(offset),5)])
T[:13,group,1]-=result[0][1]
print(result)
np.savez(OUT/'pile1114.npz',frames=T,shelf=.164,trayY=d['trayY'])
