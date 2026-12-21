import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from elastic_solve import *
for j in range(18,34):
    l=lid_mesh(j);lid=tree(l,lidF)
    hits=[]
    for i,p in enumerate(hero):
        v=V[i]*p[7:]@rot(p[3:7]).T+p[:3]
        if v[:,1].max()<l[:,1].min():continue
        if not makeT(v,i).overlap(lid):continue
        steps=[]
        for d in [[0,-1,0],[0,0,1],[-1,0,0]]:
            for m in range(1,36):
                if not makeT(v+np.array(d)*m*.01,i).overlap(lid):break
            steps.append(m)
        hits.append([i,steps])
    print(j,hits,flush=True)
