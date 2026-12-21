from pile import *
import shutil,hashlib,datetime
d=np.load(OUT/'pile904.npz')
x=d['frames']
aud=json.loads((OUT/'audit904.json').read_text())
assert x.shape==(96,18,10) and np.all(np.isfinite(x)) and np.max(abs(np.linalg.norm(x[:,:,3:7],axis=2)-1))<.0001
assert not aud['crossings'] and not aud['outer'] and min(aud['tray'])>=0
detail=json.loads((OUT/'audit_90Hz.json').read_text())
assert not detail['crossings']
assert x[:,:,7:].min()>=.1 and x[:,:,7:].max()<=5
p=dict(fps=30,trayY=d['trayY'].round(8).tolist(),frames=x.round(8).tolist())
(OUT/'pile.json').write_text(json.dumps(p,separators=(',',':')))
shutil.copyfile(OUT/'pile.json',APP/'pile.json')
ready=dict(version="Heap-reference 1.2m",built=datetime.datetime.now().isoformat(),fps=30,count=18,frames=96,firstImpact=17,lidStart=18,peak=int(np.argmax(aud['top'])),firstLaunchClock=42,rim=.852322,max_top=max(aud['top']),rest_top=aud['top'][-1],closed_top=aud['top'][0],tray_mesh_height=.164,tray_rest=.595,scale='Direct metres; apply .75 only to basket/lid. trayY is the offset relative to the existing mesh.',notes='Authored portrait layout with gravity seating on triangle meshes, staged compression, spring recovery, collision projection. BVH tested sampled frames only, before flight. 23..42 lid stretch with 0.35m lift as in GiftFlight.',sha256={name:hashlib.sha256((APP/name).read_bytes()).hexdigest() for name in ['pile.json','tray.glb']},audit='audit904.json',crossings=aud['crossings'],wall_lid=aud['outer'])
ready.update(verify90=detail,changes_mm={"15,16,18,19 id5 dy":.34,"40,41 id4 dy":.43},rest_support_max_mm=.25,contacts='art_supports.json',preview='art_heap.mp4')
(OUT/'ready.json').write_text(json.dumps(ready,indent=2))
print(ready)
