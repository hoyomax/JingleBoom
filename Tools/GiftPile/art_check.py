"""Exact mobile mesh BVH audit. Run in Blender background to access mathutils."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pile import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def audit(k):
    B,L=np.array(src['body']),np.array(src['lid'])
    body,bf=mesh(APP/'body.glb')
    lid,lf=mesh(APP/'lid.glb')
    T=np.load(OUT/f'pile{k}.npz')
    A=T['frames'];shelf=float(T['shelf'])
    body*=.75;lid*=.75
    shell=BVHTree.FromPolygons(body.tolist(),bf.tolist(),all_triangles=True)
    ff=[f.tolist() for f in F]
    pairs={}; missed=[];tray=[];outer=[];top=[]
    for j,row in enumerate(A):
        shelf=float(T['shelf']+T['trayY'][j])
        R=rot(row[:,3:7])
        p=[v*row[i,7:]@R[i].T+row[i,:3] for i,v in enumerate(V)]
        trees=[BVHTree.FromPolygons(v.tolist(),f,all_triangles=True) for v,f in zip(p,ff)]
        u=np.clip((j-23)/19,0,1)
        t=j if j<23 else (23+10*u if j<42 else j-9)
        base=int(t)
        l=L[base]*(1-t+base)+L[base+1]*(t-base)
        l[3:]/=np.linalg.norm(l[3:])
        w=np.clip((j-23)/3,0,1)
        lidpts=(lid@rot(l[3:]).T+.75*l[:3]+[0,.35*np.sin(u*np.pi)**2,0]-(.75+.25*w*w*(3-2*w))*B[j,:3])@rot(B[j,3:])
        lidtree=BVHTree.FromPolygons(lidpts.tolist(),lf.tolist(),all_triangles=True)
        tray.append(float(min(v[:,1].min() for v in p)-shelf))
        top.append(float(max(v[:,1].max() for v in p)))
        for i,a in enumerate(trees):
            if a.overlap(shell):outer.append([j,i,'wall'])
            if a.overlap(lidtree):outer.append([j,i,'lid'])
            for h in range(i):
                hit=a.overlap(trees[h])
                if hit:pairs.setdefault(str((i,h)),[]).append([j,len(hit)])
        if j in [0,17,70,95]:
            support=[]
            for i,v in enumerate(p):
                best=(float(v[:,1].min()-shelf),-1)
                for h,w in enumerate(p):
                    if row[h,1]>=row[i,1] or (np.maximum(v.min(0),w.min(0))>np.minimum(v.max(0),w.max(0))+.055).any():continue
                    if trees[i].overlap(trees[h]):best=(0,h);break
                    if best[0]<.00001:continue
                    lo=w.min(0)-min(.06,best[0]);hi=w.max(0)+min(.06,best[0])
                    cand=v[((v>=lo)&(v<=hi)).all(1)]
                    if len(cand):
                        gap=min(trees[h].find_nearest(Vector(x))[3] for x in cand)
                        if gap<best[0]:best=(gap,h)
                support.append([round(best[0]*1000,2),best[1]])
            missed.append([j,support])
            print(j,'support',support,flush=True)
    print(k,'contacts',len(pairs),sum(len(a) for a in pairs.values()),'max',max([b for a in pairs.values() for j,b in a] or [0]),'wall/lid',len(outer),'tray',min(tray),'tops',top[0],max(top),top[-1])
    (OUT/f'audit{k}.json').write_text(json.dumps(dict(crossings=pairs,outer=outer,tray=tray,top=top,support=missed),indent=1))
for k in sys.argv[sys.argv.index('--')+1:]:audit(int(k))

