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
    for i in [7,10,16,8,17,6,15,2,11,12,9,3,5,0,1,4,14,13]:
        x=row[i].copy()
        def fit(t):
            p=V[i]*t[7:]@rot(t[3:7]).T+t[:3]
            if p[:,1].min()<height:return None
            obj=tree(p,ff[i])
            if any(obj.overlap(m) for m in settled):return None
            return obj
        best=None;loss=1e6
        rng=np.random.default_rng(51+i)
        for count in range(240):
            r=x.copy()
            if count:
                dev=.008+min(1,count/220)*.035
                r[:3]+=rng.normal(size=3)*dev
                r[7:]*=1-rng.random()*(.045 if i in [2,15,11,12] else .082)
            score=np.linalg.norm((r[:3]-x[:3])*[1,1.22,1])+abs(1-r[7]/x[7])*.46
            if score>=loss:continue
            if fit(r):
                # Avoid shoving the side props to the bottom of the basket.
                if i in [0,1,4,13,14,5,17] and fit(r-[0,.065,0,0,0,0,0,0,0,0]):continue
                best=r.copy();loss=score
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
    row=np.load(OUT/'pile904.npz')['frames'][95].copy()
    factor=np.array([1.105,1.043,1.107,1.07,1.083,1.075,1.045,1.00,1.025,1.096,1.00,1.124,1.172,1.23,1.16,1.19,1.39,1.15])
    row[:,7:]*=factor[:,None]
    row[:,:3]+=np.array([[-9,47,-6],[12,51,6],[-6,32,2],[-10,50,-5],[12,53,33],[-8,48,-7],[-9,15,1],[0,0,0],[0,5,0],[5,28,-5],[0,0,0],[10,37,0],[9,12,0],[0,0,0],[0,60,-8],[1,16,-2],[0,39,0],[0,15,0]])*.001
    row[13,:3]=[.200,1.077,.10]
    row[17,:3]=[-.075,1.025,-.078]
    row[17,7:]*=1.18
    row[0,:3]=[-.101,1.233,.039]
    row[2,:3]=[-.216,1.031,.307]
    row[16,:3]=[-.105,.718,.245]
    row[15,:3]=[.004,.906,.348]
    row[4,:3]=[.371,1.231,-.119]
    row[6,:3]=[-.323,.982,.071]
    height=.595
    q=seat(row,height)
    np.savez(OUT/'pile910.npz',frames=np.tile(q,(96,1,1)),shelf=.164,trayY=np.full(96,height-.164))
