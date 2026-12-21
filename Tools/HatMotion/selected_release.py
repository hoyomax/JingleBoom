"""Stage the exact selected_v8 catalogue. Supply a separate 04-only overlay for the later candy request."""
from detail_material import *
from model import ASSETS,ROOT,head
from final_winter import cleaned
from detail_cane import glaze
import pack_winter,struct,subprocess,shutil
from grip_surface import surface
from pathlib import Path
SEL=ASSETS/'selected_v8'
APP=ROOT/'app/src/main/assets/winter'
OUT8=SOURCE/'final_v8'
WIN=OUT8/'winter'
PATCH=OUT8/'cane_patch'
for folder in [OUT8,WIN,PATCH,OUT8/'cache',OUT8/'frames']:folder.mkdir(exist_ok=True)
def blocks(raw):
    out=[]
    while raw:
        n=struct.unpack_from('<i',raw)[0]
        end=52+n*44
        assert 0<n<50000 and len(raw)>=end
        out.append(raw[:end])
        raw=raw[end:]
    assert len(out)==12
    return out

def native(f):
    text=subprocess.check_output([str(ROOT/'output/HatLab/_work/check_grip.exe'),str(f)],text=True)
    assert text.startswith('PASS')
    return text.strip()


def issue():
    baseline=SEL/'winter'
    for p in baseline.iterdir():
        if p.is_file():shutil.copyfile(p,WIN/p.name)
    assert sha(WIN/'motion.f32')==sha(NEW/'motion.f32')
    ref=json.loads((baseline/'catalogue.json').read_text())
    assert ref['snowman_seat_mm']==15.5 and len(ref['antlerLights'])==14
    file='hat_4.glb'
    w=Writer(SEL/'_rig/gaze'/file)
    glaze(w)
    w.save(OUT8/'glaze.glb')
    pack_winter.CACHE=OUT8/'cache'
    old=Hat(4,baseline/file)
    original=blocks((WIN/'grip.bin').read_bytes())
    for folder,source in [(WIN,OUT8/'glaze.glb'),(PATCH,NEW/file)]:
        t=OUT8/(folder.name+'_clean.glb')
        cleaned(source,t)
        row=pack_winter.pack(t,folder/file)
        m=Hat(4,folder/file)
        assert row['blink']==ref['hats'][3]['blink'] and m.blink==old.blink
        if folder==WIN:
            assert np.array_equal(m.pos,old.pos) and np.array_equal(m.w,old.w) and np.array_equal(m.f,old.f)
        else:
            buf=io.BytesIO()
            surface(4,folder/file,buf)
            parts=original.copy()
            parts[3]=buf.getvalue()
            atomic(folder/'grip.bin',b''.join(parts))
            assert sum(x!=y for x,y in zip(original,blocks((folder/'grip.bin').read_bytes())))==1
        meta=copy.deepcopy(ref)
        meta['hats'][3].update(sha=sha(t),packed_sha256=m.sha,derived_from=source.relative_to(ROOT).as_posix())
        atomic(folder/'catalogue.json',json.dumps(meta,separators=(',',':')).encode('utf8'))
        test=native(folder/'grip.bin')
        print(folder.name,test,flush=True)
        atomic(OUT8/(folder.name+'_native.txt'),test.encode())
    for p in WIN.iterdir():
        assert p.name in (file,'catalogue.json') or sha(p)==sha(baseline/p.name)
    print('total',len(list(WIN.iterdir())),flush=True)


def active(i):
    return (PATCH if i==4 else WIN)/f'hat_{i}.glb'


def clock_test():
    r=np.float32
    def level(j,t):
        x=((t%r(2.8))*r(15)/r(2.8)-r(j)+r(15))%r(7.5)
        if x>r(7.5)-r(1.55):x-=r(7.5)
        u=np.clip(r(1)+x/r(1.55) if x<0 else r(1)-x/r(3.5),r(0),r(1))
        return float(np.clip(r(.045)+r(.955)*u*u*(r(3)-r(2)*u),r(.045),r(1)))
    a=np.array([[level(j,r(i)*r(2.8)/r(15)) for j in range(15)] for i in range(15)])
    floor=min(a[i,(i+8)%15] for i in range(15))
    assert floor>.7 and np.all(a.argmax(1)==np.arange(15)) and np.diag(a).min()>.9999
    assert a.min()>=.045 and a.max()<=1.
    return floor


if __name__=='__main__':issue();print(clock_test())
