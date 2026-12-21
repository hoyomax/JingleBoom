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
cross=[];gap=[];checks=[];group=(15,2,9,11,12,13)
for n in (range(40,140) if "--fast" in sys.argv else range(286)):
    t=n/3
    r=pose(frames,t)
    b=pose(B,t)
    u=np.clip((t-23)/19,0,1)
    l=pose(L,t if t<23 else 23+u*10 if t<42 else min(86,t-9))
    w=np.clip((t-23)/3,0,1)
    lp=(.75*lid@rot(l[3:]).T+.75*l[:3]+[0,.35*np.sin(u*np.pi)**2,0]-(.75+.25*w*w*(3-2*w))*b[:3])@rot(b[3:])
    colliders=[shell,tree(lp,lf.tolist())]
    h=.164+np.interp(t,np.arange(96),elev)
    distance=999;front={}; floor=999
    for i,x in enumerate(r):
        p=V[i]*x[7:]@rot(x[3:7]).T+x[:3]
        if 15<=t<21 and i in (1,4):
            for pt in p[np.argsort(-p[:,1])[:350]]:
                if pt[1]+distance<lp[:,1].min():break
                d=colliders[1].ray_cast(pt,(0.,1.,0.),distance)[3]
                if d is not None:distance=min(distance,d)
        if i in group:front[i]=p
        floor=min(floor,p[:,1].min()-h)
        body=tree(p,ff[i])
        if p[:,1].min()<h:cross.append([n,i,'tray'])
        for k,c in enumerate(colliders):
            hits=c.overlap(body)
            if hits:cross.append([n,i,k-2,len(hits)])
        colliders.append(body)
    for mm in [1.0,1.5,2.,3.,5.,10.]:
        found=False
        for i in group:
            a=tree(front[i]-[0,mm*.001,0],ff[i])
            if any(a.overlap(ob) for idx,ob in enumerate(colliders) if idx-2 not in group and idx!=1):
                found=True;break
        if found:break
    checks.append([n,round(float(floor*1000),4),mm if found else None])
    if 15<=t<21:gap.append(round(float(distance),5))
print('support',max(a[1] for a in checks),max(a[2] or 999 for a in checks),[a for a in checks if not a[2] or a[2]>1.5][:10],flush=True)
(OUT/'press_support90.json').write_text(json.dumps(checks))
print('Lid gaps',gap[::3],flush=True)
print('crossings',cross[:20],flush=True)
(OUT/'press_audit.json').write_text(json.dumps(dict(samples=286,frames=[0,95],lid_gap_15_21=gap,fps=90,crossings=cross,colliderId={'-1':'lid','-2':'wall'}),indent=1))
