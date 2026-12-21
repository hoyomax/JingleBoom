"""Bake minimal lateral separation during unstacking, using actual rotated GLBs.
Input is the reference PC replay without exit offsets. Avoid any device collision queries.
"""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,'Tools/FXVolume')
from model import read_glb,rot
assets=Path("app/src/main/assets/opening")
out=Path("output/OpeningQA")
frames=[]
with (out/'base.bin').open('rb') as f:
    for j in range(240):
        pose=np.fromfile(f,'>f4',210).reshape(21,10)
        for _ in range(2):f.seek(int(np.fromfile(f,'>i4',1)[0])*4,1)
        if 41<=j<=133:frames.append(pose[2:20])
a=np.stack(frames).astype('d')
x=a[:,:,:3].copy()
x[:,:,2]+=1.23
times=np.arange(len(x))/30.
last=np.asarray(json.loads((assets/'pile.json').read_text())['frames'][-1])
rank=np.argsort(np.argsort(-last[:,1],kind='stable'),kind='stable')
age=times[:,None]-rank*.094
k=np.arange(110)
v=(k+.5)/len(k)
r=(1-v*v)**.5
directions=np.vstack([np.eye(3),np.stack([np.cos(k*2.39996)*r,v,np.sin(k*2.39996)*r],axis=-1)])
D=np.r_[directions,-directions].astype('f')
rotations=rot(a[:,:,3:7])
ext=np.zeros((*a.shape[:2],len(D)))
for i in range(18):
    g,read,_=read_glb(assets/f'mini/{i}.glb')
    p=np.vstack([read(prim['attributes']['POSITION']) for prim in g['meshes'][0]['primitives']])
    # Repeated orientations in the pile have the same support function.
    P=np.unique(p,axis=0)
    for j in range(len(a)):
        if j and np.allclose(a[j,i,3:],a[j-1,i,3:],atol=1e-6):ext[j,i]=ext[j-1,i];continue
        pts=(P*a[j,i,7:])@rotations[j,i].T
        ext[j,i]=(pts.astype('f')@D.T).max(axis=0)
I,K=np.triu_indices(18,1)
def smooth(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)
w=smooth(age/.25)*smooth((1.32-age)/.35)
f,i0=np.where((np.linalg.norm(x[:,I]-x[:,K],axis=2)<.62)&((w[:,I]+w[:,K])>0))
i=I[i0]; k=K[i0]
limits=ext[f,i]+np.roll(ext[f,k],len(directions),axis=-1)
gap=(.017*smooth((np.maximum(age[f,i],age[f,k])-.08)/.19))[:,None]
limits+=gap
# Distances at rest can be smaller than convex-hull distances (hollow hats).
d0=x[f,k]-x[f,i]
pen0=limits-np.einsum('ab,kb->ak',d0,D)
blend=smooth(np.maximum(age[f,i],age[f,k])/.19)
def solve():
    offsets=np.zeros_like(x)
    previous=0
    for step in range(144):
        delta=offsets[f,k]-offsets[f,i]
        pen=pen0-np.einsum('ab,kb->ak',delta,D)
        ix=np.argmin(pen,axis=1)
        d=pen[np.arange(len(ix)),ix]
        depth=np.clip(d,0,.09)*blend
        mass=w[f,i]+w[f,k]
        corr=D[ix]*(depth/np.maximum(mass,.12))[:,None]
        corr*=.72
        add=np.zeros_like(offsets)
        np.add.at(add,(f,i),-corr*w[f,i,None])
        np.add.at(add,(f,k),corr*w[f,k,None])
        offsets+=add
        # Regularize adjacent time samples. Lock the supported and docked ends.
        for z in range(3 if step<105 else 1):
            offsets[1:-1]=offsets[1:-1]*.56+.22*(offsets[:-2]+offsets[2:])
            offsets*=np.minimum(1,w[:,:,None]*12)
        offsets*=.994
        # Never push a piece out through the wall. Permit lateral motion above the lip.
        y=x[:,:,1]+offsets[:,:,1]
        bound=.005+.25*smooth((y-.80)/.32)
        offsets[:,:,[0,2]]*=np.minimum(1,bound/(np.linalg.norm(offsets[:,:,[0,2]],axis=2)+1e-7))[:,:,None]
        offsets[:,:,1]=np.clip(offsets[:,:,1],-.12*smooth((x[:,:,1]-.99)/.23),.22)
    print('max correction m',np.abs(offsets).max(axis=(0,1)), 'max delta',np.max(np.linalg.norm(np.diff(offsets,axis=0),axis=2)))
    return offsets
offs=solve()
# 30 Hz sampling, first row exactly at the start of the cascade.
rows=offs.copy()
# At each unhook the item moves through a curved gap, not just straight up.
# Constraints for the pressed 1.2m pile, in metres relative to basket yaw.
def unhook(item, displacement):
    age_i=age[:,item]
    envelope=smooth(age_i/.055)*(1-smooth((age_i-.135)/.18))
    rows[:,item]+=envelope[:,None]*np.asarray(displacement)
unhook(1,[-.008,-.004,.004])
unhook(0,[.002,.001,-.004])
unhook(9,[.003,.001,.001])
unhook(6,[-.003,.001,.003])
unhook(10,[-.005,.002,0.])
unhook(16,[.008,.003,-.023])
rows[0]=rows[-1]=0
(assets/'exit.json').write_text(json.dumps(rows.reshape(-1,54).round(6).tolist(),separators=(',',':')))
