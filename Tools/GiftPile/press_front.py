from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from art_seat import *
d=np.load(OUT/'pile1113.npz')
group=[15,12,2,11,9,13]
result=[]
for j in [0,17,18,21,24,27,30,33,35,38,40,42,95]:
 row=d['frames'][j]
 pts=[V[i]*r[7:]@rot(r[3:7]).T+r[:3] for i,r in enumerate(row)]
 others=[tree(p,ff[i]) for i,p in enumerate(pts) if i not in group]+[shell]
 v=np.concatenate([pts[i] for i in group]); faces=np.concatenate([F[i]+sum(len(pts[k]) for k in group[:n]) for n,i in enumerate(group)]).tolist()
 def hit(dy):
    m=tree(v-[0,dy,0],faces)
    return any(m.overlap(other) for other in others)
 for y in np.arange(.001,.130,.005):
    if hit(y):break
 result.append([j,round(float(y),3)])
print(result)
