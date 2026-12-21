"""Compile delivery GLBs and the approved canonical poses into the on-device catalogue."""
from pathlib import Path
import hashlib, io, json, os, struct, subprocess, sys
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Tools/HatMotion'))
from model import read_glb, BONES
from drive import FIT
SRC=ROOT/'output/christmas_hats_v2_cartoon'
V3=ROOT/'output/HatMotionV3'
ART=SRC/'thermo_v3'
DEST=ROOT/'app/src/main/assets/winter'
DEST.mkdir(exist_ok=True)
CACHE=ROOT/'output/HatLab/_work/mobile'
CACHE.mkdir(exist_ok=True,parents=True)
ff=str(next((Path(os.environ['LOCALAPPDATA'])/'Programs/Flova/resources/bundled-tools/win32-x64/ffmpeg').glob('*/ffmpeg.exe')))

def source(i):
    if 1<=i<=11:return V3/'gaze'/f'hat_{i}.glb'
    return next((SRC/'finish_v2').glob(f'{i:02d}_*/*.glb'))

def pack(path,out,main=True):
    g,get,sha=read_glb(path)
    if main:
        assert {g['nodes'][j]['name'] for j in g['skins'][0]['joints']}==set(BONES)
    raw=path.read_bytes()
    blob=raw[28+struct.unpack_from('<I',raw,12)[0]:]
    # Retain rig, morph targets and original Blink channel. Preview-only pose clips
    # are driven at runtime by the held/worn transition and must not auto-play.
    eyes=[]
    for a in g.get('animations',[]):
        for c in a['channels']:
            if c['target']['path']!='weights':continue
            sampler=a['samplers'][c['sampler']]
            t=get(sampler['input'])
            val=get(sampler['output']).reshape(len(t),-1)
            eyes=np.stack([np.interp(np.arange(120)/30,t,v) for v in val.T],axis=1).astype('f').round(5).tolist()
    if main and out.stem!='hat_12':assert len(eyes)==120
    if 'animations' in g:
        g['animations']=[a for a in g['animations'] if any(ch['target']['path']=='weights' for ch in a['channels'])]
        if not g['animations']:del g['animations']
    images={a['bufferView']:a for a in g.get('images',[]) if 'bufferView' in a}
    new=bytearray()
    for i,b in enumerate(g['bufferViews']):
        start=b.get('byteOffset',0)
        chunk=blob[start:start+b['byteLength']]
        if i in images:
            with Image.open(io.BytesIO(chunk)) as im:
                w,h=im.size
            limit=1536 if out.stem=='hat_6' else 1024
            if max(w,h)>limit:
                key=hashlib.sha256(chunk).hexdigest()
                cache=CACHE/(key+'_'+str(limit)+'.png')
                if not cache.is_file():
                    cmd=[ff,'-v','error','-threads','2','-i','pipe:0','-vf',f'scale={limit}:{limit}:force_original_aspect_ratio=decrease:flags=lanczos',
                         '-frames:v','1','-c:v','png','-threads','2','-f','image2pipe','pipe:1']
                    cache.write_bytes(subprocess.check_output(cmd,input=chunk))
                chunk=cache.read_bytes()
                images[i]['mimeType']='image/png'
        b['byteOffset']=len(new)
        b['byteLength']=len(chunk)
        new.extend(chunk)
        new.extend(b'\0'*(-len(new)%4))
    g['buffers'][0]['byteLength']=len(new)
    js=json.dumps(g,separators=(',',':'),ensure_ascii=False).encode()
    js+=b' '*(-len(js)%4)
    out.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(new),len(js),b'JSON')+js+struct.pack('<I4s',len(new),b'BIN\0')+new)
    read_glb(out)
    print(out.name,len(raw),'->',out.stat().st_size,flush=True)
    return dict(sha=sha,blink=eyes)

def main():
    if '--prepare' in sys.argv:
        for i in range(1,13):
            p=source(i)
            if p.is_file() and i not in (1,6):pack(p,DEST/f'hat_{i}.glb')
        return
    from grip_surface import surface
    gate=json.loads((V3/'ice_v4_ready.json').read_text(encoding='utf-8-sig'))
    assert gate['max_celsius']==40 and gate['end_celsius']==36
    for name,expected in gate['files'].items():
        assert hashlib.sha256((V3/name).read_bytes()).hexdigest()==expected,name
    assert gate['input_sha256']==hashlib.sha256((SRC/'ice_v4/06_frozen_ice/06_frozen_ice.glb').read_bytes()).hexdigest()
    if (SRC/'knit_v4/11_sock/ready.json').exists(): assert gate['knit_v4']
    gaze=json.loads((V3/'gaze/meta.json').read_text(encoding='utf-8-sig'))
    assert len(gaze)==11
    manifest=[]
    for i in range(1,13):
        item=pack(source(i),DEST/f'hat_{i}.glb')
        item['fit']=FIT[i-1]
        if i<=11:
            item.update(gaze[i-1])
            assert len(item['blink'][0])==max(item['indices'])+1
        manifest.append(item)
    with (DEST/'grip.bin').open('wb') as writer:
        for i in range(1,13):surface(i,DEST/f'hat_{i}.glb',writer)
    layout=json.loads((ART/'01_xmas_tree/layout.json').read_text(encoding='utf-8-sig'))
    for name in set(b['asset'] for b in layout['balls']):
        assert Path(name).name==name and name.endswith('.glb')
        pack(ART/'01_xmas_tree'/name,DEST/name,False)
    shift=json.loads((V3/'runtime.json').read_text(encoding='utf-8-sig'))['shift_parent_xyz']
    assert len(shift)==3 and .01<np.linalg.norm(shift)<.30
    fear=np.load(V3/'fear.npy').astype('<f4')
    assert fear.shape==(12,90,12,7) and np.isfinite(fear).all()
    assert np.max(abs(fear[:,:,1:,:6]))<.0001
    fear[:,:,0,:].tofile(DEST/'fear.f32')
    local=np.load(V3/'base.npy').astype('<f4')
    assert local.shape==(12,540,12,7) and np.isfinite(local).all()
    assert np.max(abs(np.linalg.norm(local[:,:,:,3:],axis=3)-1))<.002
    local.tofile(DEST/'motion.f32')
    kicks=json.loads((V3/'kicks.json').read_text(encoding='utf-8-sig'))
    (DEST/'catalogue.json').write_text(json.dumps(dict(hats=manifest,tree=layout,shift=shift,kicks=kicks),separators=(',',':')),encoding='utf8')
    print('Total MiB',sum(f.stat().st_size for f in DEST.iterdir())/2**20)
if __name__=='__main__':main()

