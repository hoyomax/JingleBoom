from pile import *
import datetime,shutil
k=int(sys.argv[1])
data=np.load(OUT/f'pile{k}.npz')
a=data['frames'];prev=np.load(OUT/'pile904.npz')['frames']
contact=json.loads((OUT/'press_supports.json').read_text())
stats=json.loads((OUT/'press_audit.json').read_text())
assert stats['samples']==286 and not stats['crossings']
assert np.allclose(a[95],np.load(OUT/'pile910.npz')['frames'][-1])
def heights(x):
    return np.max(np.stack([(v*x[:,i,None,7:]*rot(x[:,i,3:7])[:,None,1,:]).sum(-1).max(1)+x[:,i,1] for i,v in enumerate(V)],axis=1),1)
def metrics(x):
    y=heights(x)
    return dict(top_m={str(j):round(float(y[j]),6) for j in [0,16,17,18,19,20,23,29,35,42,95]},rise_17_18_mm=round(float(y[18]-y[17])*1000,2),peak_m=round(float(y.max()),5),apex_frame=int(y.argmax()),above_rim_rest_m=round(float(y[-1]-.852322),5))
doc=dict(fps=30,frames=a.round(8).tolist(),trayY=data['trayY'].round(8).tolist())
assert a.shape==(96,18,10) and np.isfinite(a).all()
(OUT/'press_pile.json').write_text(json.dumps(doc,separators=(',',':')))
if not (OUT/'heap_reference_original.json').exists():
    shutil.copyfile(APP/'pile.json',OUT/'heap_reference_original.json')
    shutil.copyfile(OUT/'ready.json',OUT/'heap_reference_ready.json')
shutil.copyfile(OUT/'press_pile.json',APP/'pile.json')
shutil.copyfile(OUT/'press_pile.json',OUT/'pile.json')
ready=dict(version='Heap-reference 1.2m pressure release',built=datetime.datetime.now().isoformat(),asset='opening/pile.json',bake=k,count=18,frames=96,fps=30,impact=17,lidStart=18,firstLaunchClock=42,previous=metrics(prev),current=metrics(a),rim=.852322,rest_top=metrics(a)['top_m']['95'],tray_rest=.595,tray_mesh_height=.164,rest_scale_pct={str(i):round(float((a[-1,i,7]/prev[-1,i,7]-1)*100),2) for i in range(18)},lid_gap_mm={str(j):round(stats['lid_gap_15_21'][3*j-45]*1000,2) for j in [17,18,19]},audit90=stats,support=contact,rest_support_max_mm=max(q[2] for q in contact),notes='Basket and lid 0.75, real metre offsets, 42 frame lid arc. Before launch. Lid gaps are upward vertex rays. Support measured by vertical triangle sweep at rest. This is a staged compression and rebound bake.',sha256={name:hashlib.sha256((APP/name).read_bytes()).hexdigest() for name in ['pile.json','tray.glb']})
(OUT/'ready.json').write_text(json.dumps(ready,indent=2))
print(ready['current'],ready['previous'],ready['rest_scale_pct'],ready['sha256'])
