"""Draw list counts, not a benchmark of the target headset."""
from produce import *
from pathlib import Path
import csv
def observe(scene,t,kind):
    scene.draw(t)
    rows=scene.shop.frozen
    glyphs=set(scene.shop.words)
    def tris(seq):return sum((m.count//3)*n for m,n in seq)
    return dict(name=kind,time=t,draws=len(rows),instances=sum(n for m,n in rows),triangles=tris(rows),
        letters=tris([(m,n) for m,n in rows if m in glyphs]),strands=tris([(m,n) for m,n in rows if m is scene.shop.stream]))
def measure():
    results=[]
    for n in range(1,13):
        scene=Stage(288,4,n)
        for t in [1.28,1.85,2.15,2.29,2.45,2.65,2.78,2.88,2.98,3.11,3.35,3.62,3.94,4.11,4.86]:
            results.append(observe(scene,t,str(n).zfill(2)))
        print(n,max(i['triangles'] for i in results if int(i['name'])==n),flush=True)
        scene.c.release()
    with (OUT/'review'/'pc-draws.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=results[0]);w.writeheader();w.writerows(results)
if __name__=='__main__':measure()
