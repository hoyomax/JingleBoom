"""Independent binary glTF review. Writes only V7 manifests, never the inputs."""
import sys,io,json,hashlib
from pathlib import Path
from PIL import Image
from audit import parse,array,check,validate,ROOT
import numpy as np
from pile_verify import doc,sha
OUT=ROOT/'atelier_v7'
def inspect(folder):
    name=folder.name;i=int(name[:2])
    report=json.loads((folder/'validation.json').read_text('utf-8'))
    file=folder/(name+'.glb')
    base=ROOT/report['source'];src=base.with_suffix('.glb')
    assert sha(file)==report['glb_sha256'] and sha(folder/base.name)==report['blend_sha256']
    assert report['roundtrip'] and report['eye_and_rig_match'] and sha(src)==report['source_sha256']
    v=validate(file,i);prev=check(src,i);now=check(file,i)
    for key in ['targets','protected','animation','bones','bind','eye_maps','nose']:
        assert prev[key]==now[key],(i,key)
    m,b=parse(file)
    assert len(m['meshes'])==len(m['skins'])==1
    assert not any('uri' in z for z in m['images'])
    for im in m['images']:
        view=m['bufferViews'][im['bufferView']];offset=view.get('byteOffset',0)+8
        Image.open(io.BytesIO(b[offset:offset+view['byteLength']])).verify()
    positions=[];descriptions={}
    for prim in m['meshes'][0]['primitives']:
        mat=m['materials'][prim['material']];a=prim['attributes']
        indices=array(m,b,prim['indices']).ravel()
        xyz=array(m,b,a['POSITION']);norm=array(m,b,a['NORMAL'])
        assert len(indices)%3==0 and indices.max()<len(xyz)
        assert np.isfinite(norm).all() and np.all(np.isfinite(xyz))
        for x in prim.get('targets',[]):
            assert np.isfinite(array(m,b,x['POSITION'])).all()
        if 'TEXCOORD_0' in a:assert np.isfinite(array(m,b,a['TEXCOORD_0'])).all()
        if mat['name']=='MAT_CurlyTips':assert mat['alphaMode']=='MASK' and mat['doubleSided']
        if mat['name'].startswith(('MAT_Ice','MAT_Thermo')):
            weights=array(m,b,a['WEIGHTS_0']);joints=array(m,b,a['JOINTS_0'])
            names=[m['nodes'][k]['name'] for k in m['skins'][0]['joints']]
            assert (joints[weights>0]==names.index('hat_root')).all()
        if mat['name']=='MAT_ThermoRed':red=xyz
        descriptions[mat['name']]=int(indices.size//3)
        positions.append(xyz)
    if i==1:
        assert sha(folder/'layout.json')==sha(base.parent/'layout.json')
        layout=json.loads((folder/'layout.json').read_text())
        assert len(layout['lights'])==15 and len(layout['balls'])==3
        for prop in layout['balls']:
            ball=folder/prop['asset'];mb,bb=parse(ball)
            assert len(mb['nodes'])==1 and not any(k in mb['nodes'][0] for k in ['rotation','scale','translation','matrix'])
            prim=mb['meshes'][0]['primitives'][0]
            ps=np.unique(array(mb,bb,prim['attributes']['POSITION']),axis=0)
            # Least-squares centre for the swept pendant sphere.
            solution=np.linalg.lstsq(np.c_[ps*2,np.ones(len(ps))],(ps**2).sum(1),rcond=None)[0]
            delta=abs(float(np.linalg.norm(solution[:3]))-prop['length'])
            print('ball',ball.name,'anchor length error in mm',round(1000*delta,5))
            assert delta<.00026
    if i==6:
        assert sha(folder/'thermo.json')==sha(base.parent/'thermo.json')
        temp=json.loads((folder/'thermo.json').read_text())
        a,z,s=[np.array(temp[k+'_xyz']) for k in ['base','zero','full']]
        assert temp['full_celsius']==40
        h=(red-a)@((s-a)/np.linalg.norm(s-a))
        assert h.min()>-1e-7 and abs(h.max()-np.linalg.norm(z-a))<1e-7
        assert np.linalg.norm(np.unique(red[abs(h-h.max())<1e-7],axis=0).mean(0)-z)<1e-7
    if i==3:assert now['nose']['closed']
    if i==2:
        assert sha(folder/'mouth_loops.json')==sha(base.parent/'mouth_loops.json')
    for n in ['hero','rear','detail','face','before/hero','before/face','before/detail']:
        with Image.open(folder/(n+'.png')) as im:im.verify()
    report.update(primitives=descriptions,offline_checks=True)
    doc(folder/'validation.json',report)
    print(i,report['triangles'],report['megabytes'],'OK',flush=True)
    return report
def entire():
    folders=sorted(OUT.glob('??_*'))
    assert len(folders)==11
    models=[inspect(p) for p in folders]
    assert sum(z['eyes'] for z in models)==24
    return models
if __name__=='__main__':
    if len(sys.argv)>1:
        for i in sys.argv[1:]:inspect(next(OUT.glob(f'{int(i):02}_*')))
    else:entire()
