"""Validate the actual APK against both art handoffs, the native trace and unit results.
Run from the project root, after Build.ps1 and compiling check_grip & check_rings.
"""
import hashlib,json,subprocess,sys,zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Tools/HatMotion'))
from model import read_glb,BONES
QA=ROOT/'output/PropRings'
ASSETS=ROOT/'app/src/main/assets'
HATS=ROOT/'output/HatMotionV3/final_v8'
PROPS=ROOT/'output/BlessingProps/throw_v1'
APK=ROOT/'Builds/JingleBoom.apk'

def sha(data):return hashlib.sha256(data).hexdigest()
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()
def read(p):return json.loads(p.read_text('utf-8-sig'))
def check_native():
    checks={}
    for name,arg in [('check_grip',ASSETS/'winter/grip.bin'),('check_rings',QA/'rings.f32')]:
        exe=QA/(name+'.exe')
        for path in [ROOT/'native/sim_world.h',ROOT/'native/prop_ring.h',ROOT/'native/sim_math.h',Path(__file__).parent/(name+'.cpp')]:
            assert exe.stat().st_mtime>=path.stat().st_mtime, f'Recompile {name} with {path}'
        msg=subprocess.check_output([str(exe),str(arg)],text=True).strip()
        assert msg.startswith('PASS'),msg
        checks[name]=msg
    return checks

def audit():
    checks=check_native()
    hats=read(HATS/'ready.json')['staged_files']
    props=read(PROPS/'ready.json')
    assert len(hats)==19 and props['ready'] and props['version'] in (2,3)
    if props['version']==3:
        snow=read(PROPS/'snow_v3/qa.json')
        model=next(m for m in props['models'] if m['id']==0)
        assert snow['mesh_position_uv_index_unchanged'] and snow['snow']==model['sha256']
        assert snow['triangles']==model['triangles']
    assert [m['file'] for m in sorted(props['models'],key=lambda m:m['id'])]==[
        n+'.glb' for n in ['snow','pig','clock','coal','cookie','turkey']]
    sources={f'winter/{n}':(HATS/'payload/winter'/n,h) for n,h in hats.items()}
    sources.update({f"props/{m['file']}":(PROPS/'mobile'/m['file'],m['sha256']) for m in props['models']})
    with zipfile.ZipFile(APK) as z:
        assert z.testzip() is None
        names=[n[7:] for n in z.namelist() if n.startswith(('assets/winter/','assets/props/'))]
        assert sorted(names)==sorted(sources),set(names)^set(sources)
        for name,(src,h) in sources.items():
            assert digest(src)==digest(ASSETS/name)==sha(z.read('assets/'+name))==h,name
        so='lib/arm64-v8a/libxmas_sim.so'
        assert sha(z.read(so))==digest(ROOT/'app/src/main/jniLibs/arm64-v8a/libxmas_sim.so')
        assert not any(n.startswith(('assets/hats/','assets/hat_color_','assets/santa_hat.glb')) for n in z.namelist())
    catalogue=read(ASSETS/'winter/catalogue.json')
    assert catalogue['snowman_seat_mm']==15.5
    assert [len(catalogue['tree']['lights']),len(catalogue['antlerLights'])]==[15,14]
    qa=[]
    for i in range(1,13):
        asset=ASSETS/f'winter/hat_{i}.glb'
        g,get,h=read_glb(asset)
        rec=read(HATS/f'audit_{i}.json')
        entry=catalogue['hats'][i-1]
        assert h==entry['packed_sha256']==rec['sha'],i
        assert len(g['skins'][0]['joints'])==12 and set(g['nodes'][j]['name'] for j in g['skins'][0]['joints'])==set(BONES)
        if i<12:
            channels=g['meshes'][0]['extras']['targetNames']
            assert [channels[j] for j in entry['indices']]==['LookLeft','LookRight','LookUp','LookDown']
            assert np.shape(entry['blink'])==(120,len(channels))
        assert not (rec['face'] or rec['holes'] or rec['open_frames'] or any(rec['crossing'].values()) or any(rec['missed'].values())),i
        qa.append({k:rec[k] for k in ['hat','faces','face','holes','open_frames','missed','crossing']})
    g,get,h=read_glb(ASSETS/'props/cookie.glb')
    eyelids=next(n for n in g['nodes'] if n['name']=='GingerBlink')
    assert g['meshes'][eyelids['mesh']]['extras']['targetNames']==['Blink','Lid25','Lid50','Lid75']
    assert not read(PROPS/'v2/cookie_qa.json')['new_collision']
    g,_,_=read_glb(ASSETS/'props/clock.glb')
    assert any('Ice' in m['name'] and m.get('alphaMode')=='BLEND' for m in g['materials'])
    suites=[ET.parse(p).getroot() for p in (ROOT/'app/build-local/test-results/testReleaseUnitTest').glob('TEST-*.xml')]
    stats={k:sum(int(s.get(k)) for s in suites) for k in ['tests','failures','errors','skipped']}
    assert stats['tests']>=43 and not any(stats[k] for k in ['failures','errors','skipped'])
    frames=np.fromfile(QA/'rings.f32','<f4').reshape(-1,664)
    assert np.isfinite(frames).all()
    hats_seen=set()
    props_seen=set()
    for row in frames:
        for slot in range(6):
            base=32+96*slot
            if row[base]==0 and row[base+1] and row[base+10]>.47:
                hats_seen.add((int(row[663])>>(slot*4))&15)
        for slot in range(4):
            base=608+12*slot
            if row[base]==4 and row[base+8]>.055:
                props_seen.add((int(row[31])>>(8+slot*3))&7)
    assert hats_seen==set(range(1,13)) and props_seen==set(range(6))
    result={'apk_sha256':digest(APK),'bytes':APK.stat().st_size,'art_files_verified':len(sources),
        'unit':stats,'native':checks,'trace_hz':90,'trace_frames':len(frames),'centre_hats':sorted(hats_seen),
        'centre_props':sorted(props_seen),'headset_tested':False,'experimental_fx_included':False,
        'art_sha256':{name:h for name,(_,h) in sources.items()},'animation_checks_by_03':qa}
    video=QA/'DualRings.mp4'
    if video.exists():result['offline_video_sha256']=digest(video)
    (QA/'verified.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PASS',result['apk_sha256'],len(sources),'assets',stats,len(frames),'native frames')
    for msg in checks.values():print(msg)
if __name__=='__main__':audit()
