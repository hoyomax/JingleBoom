"""Prepare the supplied Noel AI takes and export PCM for both editions of the game."""
from pathlib import Path
import csv, shutil, subprocess, wave, os, hashlib
import numpy as np
root=Path(__file__).resolve().parents[2]
recordings=root.parent/"sounds"
raw=root/'app/src/main/res/raw'
cues=root/'Art/ClockworkSelector/Noel/Audio/Cues'
cuts=recordings/'剪辑'
backup=recordings/'原版备份'
backup.mkdir(exist_ok=True)
sr=48000
ff=shutil.which('ffmpeg') or 'C:/Program Files/DownloadHelper CoApp/ffmpeg.exe'
def readfile(n):
    f=recordings/f'jimeng-2026-12-21-{n}.mp3'
    cmd=[ff,'-v','error','-nostdin','-i',str(f),'-ac','2','-ar',str(sr),'-f','f32le','-']
    return np.frombuffer(subprocess.check_output(cmd),'<f4').astype(np.float64).reshape(-1,2)
def save(p,z):
    p.parent.mkdir(parents=True,exist_ok=True)
    assert np.isfinite(z).all() and 0<abs(z).max()<1
    with wave.open(str(p),'wb') as fp:
        fp.setparams((2,2,sr,len(z),'NONE',''))
        fp.writeframes((z*32767).round().astype('<i2').tobytes())

# These are seconds from the decoded audio, after MP3 delay correction.
A,B,C='5983','8144','8850'
take={n:readfile(n) for n in (A,B,C)}
seg={
 A:[(.085,3.278),(4.397,5.938),(7.076,10.267),(11.675,12.103),(13.186,13.839),(14.371,16.086),(16.597,17.520),(18.348,20.233),(20.896,22.794),(23.423,24.194)],
 B:[(.013,1.941),(2.691,4.986),(5.318,5.864),(6.908,8.502),(8.815,10.033),(11.008,11.910),(12.743,13.255),(13.679,15.122),(15.408,16.432),(17.422,19.898),(20.373,23.413)],
 C:[(.011,3.858),(4.777,6.831),(7.915,11.082),(11.799,12.218),(13.305,14.096),(14.738,16.453),(16.921,17.372),(18.496,19.577),(21.118,22.729),(23.493,24.444),(25.555,27.595),(28.618,30.421),(31.487,32.252),(33.432,33.976),(34.826,36.294),(36.866,37.617),(38.849,39.668),(40.145,40.687),(41.932,43.030),(43.416,45.613),(46.770,48.193)]}
def fade(z,a=.002,b=.032):
    z=z.copy()
    for v,delay in [(z,a),(z[::-1],b)]:
        m=min(len(z)//3,round(delay*sr))
        v[:m]*=np.sin(np.linspace(0,np.pi/2,m))[:,None]**2
    return z
def get(n,start,end):
    assert 0<=start<end<=len(take[n])/sr
    return take[n][round(start*sr):round(end*sr)]
def loop(n,start,end,duration):
    x=get(n,start,end).copy()
    m=round(duration*sr)
    x-=x.mean(axis=0)
    # Progressively blend the tail onto the beginning, put the loop join
    # in contiguous original samples, and leave nonzero energy at the seam.
    a=np.linspace(0,np.pi/2,m)[:,None]
    return np.vstack([x[m:-m],x[-m:]*np.cos(a)+x[:m]*np.sin(a)])
def resample(z,speed):
    if speed==1:return z
    t=np.arange(0,len(z)-1,speed)
    return np.column_stack([np.interp(t,np.arange(len(z)),ch) for ch in z.T])
def level(x,db,peak=-2):
    a=np.max(np.abs(x))
    energy=np.sqrt(np.mean(x[:len(x)//960*960].reshape(-1,1920)**2,axis=1))
    val=np.max(energy)
    return x*min(10**(db/20)/max(val,1e-8),10**(peak/20)/a)
def takepart(n,a,b,d=-16,rate=1):
    return level(fade(resample(get(n,a,b),rate)),d)
def mix(*stems):
    out=np.zeros((max(round(t*sr)+len(v) for t,v in stems),2))
    for t,v in stems:
        k=round(t*sr)
        out[k:k+len(v)]+=v
    return out
with (root.parent/'演示/AI音效/音效切割表.csv').open(encoding='utf-8-sig') as h:
    rows=list(csv.reader(h))[1:]
assert len(rows)==21
for p in raw.glob('*.wav'):
    if p.stem.startswith('gift_'): continue
    if not (backup/p.name).exists():shutil.copyfile(p,backup/p.name)
edits=[]
for key,group in [(A,'A_轮盘'),(B,'B_礼物枪'),(C,'AB_合并')]:
    for part,(a,b) in enumerate(seg[key]):
        num=part+(10 if key==B else 0)
        name=rows[num][3]
        save(cuts/group/name,fade(get(key,a,b)))
        edits.append((num+1,rows[num][2],key,a,b,group+'/'+name))
# First two beds are looped by SoundPool. Align close, lock and shot to
# the mechanism, with no long lead-in or double trigger from adjacent cues.
parts=[
 (C,loop(C,.575,3.176,.244),-16),
 (A,loop(A,4.645,5.774,.121),-18),
 (A,takepart(A,7.112,10.175),-16),
 (C,takepart(C,11.836,11.944),-18),
 (A,takepart(A,13.216,13.451,-16,.94),-22),
 (A,takepart(A,14.445,16.074,-16,.95),-15),
 (A,mix((0,takepart(A,16.632,16.945,-18)),(.076,takepart(A,17.227,17.452,-14,.86))),-15),
 ('5983 + 8850',mix((0,takepart(A,18.404,20.143,-16,1.10)),(.04,takepart(C,18.555,19.534,-22,.84))),-14),
 (C,takepart(C,21.195,22.579),-14),
 (C,mix((0,takepart(C,23.535,23.848,-15,.93)),(.058,takepart(C,23.963,24.375,-20))),-14),
 (C,takepart(C,25.644,27.517,-17,1.24),-16),
 (B,takepart(B,2.724,4.971,-17,.89),-25),
 (B,takepart(B,5.357,5.835,-15,1.16),-18),
 (C,takepart(C,33.46,33.94,-15,1.08),-16),
 (B,takepart(B,9.18,9.426,-17,.84),-19),
 (C,takepart(C,36.927,37.536),-17),
 (B,takepart(B,12.755,13.177),-19),
 ('8850 + 8144',mix((0,takepart(C,40.193,40.598,-15)),(.012,takepart(B,14.466,14.997,-18,1.1))),-16),
 (B,mix((0,takepart(B,15.53,15.791,-21)),(.126,takepart(B,16.153,16.39,-17))),-18),
 (C,takepart(C,44.786,45.53,-16,1.13),-16),
 ('8850 + 8144',mix((0,takepart(C,46.831,48.197,-9)),(.025,takepart(B,21.132,22.126,-15)),(.296,takepart(B,22.336,23.415,-24))),-9),
 # Separate completion transient. A weighted stop, returning brass catch
 # and one pitch-shifted bell decay. No melodic points or counting sound.
 ('8144 + 8850',mix((0,takepart(B,19.537,19.855,-14,.79)),(.116,takepart(C,43.462,43.878,-17)),(.147,takepart(C,28.651,29.07,-22,.64))),-14)]
masters={f.stem.lower():f for f in cues.glob('*.wav')}
targets=[]
for i,(src,z,db) in enumerate(parts):
    file=rows[i][3] if i<21 else 'noel_win.wav'
    name=rows[i][2] if i<21 else '满格解锁'
    # Trim any codec silence before the onset, with a 4 ms pre-roll.
    if i>=2:
        lead=np.where(np.max(np.abs(z),axis=1)>.035*abs(z).max())[0][0]
        z=fade(z[max(0,lead-round(.004*sr)):],.0015,.022)
    z=level(z,db,-1.4)
    save(raw/file,z)
    if file.startswith('noel_'):shutil.copyfile(raw/file,masters[Path(file).stem[5:]])
    targets.append((i+1,name,src,file,round(len(z)/sr,4),'循环' if i<2 else '单次',hashlib.sha256((raw/file).read_bytes()).hexdigest()))
for file,head,data in [('候选切点.csv','序号 名称 来源尾号 起点秒 终点秒 文件',edits),('游戏选用.csv','序号 名称 来源尾号 文件 长度秒 播放 SHA256',targets)]:
    with (cuts/file).open('w',encoding='utf-8-sig',newline='') as h:
        w=csv.writer(h);w.writerow(head.split());w.writerows(data)
print(len(edits),'takes,',len(targets),'installed, including completion')

# Keep the spatial bank current after rebuilding the original stereo mix.
import runpy
runpy.run_path(str(root/'Tools/Noel/gift_sounds.py'),run_name='__main__')
