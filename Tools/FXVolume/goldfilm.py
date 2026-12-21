"""Render the new synchronized titles at 60 Hz without changing the previous delivery."""
from gilded import *
from produce import log,writer,clock,score
import sys
import wave as pcm
def master(n,solo=False):
    original=OUT/'audio'/f'{n:02}.wav'
    if not original.exists():
        original.parent.mkdir(exist_ok=True);score(n-1)
    with pcm.open(str(original),'rb') as r:
        a=np.frombuffer(r.readframes(r.getnframes()),dtype='<i2').reshape(-1,2).astype(float)/32768.
    hz=48000
    if solo:a=a[hz*3+hz*3//4:hz*8].copy()
    offset=.024 if solo else 3.774
    key=[60,67,58,62,64,59,65,61,57,63,60,55][n-1]
    rng=np.random.default_rng(145+n)
    def ping(dt,f,amp,pan,d):
        i=round((offset+dt)*hz)
        u=np.arange(min(len(a)-i,int(hz*d*6)))/hz
        v=tau*f*u
        y=np.sin(v+.31*np.exp(-130.*u))+.284*np.sin(2.012*v)+.196*np.sin(2.813*v)+.14*np.sin(4.21*v)
        y*=amp*np.exp(-u/d)*(1.-np.exp(-u*540.))
        a[i:i+len(y)]+=np.outer(y,np.sqrt([1.-pan,1.+pan]))
    for i,k in enumerate([12,19,24,28,31]):
        f=440*2**((key+k-69.)/12)
        ping(.14+.27*i,f,.061,-.56+.28*i,.162 if i<4 else .51)
    for i in range(85):
        u=rng.random()
        f=440*2**((key+rng.choice([24,28,31,36,43])-69.)/12)
        ping(u*2.6,f,.006+.005*rng.random(),-.58+u*.95,.06+.07*rng.random())
    for dt in (.07,1.17,1.369,3.525):
        ping(dt,3335,.032,.52 if n in (3,7,12) else -.52,.139)
    if solo:
        a*=np.clip(np.arange(len(a))[:,None]/(hz*.12),0.,1.)
        a*=np.clip((len(a)-np.arange(len(a)))[:,None]/(hz*.38),0.,1.)
    path=GD/('solo.wav' if solo else f'{n:02}.wav')
    with pcm.open(str(path),'wb') as w:
        w.setparams((2,2,hz,0,'NONE','not compressed'))
        w.writeframes((np.clip(a,-.994,.994)*32767).astype('<i2').tobytes())
    return path
def film(n,solo=False):
    stem='solo' if solo else f'{n:02}'
    log(stem,'start')
    sc=(GoldScene if solo else GoldHat)(1080,4,n)
    try:
        with writer(GD/(stem+'.mp4'),sc.size,audio=master(n,solo)) as push:
            for i in range(255 if solo else 492):
                t=i/60-.024 if solo else clock(i/60,n)
                data=sc.draw(t)
                push(data)
                if i==(93 if solo else 321):
                    im=Image.frombytes('RGB',sc.size,data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                    im.save(GD/(stem+'.png'),compress_level=2)
                if i%120==0:
                    log(stem,i)
                    assert sc.c.error=='GL_NO_ERROR'
        log(stem,'OK')
    finally:sc.c.release()
if __name__=='__main__':
    for opt in sys.argv[1:]:
        if opt=='solo':film(1,True)
        else:film(int(opt))
