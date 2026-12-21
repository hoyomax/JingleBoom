"""Validate the app JSON at 90 Hz on displayed meshes, up to the start of flight."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from art_seat import *
data=json.loads((APP/'pile.json').read_text())
frames=np.array(data['frames'],dtype='f')
if '--candidate' in sys.argv:
    frames=np.load(OUT/'pile904.npz')['frames'].round(8).astype('f')
elev=np.array(data['trayY'],dtype='f')
assert frames.shape==(96,18,10) and elev.shape==(96,)
assert frames[:,:,7:].min()>=.1 and frames[:,:,7:].max()<=5 and elev.min()>=-.1 and elev.max()<=.65
assert np.max(np.abs((frames[:,:,3:7]**2).sum(axis=-1)-1))<.0001
def pose(a,j):
    i=int(j);u=j-i;r=a[i]+(a[i+1]-a[i])*u
    q=r[...,3:7]
    q/=np.linalg.norm(q,axis=-1,keepdims=True)
    return r
B,L=(np.array(src[k],dtype='f') for k in ['body','lid'])
lid,lf=mesh(APP/'lid.glb')
cross=[]
for n in range(127):
    t=n/3
    r=pose(frames,t)
    b=pose(B,t)
    u=np.clip((t-23)/19,0,1)
    l=pose(L,t if t<23 else 23+u*10)
    w=np.clip((t-23)/3,0,1)
    lp=(.75*lid@rot(l[3:]).T+.75*l[:3]+[0,.35*np.sin(u*np.pi)**2,0]-(.75+.25*w*w*(3-2*w))*b[:3])@rot(b[3:])
    colliders=[shell,tree(lp,lf.tolist())]
    h=.164+np.interp(t,np.arange(96),elev)
    for i,x in enumerate(r):
        p=V[i]*x[7:]@rot(x[3:7]).T+x[:3]
        body=tree(p,ff[i])
        if p[:,1].min()<h:cross.append([n,i,'tray'])
        for k,c in enumerate(colliders):
            hits=c.overlap(body)
            if hits:cross.append([n,i,k-2,len(hits)])
        colliders.append(body)
print('crossings',cross[:20],flush=True)
(OUT/'audit_90Hz.json').write_text(json.dumps(dict(samples=127,frames=[0,42],fps=90,crossings=cross,colliderId={'-1':'lid','-2':'wall'}),indent=1))
