from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pile import *
from mathutils.bvhtree import BVHTree
ff=[f.tolist() for f in F]
def polish(k):
    data=np.load(OUT/f'pile{k}.npz')
    shelf=float(data['shelf'])
    T=data['frames']
    moves=[]
    order=np.argsort(motion(k-100)[0][:,:,1],axis=-1)
    T[:,:,1]-=data['trayY'][:,None]
    for j,row in enumerate(T):
        settled=[]
        for i in order[j]:
            p=V[i]*row[i,7:]@rot(row[i,3:7]).T+row[i,:3]
            bottom=p[:,1].min()
            minimum=shelf-bottom+.000015
            lo=p.min(0);hi=p.max(0)
            others=[t for low,high,t in settled if (lo[[0,2]]<=high[[0,2]]).all() and (hi[[0,2]]>=low[[0,2]]).all() and lo[1]-.027<high[1]]
            def below(a):
                nonlocal tree
                temp=p.copy()
                temp[:,1]+=a
                tree=BVHTree.FromPolygons(temp.tolist(),ff[i],all_triangles=True)
                return any(tree.overlap(t) for t in others)
            tree=None
            dy=max(0,minimum)
            bad=below(dy)
            if bad:
                a=dy
                b=dy+.00065
                while below(b) and b<.18:b=b*1.85+.0002
                if b>.18:
                    b=dy
                else:
                    for _ in range(5):
                        mid=(a+b)*.5
                        if below(mid):a=mid
                        else:b=mid
                dy=b+.00008
                below(dy)
            elif not (18<=j<48):
                if minimum>-.00015:dy=minimum
                elif minimum>=-.012 and not below(minimum):dy=minimum
                elif others:
                    a=max(-.025,minimum)
                    if below(a):
                        b=dy
                        for _ in range(6):
                            mid=(a+b)*.5
                            if below(mid):a=mid
                            else:b=mid
                        dy=b+.00008
                below(dy)
            row[i,1]+=dy
            moves.append((abs(dy),j,i))
            lo[1]+=dy;hi[1]+=dy
            settled.append((lo,hi,tree))
        if j%24==0:print(k,j,flush=True)
    print('peak',sorted(moves,reverse=True)[:4])
    np.savez(OUT/f'pile{200+k}.npz',frames=T+data['trayY'][:,None,None]*np.eye(10)[1],shelf=shelf,trayY=data['trayY'])
for a in sys.argv[sys.argv.index('--')+1:]:polish(int(a))

