"""Validate the app JSON at 90 Hz on displayed meshes, up to the start of flight."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from art_seat import *
data=json.loads((APP/'pile.json').read_text())
frames=np.array(data['frames'],dtype='f')
elev=np.array(data['trayY'],dtype='f')
if '--' in sys.argv and sys.argv[-1].isdigit():
    source=np.load(OUT/f'pile{sys.argv[-1]}.npz')
    frames=source['frames'].round(8).astype('f')
    elev=source['trayY'].round(8).astype('f')
assert frames.shape==(96,18,10) and elev.shape==(96,)
assert frames[:,:,7:].min()>=.1 and frames[:,:,7:].max()<=5 and elev.min()>=-.1 and elev.max()<=.65
assert np.max(np.abs((frames[:,:,3:7]**2).sum(axis=-1)-1))<.0001
def pose(a,j):
    i=min(94,int(j));u=j-i;r=a[i]+(a[i+1]-a[i])*u
    q=r[...,3:7]
    q/=np.linalg.norm(q,axis=-1,keepdims=True)
    return r
B,L=(np.array(src[k],dtype='f') for k in ['body','lid'])
lid,lf=mesh(APP/'lid.glb')
cross=[];gap=[]
for n in range(45,98):
    t=n/3
    r=pose(frames,t)
    b=pose(B,t)
    u=np.clip((t-23)/19,0,1)
    l=pose(L,t if t<23 else 23+u*10 if t<42 else min(86,t-9))
    w=np.clip((t-23)/3,0,1)
    lp=(.75*lid@rot(l[3:]).T+.75*l[:3]+[0,.35*np.sin(u*np.pi)**2,0]-(.75+.25*w*w*(3-2*w))*b[:3])@rot(b[3:])
    colliders=[shell,tree(lp,lf.tolist())]
    h=.164+np.interp(t,np.arange(96),elev)
    distance=.18;key=-1
    for i,x in enumerate(r):
        p=V[i]*x[7:]@rot(x[3:7]).T+x[:3]
        if i not in (0,1,4,11):continue
        for pt in p[np.argsort(-p[:,1])[:300]]:
            if pt[1]+distance<lp[:,1].min():break
            d=colliders[1].ray_cast(pt-[0,.17,0],(0.,1.,0.),distance+.17)[3]
            if d is not None and d-.17<distance:
                distance=d-.17;key=i
    gap.append([n,round(float(distance*1000),3),key])
print(gap)
(OUT/'press_gap.json').write_text(json.dumps(gap))
