from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pile import *
from mathutils.bvhtree import BVHTree
ff=[f.tolist() for f in F]
def tree(p,f):
    return BVHTree.FromPolygons(p.tolist(),f,all_triangles=True)
v,f=mesh(APP/'body.glb')
shell=tree(v*.75,f.tolist())
def seat(row,height):
    settled=[shell]
    for i in [7,10,13,16,8,17,6,15,12,2,11,9,3,5,0,1,4,14]:
        x=row[i].copy()
        def fit(t):
            p=V[i]*t[7:]@rot(t[3:7]).T+t[:3]
            if p[:,1].min()<height:return None
            obj=tree(p,ff[i])
            if any(obj.overlap(m) for m in settled):return None
            return obj
        best=None;loss=1e6
        rng=np.random.default_rng(51+i)
        for count in range(340):
            r=x.copy()
            if count:
                dev=.018+min(1,count/120)*.052
                r[:3]+=rng.normal(size=3)*dev
                r[7:]*=1-rng.random()*(.15 if i<12 else .22)
            score=np.linalg.norm((r[:3]-x[:3])*[1,1.22,1])+abs(1-r[7]/x[7])*.235
            if score>=loss:continue
            if fit(r):best=r.copy();loss=score
            if loss<.01:break
        if best is None:
            best=x.copy()
            while not fit(best):best[1]+=.012
        r=best
        while fit(r):r[1]-=.008
        for step in [.004,.002,.001,.0005,.00025,.000125]:
            r[1]+=step
            if fit(r):r[1]-=step
        r[1]+=.00022
        row[i]=r
        settled.append(fit(r))
        print(i,np.round(r[:3],3),'d',np.round(r[:3]-x[:3],3),'s',round(r[7]/x[7],2))
    return row
if __name__=='__main__':
    row=np.load(OUT/'pile701.npz')['frames'][95]
    height=.595
    q=seat(row,height)
    np.savez(OUT/'pile702.npz',frames=np.tile(q,(96,1,1)),shelf=.164,trayY=np.full(96,height-.164))
