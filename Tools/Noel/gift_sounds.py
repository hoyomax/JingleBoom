"""Rebuild mono spatial cues from the approved Noel mix and the four gift takes.
Times refer to decoded MP3 samples, not nominal 2.5-second slots.
A row can contain several (start, end, placement, gain dB) ranges. This
keeps material detail while moving the second bounce before the hatch lock.
"""
from pathlib import Path
import csv, hashlib, shutil, subprocess, wave
import numpy as np

root=Path(__file__).resolve().parents[2]
src=root.parent/'sounds'
cuts=src/'剪辑'
raw=root/'app/src/main/res/raw'
archive=cuts/'新版立体声母带'
out=cuts/'礼物与空间音效'
labels='圣诞树 雪人 驯鹿 姜饼人 拐杖糖 冰晶温度计 铃铛贝雷 弹簧礼盒 苹果糖 圣诞球 圣诞袜 圣诞烟囱 雪球 金猪存钱罐 冰冻闹钟 幸运煤球 姜饼砖 圣诞火鸡'.split()
sr=48000
ff=shutil.which('ffmpeg') or 'C:/Program Files/DownloadHelper CoApp/ffmpeg.exe'
# First generation was downloaded first. The 3.88 s magic clip is the newest file.
slices={
4250:[
 [( .135,.765), (1.02,1.613,.248,-1),(1.810,2.464,.474,-1)],
 [(2.782,3.224),(3.326,3.928,.185,-2)],
 [(5.246,5.922)],[(7.888,8.848)],
 [(10.285,11.361),(11.700,12.282,.464,-3)],
 [(13.006,13.497),(13.674,14.064,.253,6)],
 [(15.373,15.922),(16.143,16.843,.235,3)],
 [(17.834,18.285),(18.428,18.879,.182,4)],
 [(20.465,21.260),(21.272,21.957,.431,-5)],
 [(23.008,23.572),(23.661,23.963,.272,6)],
 [(25.205,25.942),(26.324,27.345,.382)],
 [(27.394,28.520)]],
4303:[
 [(.486,1.474),(1.666,2.351,.607)],
 [(2.890,3.512),(3.804,4.618,.131,1)],
 [(5.267,5.927),(6.158,6.620,.296),(6.678,7.366,.449)],
 [(8.125,8.797),(9.102,9.582,.335,-2)],
 [(10.432,11.050),(11.350,12.259,.302)],
 [(12.912,13.642),(13.839,14.502,.218,-1)],
 [(15.485,16.018),(16.431,17.244,.235,-4)],
 [(17.910,18.803),(18.995,19.648,.356,-3)],
 [(20.252,20.869),(21.355,22.492,.214)],
 [(22.782,23.688),(24.019,24.609,.353,2)],
 [(25.086,25.953),(26.171,26.790,.424,3)],
 [(27.526,28.118),(28.120,28.645,.283,-3)]],
6043:[
 [(.097,.827),(1.161,1.875,.392),(2.008,2.417,.694,-2)],
 [(2.967,4.051)],
 [(5.134,5.799),(5.907,6.752,.339)],
 [(7.596,8.249),(8.282,8.901,.248,-2)],
 [(10.282,11.540),(12.081,12.292,.734,-6)],
 [(13.067,14.341)],
 [(15.777,16.338,0,6),(16.286,16.926,.319,-4)],
 [(18.216,18.915),(19.165,19.779,.317,-3)],
 [(20.555,21.515),(21.927,22.519,.534)],
 [(22.680,23.242),(23.315,24.440,.115,3)],
 [(25.641,26.235),(26.408,26.965,.424,-1)],
 [(27.440,28.624)]],
2552:[[(0,.123)]]}
def amp(d):return 10**(d/20)
def db(x):return 20*np.log10(max(1e-9,x))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def decode(p):
    b=subprocess.check_output([ff,'-v','error','-nostdin','-i',str(p),'-ar',str(sr),'-ac','1','-f','f32le','-'])
    return np.frombuffer(b,'<f4').astype('d')*2**-.5
def save(f,x):
    assert len(x)>100 and np.isfinite(x).all() and 0<abs(x).max()<.99
    with wave.open(str(f),'wb') as w:
        w.setparams((1,2,sr,len(x),'NONE',''))
        w.writeframes(np.round(x*32767).astype('<i2').tobytes())
def fade(x,a,b):
    x=x.copy()
    for v,t in ((x,a),(x[::-1],b)):
        n=min(len(x)//3,round(t*sr))
        v[:n]*=np.sin(np.linspace(0,np.pi/2,n))**2
    return x
def join(x,regions):
    y=np.zeros(round(4*sr))
    end=0
    for i,(a,b,*args) in enumerate(regions):
        assert a<b<=len(x)/sr
        z=x[round(sr*a):round(sr*b)]
        off=round(sr*args[0]) if args else 0
        y[off:off+len(z)]+=fade(z,.001 if not i else .009,.061)*amp(args[1] if len(args)>1 else 0)
        end=max(end,off+len(z))
    y=y[:end]
    # Reject only the codec floor. Keep the quieter cloth and ice transients.
    nz=np.flatnonzero(abs(y)>max(.00012,abs(y).max()*.025))
    y=y[max(0,nz[0]-240):min(len(y),nz[-1]+3600)]
    return fade(y,.002,.052)
def weighted(y):
    # ITU K weighting at 48 kHz, padded FFT convolution. Meter the loudest
    # sliding 120 ms for short interactions, including silence after transients.
    n=1<<(len(y)+8192).bit_length()
    z=np.exp(-2j*np.pi*np.arange(n//2+1)/n)
    w=(1.53512486-2.69169619*z+1.19839281*z*z)/(1-1.69065929*z+.73248077*z*z)
    w*=(1-2*z+z*z)/(1-1.99004745*z+.99007225*z*z)
    x=np.fft.irfft(np.fft.rfft(y,n)*w,n)[:len(y)+5760]
    a=np.cumsum(np.r_[0.,x*x])
    return db(np.sqrt(np.max((a[5760:]-a[:-5760])/5760)))-.691
def master(x,target):
    # Soft knee only on isolated peaks. Never hard clip a loud source MP3.
    x=x-np.mean(x)
    x*=amp(target-weighted(x))
    for _ in range(2):
        knee=.46
        over=np.maximum(0.,np.abs(x)-knee)
        x=np.sign(x)*(np.minimum(abs(x),knee)+.225*np.tanh(over/.225))
        x*=amp(target-weighted(x))
    return x
def wish(x):
    # Keep only the transient from 2552. No sustained or pitched region
    # of the original sweep is present in the new decay.
    rng=np.random.default_rng(1221)
    t=np.arange(int(.94*sr))/sr
    def air(signal,freq,spread):
        f=np.fft.rfftfreq(len(t),1/sr)
        b=np.exp(-.5*((f-freq)/spread)**2)
        b*=1-np.exp(-(f/1900.)**4)
        h=np.fft.irfft(np.fft.rfft(signal)*b,n=len(t))
        return h/max(1e-6,h.std())
    first=np.zeros_like(t)
    part=x[:round(.123*sr)]
    first[:len(part)]=fade(part,.001,.054)
    body=air(first,5100,2400)*.038+first*.58
    dust=air(rng.normal(size=len(t)),5750,2450)
    puff=air(rng.normal(size=len(t)),2400,1000)
    out=body+.14*dust*(1-np.exp(-t*26))*np.exp(-t*6.5)
    out+=.143*puff*np.exp(-((t-.102)/.082)**2)
    # Nonperiodic, short icy grains with no scale or chord.
    for onset in [.037,.11,.137,.203,.286,.437,.512,.637]:
        u=np.maximum(0,t-onset)
        f=rng.uniform(2590,5350)
        gleam=np.sin(2*np.pi*f*u)+.48*np.sin(2*np.pi*f*1.43*u)
        out+=.41*gleam*(1-np.exp(-u*1300))*np.exp(-u*18-onset*2.18)
    return fade(out,.003,.17)

def run():
    out.mkdir(parents=True,exist_ok=True)
    archive.mkdir(exist_ok=True)
    rows=[]
    def emit(key,name,id,regions,y,target,loop=False):
        x=master(y,target)
        if not loop:x=fade(x,.0006,.018)
        p=raw/(key+'.wav')
        save(p,x)
        if key.startswith('noel_'):
            bank=root/'Art/ClockworkSelector/Noel/Audio/Cues'
            dest,=[q for q in bank.glob('*.wav') if q.stem.lower()==key[5:]]
            shutil.copyfile(p,dest)
        details=' | '.join(', '.join(map(str,r)) for r in regions)
        rows.append([name,id,details,key+'.wav',round(len(x)/sr,4),round(weighted(x),2),round(db(abs(x).max()),2),sha(p)])
    # Keep the Jimeng mixes pristine for re-export and never normalize recursively.
    with (cuts/'游戏选用.csv').open(encoding='utf-8-sig') as f:
        old=list(csv.reader(f))[1:]
    assert len(old)==22
    for i,(_,name,id,file,length,mode,digest) in enumerate(old):
        p=archive/file
        if not p.exists():
            assert sha(raw/file)==digest
            shutil.copyfile(raw/file,p)
        assert sha(p)==digest
        target={'jb_boom.wav':-18,'noel_win.wav':-19,'noel_idlejet.wav':-21,'noel_crank.wav':-21}.get(file,-20.5)
        emit(file[:-4],name,id,[],decode(p),target,i<2)
    for group,(id,events) in enumerate(slices.items()):
        a=decode(src/f'jimeng-2026-12-21-{id}.mp3')
        last=0
        for i,regions in enumerate(events):
            assert regions[0][0]>=last
            last=regions[-1][1]
            y=join(a,regions)
            if group==3:
                emit('gift_wish','祝福文字展开','2552 + 无旋律微粒',regions,wish(a),-20)
            else:
                k=group*6+i//2
                key=f'gift_{k+1:02}_'+('seat' if i%2 else 'take')
                emit(key,labels[k]+('入膛' if i%2 else '拿起'),id,regions,y,-20.0 if i%2 else -20.5)
    assert len(rows)==len({r[-1] for r in rows})==59
    assert set(r[3] for r in rows)==set(p.name for p in raw.glob('*.wav'))
    with (out/'切点与响度.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['音效','来源尾号','原段起秒, 止秒, 叠入秒, 相对增益dB','文件','长度秒','最大120ms K加权电平','峰值dBFS','SHA256'])
        w.writerows(rows)
    print(len(rows),'assets, max dBFS',max(r[6] for r in rows),'total PCM bytes',sum(p.stat().st_size for p in raw.glob('*.wav')))
if __name__=='__main__':run()
