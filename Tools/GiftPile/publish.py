from tray import *
import shutil
def save(k):
    d=np.load(OUT/f'pile{k}.npz')
    frames=d['frames']
    shelf=float(d['shelf'])
    T,sizes,soft,mass=motion(k%100)
    assert frames.shape==(96,18,10) and np.isfinite(frames).all()
    assert abs(np.linalg.norm(frames[:,:,3:7],axis=2)-1).max()<.0001 and frames[:,:,7:].min()>.1
    report=json.loads((OUT/f'audit{k}.json').read_text())
    assert not report['outer'],report['outer']
    assert min(report['tray'])>-.0001
    check=dict(seed=k%100,frames=96,fps=30,shape=list(frames.shape),simulation='Blender 5.3 Bullet convex hull, 12 substeps x 32 iterations, mesh-support compaction, per-axis compliance, triangle refinement',
      gravity_m_s2=9.81,body_impact_frame=17,support_surface_y=shelf,rolled_edge_thickness_m=.018,
      support_glb='opening/tray.glb',support_transform='same parent, position, rotation and scale as body.glb',
      wall_or_lid_crossings=report['outer'],tray_gap_min_m=min(report['tray']),max_height_m=max(report['top']),rest_top_m=report['top'][-1],
      rest_support_gap_mm=[a for a,b in report['support'][-1][1]],support_ids=[b for a,b in report['support'][-1][1]],
      contact_pairs_with_triangle_crossings_per_frame=sum(len(v) for v in report['crossings'].values()),
      rest_intersection_pairs=[a for a,v in report['crossings'].items() if any(x[0]==95 for x in v)],
      peak_displacement_m=float(np.linalg.norm(np.diff(frames[:,:,:3],axis=0),axis=2).max()),
      notes=['Hat scale is fit[3]/K before load. The six small props use 1.40 to 1.50 times their natural size.',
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
    text=json.dumps(dict(fps=30,frames=frames.round(8).tolist()),separators=(',',':'))
    (OUT/'pile.json').write_text(text)
    tray=generate(shelf)
    check['tray_triangles']=len(mesh(tray)[1])
    check['combined_triangles']=check['tray_triangles']+len(mesh(APP/'body.glb')[1])+len(mesh(APP/'lid.glb')[1])
    assert check['combined_triangles']<=10000
    check['hashes']={}
    for file in [tray,OUT/'pile.json']:
        shutil.copyfile(file,APP/file.name)
        check['hashes'][file.name]=hashlib.sha256((APP/file.name).read_bytes()).hexdigest()
    check['ready']=True
    (OUT/'ready.json').write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf8')
    print('published',k,shelf,check['max_height_m'],check['rest_support_gap_mm'],check['rest_intersection_pairs'])
if __name__=='__main__':save(int(sys.argv[1]))

