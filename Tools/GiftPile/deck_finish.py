"""Mix the unmodified stems against actual event timestamps, then mux the checked frames at 30fps."""
from pathlib import Path
import os,struct,wave,subprocess,hashlib,json,xml.etree.ElementTree as ET,numpy as np
ROOT=Path(__file__).resolve().parents[2]
D=ROOT/'output/GiftPile/LeftDeck'
raw=ROOT/'app/src/main/res/raw'
e=json.loads((D/'events.json').read_text())
assert e['gl']==0 and e['loaded']==[29,28] and e['history'][-1][1]=='fire'
assert abs(e['events'][-2][0]-e['history'][-1][0]-3.16)<1/90
assert set(e['order'])==set(range(18))
mix=np.zeros((444*1600,2))
for t,k in e['events']:
 with wave.open(str(raw/f'jb_{k}.wav')) as f:
    x=np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,2)
    start=round(t*48000)
    mix[start:start+len(x)]+=x[:len(mix)-start]*(.6 if t<1 and k=='snap' else 1)
peak=np.abs(mix).max()
with wave.open(str(D/'Replay.wav'),'wb') as w:
    w.setparams((2,2,48000,0,'NONE','PCM'))
    w.writeframes(np.int16(mix*min(1,30500/peak)).tobytes())
ff=str(next((Path(os.environ['LOCALAPPDATA'])/'Programs/Flova/resources/bundled-tools/win32-x64/ffmpeg').glob('*/ffmpeg.exe')))
def run(*args):subprocess.run([ff,'-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)
def encode(name,frames,music):
    path=D/(name+'.mp4')
    run('-framerate','30','-i',D/frames/'f%04d.jpg','-i',D/music,'-c:v','libx264','-pix_fmt','yuv420p','-crf',16,'-threads',6,'-c:a','aac','-b:a','224k','-movflags','+faststart','-shortest',path)
    run('-xerror','-i',path,'-f','null','-')
    print(path,path.stat().st_size)
encode('HOYO-BooM','frames','Replay.wav')
if (D/'safety/f0809.jpg').exists():
    cycles=np.zeros((27*48000,2))
    for i in range(18):
        for ts,name in [(0,'draw'),(.643,'seat'),(.89,'close'),(1.15,'lock')]:
            with wave.open(str(raw/f'jb_{name}.wav')) as w:
                x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)
                idx=round(48000*(i*1.5+ts))
                cycles[idx:idx+len(x)]+=x[:len(cycles)-idx]
    cycles[-5760:]*=np.linspace(1,0,5760)[:,None]
    with wave.open(str(D/'Cycle.wav'),'wb') as w:
        w.setparams((2,2,48000,0,'NONE','PCM'))
        w.writeframes(np.int16(cycles*min(.83,30300/np.max(abs(cycles)))).tobytes())
    encode('Chamber-18','safety','Cycle.wav')
run('-ss','0.35','-t','2.65','-i',D/'HOYO-BooM.mp4','-vf','setpts=3*PTS,fps=30','-af','atempo=0.5,atempo=0.66666667','-pix_fmt','yuv420p','-c:v','libx264','-crf',16,'-threads',6,'-c:a','aac','-b:a','224k','-movflags','+faststart',D/'Magnetic-slow.mp4')
run('-xerror','-i',D/'Magnetic-slow.mp4','-f','null','-')
assets=ROOT/'app/build/intermediates/assets/debug/mergeDebugAssets/launcher'
same={f.name:hashlib.sha256(f.read_bytes()).hexdigest()==hashlib.sha256((assets/f.name).read_bytes()).hexdigest() for f in (ROOT/'app/src/main/assets/launcher').iterdir() if f.is_file()}
tests=[ET.parse(p).getroot() for p in (ROOT/'app/build/test-results/testDebugUnitTest').glob('*.xml')]
check={a:sum(int(t.attrib.get(a,0)) for t in tests) for a in ['tests','failures','errors','skipped']}
print(same,check)
(D/'checks.json').write_text(json.dumps(dict(mergedAssets=same,junit=check,peak=peak,appActivity='offline Kotlin debug tests and asset merge, no APK/device',preview='scripted hands, WebGL, independent of the headset compositor'),indent=2))

