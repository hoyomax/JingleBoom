"""Publish V7 + knit_v6 to an isolated, drop-in winter directory. Never changes app assets."""
from detail_material import *
from model import ASSETS,ROOT,BONES
import gaze_v3,thermo_v3,soft_dynamics,struct,subprocess,shutil
from detail_spring import taps,NEW
from drive import FIT
from export_v3 import sha,Writer
from pathlib import Path

FINAL=SOURCE/'v7_test'
WIN=FINAL/'winter'
GAZE=FINAL/'gaze'
RIG=FINAL/'rig'
for p in (FINAL,WIN,GAZE,RIG,FINAL/'cache',FINAL/'frames'):p.mkdir(exist_ok=True)
def art(i):
    path=next((ASSETS/('knit_v6' if i==11 else 'atelier_v7')).glob(f'{i:02}_*/{i:02}_*.glb'))
    meta=json.loads((path.parent/'ready.json').read_text(encoding='utf-8-sig'))
    assert meta['glb_sha256']==sha(path) and meta['ready']
    return path

def rigged(i):
    return Hat(i,RIG/f'{i:02}.glb')

def cleaned(src,dst):
    # Compact refitted GLBs: remove the original accessors that were replaced.
    g,r,_=read_glb(src)
    raw=src.read_bytes()
    blob=raw[28+int.from_bytes(raw[12:16],'little'):]
    ac=g['accessors']
    bv=g['bufferViews']
    aidx={}
    vidx={}
    buf=bytearray()
    def view(i):
        if i not in vidx:
            b=copy.deepcopy(bv[i])
            off=b.get('byteOffset',0)
            buf.extend(b'\0'*(-len(buf)%4))
            b['byteOffset']=len(buf)
            buf.extend(blob[off:off+b['byteLength']])
            vidx[i]=b
        return list(vidx).index(i)
    def acc(i):
        if i not in aidx:
            a=copy.deepcopy(ac[i])
            if 'sparse' in a:
                for name in ('indices','values'):
                    attr=a['sparse'][name]
                    attr['bufferView']=view(attr['bufferView'])
            if 'bufferView' in a:a['bufferView']=view(a['bufferView'])
            aidx[i]=a
        return list(aidx).index(i)
    for m in g['meshes']:
        for p in m['primitives']:
            for d in [p['attributes'],*p.get('targets',[])]:
                for k in d:d[k]=acc(d[k])
            p['indices']=acc(p['indices'])
    for s in g.get('skins',[]):s['inverseBindMatrices']=acc(s['inverseBindMatrices'])
    g['animations']=[a for a in g.get('animations',[]) if any(c['target']['path']=='weights' for c in a['channels'])]
    if not g['animations']:del g['animations']
    for a in g.get('animations',[]):
        for s in a['samplers']:
            for k in ['input','output']:s[k]=acc(s[k])
    for im in g.get('images',[]):im['bufferView']=view(im['bufferView'])
    g['accessors']=list(aidx.values())
    g['bufferViews']=list(vidx.values())
    buf.extend(b'\0'*(-len(buf)%4))
    g['buffers'][0]['byteLength']=len(buf)
    js=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode()
    js+=b' '*(-len(js)%4)
    atomic(dst,struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(buf),len(js),b'JSON')+js+
                  struct.pack('<I4s',len(buf),b'BIN\0')+buf)


def build(i):
    export_v3.DEST=FINAL
    gaze_v3.GAZE=GAZE
    gaze_v3.model=rigged
    src=art(i)
    dst=RIG/f'{i:02}.glb'
    base=src
    if i==6:
        thermo_v3.ICE=src.parent
        thermo_v3.DEST=FINAL
        thermo_v3.liquid()
        base=FINAL/ZERO
    if i==8:
        export_v3.tap_test=taps
        export_v3.gift(src)
        base=FINAL/BOX
    if i in (3,4,6,7):soft_dynamics.rig(i,base,dst)
    else:shutil.copyfile(base,dst)
    m=rigged(i)
    assert np.array_equal(m.order,model(i).order)
    assert np.max(abs(m.inv-model(i).inv))<1.e-5
    out=GAZE/f'hat_{i}.glb'
    if i<12:meta=gaze_v3.build(i)
    else:
        shutil.copyfile(dst,out)
        meta={}
    if i in (3,4):
        repack(i,FINAL,True)
        shutil.copyfile(FINAL/out.name,out)
    cleaned(out,FINAL/f'clean_{i}.glb')
    import pack_winter
    pack_winter.CACHE=FINAL/'cache'
    row=pack_winter.pack(FINAL/f'clean_{i}.glb',WIN/out.name)
    row.update(meta)
    row['fit']=FIT[i-1]
    row['art_sha']=sha(src)
    row['live_sha']=sha(WIN/out.name)
    row['art']=src.relative_to(ROOT).as_posix()
    b=Hat(i,WIN/out.name)
    orig=Hat(i,out)
    assert np.array_equal(orig.w,b.w) and np.array_equal(orig.pos,b.pos)
    assert np.array_equal(orig.f,b.f) and orig.blink==b.blink
    if i<12:assert b.blink[0][2]==max(meta['indices'])+1
    atomic(FINAL/f'hat_{i}.json',json.dumps(row,indent=1).encode())
    print('DONE',i,len(b.f),flush=True)


sys.path.insert(0,str(ROOT/'Tools/HatLab'))
def bank():
    import pack_winter
    from grip_surface import surface
    pack_winter.CACHE=FINAL/'cache'
    rows=[json.loads((FINAL/f'hat_{j}.json').read_text()) for j in range(1,13)]
    buf=io.BytesIO()
    for j,row in enumerate(rows,1):
        assert row['art_sha']==sha(art(j)) and row['live_sha']==sha(WIN/f'hat_{j}.glb')
        surface(j,WIN/f'hat_{j}.glb',buf)
    atomic(WIN/'grip.bin',buf.getvalue())
    tree=art(1).parent
    layout=json.loads((tree/'layout.json').read_text(encoding='utf-8-sig'))
    for ball in layout['balls']:
        pack_winter.pack(tree/ball['asset'],WIN/ball['asset'],False)
    shift=json.loads((FINAL/'runtime.json').read_text())['shift_parent_xyz']
    base=np.load(NEW/'base.npy')
    assert np.isfinite(base).all() and base.shape==(12,540,12,7)
    atomic(WIN/'motion.f32',base.astype('<f4').tobytes())
    atomic(WIN/'fear.f32',np.load(SOFT/'fear.npy')[:,:,0].astype('<f4').tobytes())
    data=dict(hats=rows,tree=layout,shift=shift,kicks=json.loads((SOFT/'kicks.json').read_text()))
    atomic(WIN/'catalogue.json',json.dumps(data,separators=(',',':')).encode())
    report=subprocess.check_output([str(ROOT/'output/HatLab/_work/check_grip.exe'),str(WIN/'grip.bin')],text=True)
    assert report.startswith('PASS')
    print(report)
    atomic(FINAL/'native_grip.txt',report.encode())
    print('MiB',sum(x.stat().st_size for x in WIN.iterdir())/2**20,flush=True)


if __name__=='__main__':
    ids=[int(j) for j in sys.argv[1:] if j.isdecimal()]
    if '--bank' not in sys.argv:
        for i in ids or [4,3,1,6,8,11,2,5,7,9,10,12]:
            try:build(i)
            except Exception:
                import traceback
                traceback.print_exc()
                print('FAILED',i,flush=True)
    if not ids:bank()
