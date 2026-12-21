"""Publish the compatible TRS take without modifying any program files or model assets."""
from alive import *
import shutil,datetime
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
d=np.load(AL/'fallback.npz')
a=d['frames'].round(8);ty=d['trayY'].round(8)
doc=dict(fps=30,frames=a.tolist(),trayY=ty.tolist())
assert a.shape==(96,18,10) and ty.shape==(96,) and np.isfinite(a).all() and np.isfinite(ty).all()
assert a[:,:,7:].min()>.1 and a[:,:,7:].max()<5 and ty.min()>-.1 and ty.max()<.65
assert np.abs(np.linalg.norm(a[:,:,3:7],axis=-1)-1).max()<.00001
old=APP/'pile.json'
out=AL/'compatible.json';out.write_text(json.dumps(doc,separators=(',',':')))
assert sha(old) in ['105b1a3ce26ebab761bd61c9f0960b9df0c7d93b682956b47c6b3f383f9976dc',sha(out)]
before=json.loads(old.read_text())
assert doc['frames'][42:]==before['frames'][42:] and doc['trayY'][42:]==before['trayY'][42:]
if not (AL/'before.json').exists():
    shutil.copyfile(old,AL/'before.json')
    shutil.copyfile(OUT/'ready.json',AL/'before_ready.json')
def qa(track):
    stats=json.loads((AL/(track+'_report.json')).read_text())
    assert not stats['collisions'] and min(stats['floor'])>=0 and len(stats['height'])==286
    top=np.array(stats['height'])
    return dict(hz=90,samples=286,intersections=0,rise_s=round((top.argmax()/3-17)/30,4),peak_frame=float(top.argmax()/3),peak_y_m=float(top.max()),rest_y_m=float(top[-1]),top_17_to_36=top[51:109:3].tolist(),lid_gap_17_to_19_mm=stats['lid'][6:13],tray_clearance_min_mm=min(stats['floor']))
report=dict(version='Heap-reference 1.2m single pop',built=datetime.datetime.now().isoformat(),fps=30,count=18,frames=96,impact=17,lidStart=18,firstLaunchClock=42,playback='Existing static miniatures with independent position, nonuniform scale and rotation. No changes to shared code or models.',previous_peak_frame=35,app=qa('fallback'),handoff='Alive/opening + Alive/bind.patch',morph_take=qa('export'),morph_note='Full vertex deformation and pinned cloth require the staged models and 01 integration patch. No headset test. Both collision audits stop applying the physics of the heap to actual gameplay at frame 42 when flight begins.',preview='Alive/SinglePop.mp4',slow='Alive/Detail.mp4',animated='Alive/BasketRelease.glb',sha256={'pile.json':sha(out),'tray.glb':sha(APP/'tray.glb'),'morph_pile.json':sha(ASSET/'pile.json')},bounds='Same app handoff from frame 42. 90Hz BVH intersections against mesh surfaces, before flight. Bow drape differs only on the morph take.')
shutil.copyfile(out,old);shutil.copyfile(out,OUT/'pile.json')
(OUT/'ready.json').write_text(json.dumps(report,indent=2))
print(report['sha256'],report['built'])

