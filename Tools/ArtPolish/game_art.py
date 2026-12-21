"""Package validated game resources. Staging and Android copies are checked separately."""
from pathlib import Path
import sys, json, hashlib, shutil, zipfile, io
import numpy as np
from throws_pbr import OUT,ROOT,IDS,SRC
sys.path.insert(0,str(ROOT/'Tools/HatMotion'))
from model import Hat,read_glb
from PIL import Image
A=ROOT/'app/src/main/assets'
D=ROOT/'output/christmas_hats_v2_cartoon/selected_v8'
W=D/'winter'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def doc(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
def snapshot():
    path=OUT/'pre_game.zip'
    if path.is_file():return
    with zipfile.ZipFile(path.with_suffix('.tmp'),'w') as z:
        for f in [*A.glob('santa_hat.glb'),*A.glob('hat_color_*'),*A.glob('hats/*.glb'),*A.glob('winter/*'),ROOT/'Build.ps1',ROOT/'Builds/JingleBoom.apk',ROOT/'Builds/SHA256.txt']:
            if f.is_file():z.write(f,f.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(path.with_suffix('.tmp')) as z:assert z.testzip() is None
    path.with_suffix('.tmp').replace(path)
def sync(path,target):
    target.parent.mkdir(exist_ok=True,parents=True)
    if target.is_file() and sha(path)==sha(target):return
    tmp=target.with_suffix('.pending')
    shutil.copyfile(path,tmp)
    assert sha(tmp)==sha(path)
    tmp.replace(target)
def prop_data():
    names=['雪球','金猪存钱罐','冰冻闹钟','幸运煤球','姜饼砖','圣诞火鸡']
    report=[]
    for i,key in enumerate(['snow','pig','clock','coal','cookie','turkey']):
        p=OUT/'mobile'/(key+'.glb')
        g,r,digest=read_glb(p)
        tris=0
        for m in g['meshes']:
            for pr in m['primitives']:
                a=pr['attributes']
                pts=r(a['POSITION'])
                assert np.isfinite(np.c_[pts,r(a['NORMAL']),r(a['TEXCOORD_0'])]).all()
                idx=r(pr['indices']).reshape(-1,3)
                assert idx.max()<len(pts)
                p0,p1,p2=pts[idx].transpose(1,0,2)
                assert np.all(np.linalg.norm(np.cross(p1-p0,p2-p0),axis=1)>1.e-13)
                tris+=len(idx)
        assert 11000<tris<(24000 if key=='cookie' else 21000)
        if i==2:assert any(x.get('alphaMode')=='BLEND' for x in g['materials'])
        if key=='coal':
            m=next(x for x in g['materials'] if 'CoalBody' in x['name'])
            assert m['emissiveTexture']['index']!=m['pbrMetallicRoughness']['baseColorTexture']['index']
        if i==0:
            radii=np.linalg.norm(pts,axis=1)
            assert .045<radii.min()<radii.max()<.054
        src=next(SRC.glob(f'Prop_{[0,1,2,4,3,6][i]:02d}_*.glb')) if i else None
        report.append(dict(id=i,title=names[i],file=p.name,source=src.name if src else 'pack_snow.py',
                            sha256=digest,triangles=tris,materials=len(g['materials']),bytes=p.stat().st_size))
    return report
def verify():
    meta=read(W/'catalogue.json')
    assert len(meta['hats'])==12 and len(meta['tree']['lights'])==15 and len(meta['antlerLights'])==14
    assert len(meta['tree']['balls'])==3
    with (W/'grip.bin').open('rb') as f:
        for i,rec in enumerate(meta['hats'],1):
            p=W/f'hat_{i}.glb'
            assert sha(p)==rec['packed_sha256']
            m=Hat(i,p)
            assert rec['source']==('finish_v2' if i in [2,3,4,10] else 'knit_v6' if i==11 else 'atelier_v7')
            assert len(m.order)==12 and (i==12 or m.blink)
            n,*parents=np.frombuffer(f.read(52),'<i4')
            assert n>1000 and np.array_equal(parents,m.parent)
            surf=np.frombuffer(f.read(n*44),'<f4').reshape(n,11)
            assert np.isfinite(surf).all() and np.allclose(surf[:,7:].sum(1),1)
            if i==3:assert m.ruby.any() and 'MAT_AntlerBulbs' in m.mat
            if i==4:assert len(set(v for v in m.mat if v.startswith('MAT_Gel_')))==3
            if i==6:assert 'MAT_ThermoRed' in m.mat
        assert f.read()==b''
    return meta
def publish(propdir):
    data=prop_data()
    meta=verify()
    snapshot()
    for p in sorted(W.glob('*'),key=lambda p:p.suffix=='.json'):
        sync(p,A/'winter'/p.name)
    for row in data:
        sync(OUT/'mobile'/row['file'],A/propdir/row['file'])
    doc(OUT/'ready.json',dict(ready=True,models=data,preview='Lineup.jpg',assets='app/src/main/assets/'+propdir,
          units='m',up='+Y',front='+Z',origin='bounding-box centre',snow_diameter=.098,other_max_extent=.118))
    doc(D/'game_assets.json',dict(ready=True,hats=meta['hats'],tree_lights=15,antler_lights=14,
          snowman_seat_mm=15.5,files={p.name:sha(p) for p in W.glob('*')}))
    print('Verified game assets, 12 hats, 3 hanging balls, 6 throwables')
if __name__=='__main__':publish(sys.argv[1] if len(sys.argv)>1 else 'props')
