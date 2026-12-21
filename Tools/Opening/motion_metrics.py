"""Measure geometry in the actual desktop replay. Use after running OpeningReplay and contacts."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,'Tools/FXVolume')
from model import rot,read_glb
out=Path('output/OpeningQA')
base=Path('app/src/main/assets/opening')
def points(name):
    g,r,_=read_glb(base/(name+'.glb'))
    return np.vstack([r(x['attributes']['POSITION']) for x in g['meshes'][0]['primitives']])
def transform(P,local):
    return np.einsum('nij,nkj->nki',rot(P[:,3:7]),local[None,:,:]*P[:,None,7:])+P[:,None,:3]
pose=np.fromfile(out/'dense.bin','>f4').reshape(720,21,10).astype(float)
def floor(i):
    return transform(pose[:320,i],points(['body','lid'][i]))[:,:,1].min(axis=-1)
def first(s):return int(np.nonzero(s)[0][0])
b=floor(0);l=floor(1)
p=json.loads((base/'pile.json').read_text());frames=np.array(p['frames'])
h=np.stack([transform(frames[:,i],points('mini/'+str(i)))[:,:,1].max(axis=1) for i in range(18)],axis=-1)
rim=json.loads((base/'drop.json').read_text())['rim']*.75
touch=first(l<.001)
report=dict(hz=90,body_touch_s=(first(b<.001)+1)/90,lid_touch_s=(touch+1)/90,
    floor_low_mm=[b.min()*1000,l.min()*1000],rim_m=rim,
    closed_top_m=h[:17].max(),heap_at_contact_m=h[42].max(),
    heap_rise_at_contact_m=h[42].max()-rim,peak_before_departure_m=h[:43].max(),peak_frame=int(h[:43].max(1).argmax()),
    max_held_shift_mm_per_tick=1000*np.max(np.linalg.norm(np.diff(pose[:50,2:20,:3],axis=0),axis=2)),
    docked_indices=np.where(pose[-1,2:20,7]>.001)[0].tolist())
print(report)
assert abs(report['lid_touch_s']-1.4)<.012
assert report['docked_indices']==list(range(18))
assert report['heap_rise_at_contact_m']>.23
(out/'metrics.json').write_text(json.dumps(report,indent=2))
