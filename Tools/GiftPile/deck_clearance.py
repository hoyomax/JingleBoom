"""Exact sphere-to-triangle distance against the real moving launcher including both sides of its hatch."""
from pathlib import Path
import json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Tools/FXVolume'))
from model import read_glb
import hashlib
A=ROOT/'app/src/main/assets'
D=A/'launcher'
P=ROOT/'output/GiftPile/LeftDeck'
glb=D/'HOYO-BooM.glb'
g,r,_=read_glb(glb)
nodes=g['nodes']
channels={}
for c in g['animations'][0]['channels']:
    part=c['target']['node'];prop=c['target']['path']
    v=r(g['animations'][0]['samplers'][c['sampler']]['output'])
    channels[part,prop]=np.array(v,dtype=float)
path=channels[35,'translation']
def interp(values,f):
    j=int(f)-1;a=f-int(f)
    return values[j]*(1-a)+values[j+1]*a
def points(i,f,parent=None):
    n=nodes[i]
    def sample(k,d):
        v=channels.get((i,k))
        return interp(v,f) if v is not None else np.array(n.get(k,d))
    t=sample('translation',[0.,0.,0.])
    q=sample('rotation',[0,0,0,1.]);x,y,z,w=q/np.linalg.norm(q)
    M=np.eye(4);M[:3,3]=t
    M[:3,:3]=[[1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w],[2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w],[2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y]]
    M[:3,:3]*=sample('scale',[1,1,1])
    if parent is not None:M=parent@M
    if 'mesh' in n:
        for p in g['meshes'][n['mesh']]['primitives']:
            pos=r(p['attributes']['POSITION'])
            if p.get('targets'):pos=pos+r(p['targets'][0]['POSITION'])*float(np.ravel(sample('weights',[0]))[0])
            yield i,(pos@M[:3,:3].T+M[:3,3])[r(p['indices']).reshape(-1,3)]
    for child in n.get('children',[]):yield from points(child,f,M)
def squared(p):return (p*p).sum(1)
def dist(tris,c):
    # Safe pruning only by lower bound against per-triangle AABBs.
    g=np.maximum(0,np.maximum(tris.min(1)-c,c-tris.max(1)))
    keep=squared(g)<.105**2
    if not keep.any():return .105
    a,b,k=(tris[keep]-c).transpose(1,0,2)
    dot=lambda u,v:(u*v).sum(1)
    def edge(v,w):
        d=w-v;t=np.clip(-dot(v,d)/np.maximum(1e-22,squared(d)),0,1)
        return squared(v+t[:,None]*d)
    normal=np.cross(b-a,k-a);den=squared(normal)
    inside=(dot(np.cross(a,b),normal)>=0)&(dot(np.cross(b,k),normal)>=0)&(dot(np.cross(k,a),normal)>=0)&(den>1e-22)
    return float(np.sqrt(np.minimum.reduce([edge(a,b),edge(b,k),edge(k,a),np.where(inside,dot(a,normal)**2/np.maximum(1e-22,den),1.)]).min()))
def scan():
    gaps=[]
    # 90 Hz equivalent to real 30fps source and denser for sped up playback. Playback derivatives <= 125 fps.
    for f in np.arange(67.,139.02,.2):
        c=interp(path,f)
        body=[];lid=[]
        for child in nodes[40]['children']:
            if child==35:continue
            for idx,tris in points(child,f):
                (lid if child==2 else body).append(tris)
        gaps.append((f,dist(np.vstack(body),c),dist(np.vstack(lid),c)))
    return np.array(gaps)
if __name__=='__main__':
    gaps=scan()
    np.save(P/'gaps.npy',gaps)
    close=gaps[(gaps[:,0]>=88)&(gaps[:,0]<=114)]
    clearance=float(gaps[:,1:].min())
    rad=min(.035,clearance-.006)
    print('wall/min, hatch/min, hatch/closing, fitted sphere (mm)',gaps[:,1].min()*1000,gaps[:,2].min()*1000,close[:,2].min()*1000,rad*1000)
    assert rad>.025
    sizes=[];report=[]
    for i in range(18):
        p=A/'opening/mini'/f'{i}.glb'
        h,rr,_=read_glb(p)
        assert len(h['nodes'])==1 and not h.get('animations') and not any(k in h['nodes'][0] for k in ['matrix','translation','rotation','scale'])
        x=np.concatenate([rr(m['attributes']['POSITION']) for m in h['meshes'][0]['primitives']]).astype(float)
        R=np.linalg.norm(x,axis=1).max()
        sizes.append(rad/R)
        # A ball is convex. If vertices fit, every point in the triangle fits for arbitrary rotations.
        report.append(dict(id=i,vertices=len(x),radius_mm=R*1000,fit_scale=rad/R,min_gap_mm=(clearance-rad)*1000,hash=hashlib.sha256(p.read_bytes()).hexdigest()))
    proof=dict(source_sha256=hashlib.sha256(glb.read_bytes()).hexdigest(),sample_count=len(gaps),frame_range=[67,139],frame_step=.2,fit_radius_mm=rad*1000,minimum_wall_gap_mm=(gaps[:,1].min()-rad)*1000,minimum_closing_lid_gap_mm=(close[:,2].min()-rad)*1000,minimum_lid_gap_mm=(gaps[:,2].min()-rad)*1000,guarantee='Rigid opening/mini meshes after capture, original clip 67 to 139. Lower bounds. No free-hand tracking or compositor checks.',payloads=report)
    (P/'clearance.json').write_text(json.dumps(proof,indent=2))
    (D/'parcel.bin').write_bytes(np.asarray(sizes,dtype='>f4').tobytes()+path.astype('>f4').tobytes())
    (P/'parcel.json').write_text(json.dumps(dict(sizes=sizes,points=path.tolist()),separators=(',',':')))

