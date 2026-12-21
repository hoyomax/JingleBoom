"""Read back every GLB in the actual app folder. Verify no references to animation or out-of-atlas geometry."""
from pack import *
report=json.loads((out/'ready.json').read_bytes())
assert report['count']==18 and [m['id'] for m in report['items']]==list(range(18))
assert sorted(p.name for p in dest.glob('*.glb'))==sorted(str(i)+'.glb' for i in range(18))
errors=[];nmaterials=0
for i,m in enumerate(report['items']):
    p=dest/m['file'];g,r,h=read_glb(p)
    assert sha(src[i])==m['source_sha256'] and src[i].stem==m['name']
    assert h==m['sha256']==sha(out/p.name)
    assert len(g['nodes'])==len(g['meshes'])==1 and not g.get('animations') and not g.get('skins')
    assert set(g['nodes'][0])=={'mesh','name'}
    assert len(g['materials'])==len(g['meshes'][0]['primitives'])==m['materials']==(2 if i in [5,14] else 1)
    verts=[];count=0;nmaterials+=m['materials']
    for pr in g['meshes'][0]['primitives']:
        a=pr['attributes']
        assert set(a)=={'POSITION','NORMAL','TEXCOORD_0'} and 'targets' not in pr
        xyz,normal,uv=[r(a[k]) for k in ['POSITION','NORMAL','TEXCOORD_0']]
        f=r(pr['indices']).reshape(-1,3)
        assert np.isfinite(np.c_[xyz,normal,uv]).all() and np.min(uv)>=0 and np.max(uv)<=1
        assert np.abs(np.linalg.norm(normal,axis=1)-1).max()<.0001 and f.max()<len(xyz)
        x,y,z=xyz[f].transpose(1,0,2)
        assert np.linalg.norm(np.cross(y-x,z-x),axis=1).min()>1.e-11
        count+=len(f);verts.append(xyz)
    assert count==m['triangles'] and 1000<=count<=2000
    xyz=np.vstack(verts)
    radius=float(np.linalg.norm(xyz[:,[0,2]],axis=1).max())
    errors.append(abs(xyz.max(0)+xyz.min(0)).max()*.5)
    assert radius<=.105 and abs(radius-m['horizontal_radius_m'])<1.e-7
    assert np.ptp(xyz[:,1])<=.235 and np.allclose(np.ptp(xyz,axis=0),m['size_xyz_m'])
    assert np.allclose(np.array(m['offset_xyz_m']),-np.array(m['center_xyz_m'])*m['scale'])
    assert max(errors)<1.e-7
    _,b=read(p)
    sizes=[]
    for im in g['images']:
        v=g['bufferViews'][im['bufferView']]
        tex=Image.open(io.BytesIO(b[v['byteOffset']:v['byteOffset']+v['byteLength']]))
        tex.load()
        assert tex.size in [(256,256),(512,512)]
        sizes.append(list(tex.size))
    assert sizes==m['textures']
    if i in [*range(11),15,16]:assert any('Eyes' in k for k in m['parts'])
result=dict(verified=18,triangles=report['triangles'],materials=nmaterials,max_radius_m=max(m['horizontal_radius_m']for m in report['items']),
    max_height_m=max(m['height_m']for m in report['items']),max_center_error_m=float(max(errors)),total_bytes=report['bytes'],device_tested=False,
    ready_sha256=sha(out/'ready.json'))
print(result)
(out/'validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
