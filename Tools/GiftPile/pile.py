"""Runtime geometry, cache and per-seed screening. All local units are metres."""
from pathlib import Path
import sys, json, hashlib, struct, numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'Tools/HatMotion'),str(ROOT/'output/HatLab/_work/lib')]
from model import read_glb,rot
OUT=ROOT/'output/GiftPile'
APP=ROOT/'app/src/main/assets/opening'
src=json.loads((APP/'drop.json').read_text())
def mesh(file):
    g,r,_=read_glb(file)
    p=[];f=[];n=0
    for a in g['meshes'][0]['primitives']:
        q=r(a['attributes']['POSITION'])
        p.append(q)
        f.append(r(a['indices']).astype(int).reshape(-1,3)+n);n+=len(q)
    return np.vstack(p),np.vstack(f)
V,F=map(list,zip(*(mesh(APP/f'mini/{i}.glb') for i in range(18))))
def seed_file(k):return OUT/f'raw{k}.npz'
def motion(k):
    d=np.load(seed_file(k))
    T=d['poses']
    for j in range(1,96):
        q=T[j,:,3:]
        q[(q*T[j-1,:,3:]).sum(1)<0]*=-1
    return T,d['sizes'],d['soft'],d['masses']
def screen(k):
    T,sizes,soft,mass=motion(k)
    R=rot(T[:,:,3:])
    P=T[:,:,:3]
    v=np.hstack([v*sizes[i]@R[:,i].transpose(0,2,1)+P[:,i,None,:] for i,v in enumerate(V)])
    heights=np.max(v[:,:,1],axis=1)
    y=np.max(np.abs(P[-1,:,1]))
    n=R[-1,:12,:,2]
    view=np.array([0,.65,1.45])-P[-1,:12]+[0,.54,0]
    a=(n*view).sum(1)/np.linalg.norm(view,axis=1)
    score=np.maximum(0,a)*np.clip((P[-1,:12,1]-.19)*5,0,1)
    print(k,'faces',np.round(score.sum(),2),np.flatnonzero(score>.35),'top',np.round(heights[[0,17,25,95]],2),'radius',round(np.max(np.linalg.norm(v[:,:,[0,2]],axis=2)),3),'end drift mm',round(np.linalg.norm(P[-1]-P[-7],axis=1).max()*1000,1))
if __name__=='__main__':
    for p in OUT.glob('raw*.npz'):screen(int(p.stem[3:]))

