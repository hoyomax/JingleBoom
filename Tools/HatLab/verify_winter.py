"""Audit the release APK and its matching art, native grip checks and review footage."""
from pathlib import Path
import hashlib,zipfile,json,subprocess
import xml.etree.ElementTree as ET
import numpy as np
from pack_winter import ROOT,DEST,V3,SRC,source,read_glb,BONES

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))

def main():
    output=ROOT/'output/HatLabV3'
    release=read(output/'release.json')
    for name,val in release['hashes'].items(): assert sha(output/name)==val,name
    assert sha(V3/'HatMotion_72s.mp4')==release['source']
    ready=read(V3/'ice_v4_ready.json')
    for name,val in ready['files'].items():assert sha(V3/name)==val,name
    assert ready['knit_v4'] and ready['knit_source_sha256']==sha(SRC/'knit_v4/11_sock/11_sock.glb')
    assert ready['input_sha256']==sha(SRC/'ice_v4/06_frozen_ice/06_frozen_ice.glb')
    apk=ROOT/'Builds/JingleBoom.apk'
    assert (ROOT/'Builds/SHA256.txt').read_text().lower().split()[0]==sha(apk)
    meta=read(DEST/'catalogue.json')
    assert len(meta['tree']['balls'])==3 and len(meta['tree']['lights'])==15
    expected={f'hat_{i}.glb' for i in range(1,13)}|{o['asset'] for o in meta['tree']['balls']}|{'grip.bin','catalogue.json','motion.f32','fear.f32'}
    with zipfile.ZipFile(apk) as z:
        for name in expected:
            assert z.read('assets/winter/'+name)==(DEST/name).read_bytes(),name
    assert (DEST/'motion.f32').read_bytes()==np.load(V3/'base.npy').astype('<f4').tobytes()
    assert (DEST/'fear.f32').read_bytes()==np.load(V3/'fear.npy')[:,:,0,:].astype('<f4').tobytes()
    for i,entry in enumerate(meta['hats'],1):
        assert sha(source(i))==entry['sha']
        g,r,_=read_glb(DEST/f'hat_{i}.glb')
        assert set(g['nodes'][k]['name'] for k in g['skins'][0]['joints'])==set(BONES)
        if i<=11:
            names=g['meshes'][0]['extras']['targetNames']
            assert [names[i] for i in entry['indices']]==['LookLeft','LookRight','LookUp','LookDown']
            assert np.shape(entry['blink'])==(120,len(names))
            assert all(c['target']['path']=='weights' for a in g['animations'] for c in a['channels'])
    gauge=np.load(V3/'temperature_close.npy')
    assert gauge[0]==0 and abs(gauge[-1]-36)<.01 and gauge.max()<40 and gauge.min()>=0
    assert np.max(gauge[:120])>5 and np.min(gauge[145:180])<.3
    test=ROOT/'app/build-local/test-results/testReleaseUnitTest'
    suites=[ET.parse(f).getroot() for f in test.glob('TEST-*.xml')]
    total=sum(int(s.get('tests')) for s in suites)
    assert total>=27 and not any(int(s.get(k)) for s in suites for k in ['errors','failures','skipped'])
    grip=subprocess.check_output([str(ROOT/'output/HatLab/_work/check_grip.exe'),str(DEST/'grip.bin')],text=True).strip()
    assert grip.startswith('PASS')
    report=dict(apk=sha(apk),packaged_winter_files=len(expected),unit_tests=total,grip=grip,offline_video=release,
                live_headset_tested=False,temperature=dict(min_c=0,shake_peak_c=round(float(max(gauge[:145])),2),worn_c=36,max_c=40))
    (output/'verified.json').write_text(json.dumps(report,indent=2))
    print(total,grip,report['temperature'])
if __name__=='__main__':main()
