"""Movie exports for the five impact studies, 60 fps + original cue-aligned Foley."""
from throws import *
import wave
from cost import observe
import csv
def score_prop(i):
    hz=48000
    rng=np.random.default_rng(821+i)
    mix=np.zeros((COUNT*hz//RATE,2))
    def play(at,hz0,gain,decay,pan=0,bend=0,harm=.22):
        start=round(at*hz)
        s=np.arange(min(int(6*decay*hz),len(mix)-start))/hz
        w=tau*hz0*s-bend*np.exp(-69*s)
        src=(np.sin(w)+harm*np.sin(w*2.009)+harm*.5*np.sin(3.91*w+.17))
        y=gain*src*(1.-np.exp(-1143*s))*np.exp(-s/decay)
        mix[start:start+len(s)]+=col(y)*np.sqrt([1.-pan,1.+pan])
    def noise(at,length,f0,f1,gain,pan=0,attack=.24):
        start=round(at*hz)
        n=min(len(mix)-start,round(length*hz))
        u=np.linspace(0,1,n)
        k=np.fft.rfftfreq(n,1/hz)
        z=np.fft.irfft(np.fft.rfft(rng.normal(size=n))*np.exp(-(k/f1)**2)*(1-np.exp(-(k/f0)**2)),n=n)
        z*=gain/np.std(z)*np.sin(pi*u**attack)**3
        mix[start:start+n]+=col(z)*np.sqrt([1.-pan,1.+pan])
    # A glint, loading motion, a passing rush and an impact transient.
    key=[659.25,880.,329.63,784.,523.25][i]
    play(.042,key,.089,.291,-.21)
    play(.161,key*1.5,.08,.249,-.31)
    noise(.49,.55,75,404,.058,-.4,1.26)
    noise(.763,.617,340,2010,.052,.41,.76)
    noise(1.026,.52,105,714,.101,-.046,1.56)
    play(1.491,[65,89,50,91,68][i],.51,.169,bend=12)
    noise(1.478,.43,50,512,.247)
    noise(1.483,.294,834,6600,.093,attack=.137)
    for j in range(3):
        play(1.565+j*.084,key*[.25,.375,.5][j],.129,.316,-.27+.26*j)
    if i==0:
        for j in range(51):
            r=rng.choice([1.,1.25,1.5,2.,2.5,3.])*1.5
            play(1.524+1.37*rng.random()**1.87,key*r,.03+.028*rng.random(),.078,rng.uniform(-.86,.86),harm=.54)
    elif i==1:
        for j in range(5):
            noise(.071+j*.274,.047,790,5201,.098,(-1)**j*.27)
            play(.072+j*.274,1067+j%2*305,.077,.025)
        for j in range(37):
            play(1.51+.757*rng.random(),key*rng.choice([2,2.5,3,3.75,4]),.038,.126,rng.uniform(-.8,.8))
        for j in range(4):play(2.32+.138*j,1420+155*(j%2),.091,.072,.31*(-1)**j)
    elif i==2:
        noise(1.48,1.33,36,411,.146)
        for j in range(72):noise(1.5+1.37*rng.random(),.014+.038*rng.random(),840,4120,.061,rng.uniform(-.9,.9))
        for j in range(4):play(1.897+.138*j,key*[1.,1.5,2.,3.][j],.136,.226)
    elif i==3:
        for j in range(28):
            at=1.514+j*.043
            noise(at,.127,1456,8240,.049,rng.uniform(-.9,.9))
            play(at,key*rng.choice([.5,.625,.75,1.,1.5,2.]),.103,.071,.62*sin(9*at),bend=13.)
    else:
        for j in range(5):
            noise(1.5+j*.21,.294,365,2231,.103,(-1)**j*.5,.64)
            play(1.51+j*.21,172+j*19,.141,.087,bend=8.)
    for j,x in enumerate([1.,1.25,1.5,2.]):play(2.574+.107*j,key*x,.058,.241,.48*sin(j*3.5))
    for k in range(12):
        n=int((.041+.0261*k)*hz)
        mix[n:]+=mix[:-n,::-1]*.068*np.exp(-.159*k)
    mix*=col(np.clip(np.arange(len(mix))[::-1]/(hz*.38),0,1))
    dst=TD/f'{i+1:02}.wav'
    with wave.open(str(dst),'wb') as w:
        w.setparams((2,2,hz,0,'NONE','not compressed'))
        w.writeframes((.887*32767*np.tanh(mix*1.63)).astype('<i2').tobytes())
    return dst

def render_prop(n):
    folder=TD/'orbit';folder.mkdir(exist_ok=True)
    scene=Shot(1080,4,n)
    st=f'{n:02}'
    report=[]
    log(st,'begin')
    try:
        with writer(TD/(st+'.mp4'),scene.size,audio=score_prop(n-1)) as push:
            for i in range(COUNT):
                t=sim_time(i/RATE)
                data=scene.draw(t)
                push(data)
                meshes=scene.shop.frozen
                report.append([i,round(t,5),sum(v for m,v in meshes),sum(m.count//3*v for m,v in meshes)])
                if i in [18,61,95,123,144,179]:
                    im=Image.frombytes('RGB',scene.size,data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                    im.save(TD/f'{st}-{i}.png',compress_level=3)
                if i%30==0:assert scene.c.error=='GL_NO_ERROR'
        log(st,'main')
        with writer(folder/(st+'.mp4'),scene.size) as push:
            for i in range(162):
                t=.432 if n!=3 else .458
                push(scene.draw(t,angle=-1.18+2.65*i/161))
        assert scene.c.error=='GL_NO_ERROR'
        log(st,'orbit')
        with (TD/f'{st}-cost.csv').open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['frame','dt','instances','triangles']);w.writerows(report)
    finally:scene.c.release()

if __name__=='__main__':
    for n in (map(int,sys.argv[1:]) if len(sys.argv)>1 else range(1,6)):render_prop(n)
