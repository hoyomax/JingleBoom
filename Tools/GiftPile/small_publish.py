from small_tray import *
import shutil
def save(k):
    d=np.load(OUT/f'pile{k}.npz')
    frames=d['frames']
    shelf=float(d['shelf'])
    T,sizes,soft,mass=motion(312)
    assert frames.shape==(96,18,10) and np.isfinite(frames).all()
    assert abs(np.linalg.norm(frames[:,:,3:7],axis=2)-1).max()<.0001 and frames[:,:,7:].min()>.1
    report=json.loads((OUT/f'audit{k}.json').read_text())
    assert not report['outer'],report['outer']
    assert min(report['tray'])>-.0001
    check=dict(seed=12,frames=96,fps=30,shape=list(frames.shape),simulation='Blender 5.3 Bullet convex hull, 12 substeps x 32 iterations, mesh-support compaction, per-axis compliance, triangle refinement',
      gravity_m_s2=9.81,body_impact_frame=17,support_surface_y=shelf,rolled_edge_thickness_m=.012,
      support_glb='opening/tray.glb',support_transform='follow body local transform at unit scale plus trayY offset',
      wall_or_lid_crossings=report['outer'],tray_gap_min_m=min(report['tray']),max_height_m=max(report['top']),rest_top_m=report['top'][-1],
      rest_support_gap_mm=[a for a,b in report['support'][-1][1]],support_ids=[b for a,b in report['support'][-1][1]],
      contact_pairs_with_triangle_crossings_per_frame=sum(len(v) for v in report['crossings'].values()),
      rest_intersection_pairs=[a for a,v in report['crossings'].items() if any(x[0]==95 for x in v)],
      peak_displacement_m=float(np.linalg.norm(np.diff(frames[:,:,:3],axis=0),axis=2).max()),
      notes=['Hat scale is fit[3]/K before load. The six small props use 1.31 to 1.37 times their natural size.',
             'The basket motion is filtered before exciting the passive supports to model a cushioned base. Mesh BVH checks use actual body and lid tracks.',
             'All locations in metres in the body frame. -1 means tray support. Gaps are downward contact estimates. No removal, headset or APK test.'],
      items=[dict(id=i,natural_scale=float(sizes[i]),size_m=(np.ptp(v,axis=0)*sizes[i]).round(4).tolist(),mass_kg=float(mass[i]),compliance=float(soft[i]),max_compression_pct=round(100*(1-float(frames[:,i,7:].min()/sizes[i])),3)) for i,v in enumerate(V)])
    if k==212:
        sup=json.loads((OUT/'supports.json').read_text())
        check['rest_support_gap_mm']=[a[2] for a in sup]
        check['support_ids']=[a[1] for a in sup]
        check['contact_measure']='Upper bound. Move an item vertically toward the next supporting triangle by at most 0.16 mm, or measure its minimum distance to the physical tray.'
        check['trajectory_source']='bake.py seed 12, compact.py 12, polish.py 12, settle.py, audit.py 212'
        check['tray_description']='34-sided red velvet disk, no texture, 136 triangles'
    test=json.loads((OUT/'small_supports.json').read_text())
    check['rest_support_gap_mm']=[item[2] for item in test]
    check['support_ids']=[item[1] for item in test]
    check['contact_measure']='Downward sweep to actual triangle support at frame 95 including lateral neighbours. No centre-height shortcut. -1 denotes the tray.'
    check['backup']='backup12'
    check['tray_y_range']=[float(d['trayY'].min()),float(d['trayY'].max())]
    check['body_and_lid_note']='Use original drop body translation. Multiply relative lid translation by .75. No further geometry scaling on tray or contents.'
    check['source']='small_bake.py 12; small.py 312; small_refine.py 412; small_check.py 612; check_support.py; small_publish.py 612'
    text=json.dumps(dict(fps=30,trayY=d['trayY'].round(8).tolist(),frames=frames.round(8).tolist()),separators=(',',':'))
    (OUT/'pile.json').write_text(text)
    tray=generate(shelf)
    check.update(basket_diameter_m=1.20,rim_m=.852322,body_and_lid_scale=.75,tray_transform='local Y offset from trayY, metres at scale 1',top_above_rim=report['top'][-1]-.852322,peak_above_rim=max(report['top'])-.852322,composition='Independent ballistic releases and damped velvet tray after initial impact')
    check['tray_triangles']=len(mesh(tray)[1])
    check['combined_triangles']=check['tray_triangles']+len(mesh(APP/'body.glb')[1])+len(mesh(APP/'lid.glb')[1])
    assert check['combined_triangles']<=10000
    check['hashes']={}
    for file in [tray,OUT/'pile.json']:
        name='tray.glb' if file==tray else file.name
        if not (APP/name).exists() or (APP/name).read_bytes()!=file.read_bytes():
            shutil.copyfile(file,APP/name)
        check['hashes'][name]=hashlib.sha256((APP/name).read_bytes()).hexdigest()
    check['ready']=True
    (OUT/'ready.json').write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf8')
    print('published',k,shelf,check['max_height_m'],check['rest_support_gap_mm'],check['rest_intersection_pairs'])
if __name__=='__main__':save(int(sys.argv[1]))

