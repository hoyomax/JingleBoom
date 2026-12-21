"""Render V2, motion-replay angles and cue-synced stereo without replacing earlier work."""
from feast import *
import wave as pcm
from check import read_file
from showtime import play
def sound(n):
    # All Foley is synthesized here. A two-stage snap and squeal vs. a deep fire billow with flying whistles.
    hz=48000;ginger=n==4
    rng=np.random.default_rng(n+990)
    out=np.zeros((int(3.8*hz),2))
    def put(at,pan,y):
        j=round(at*hz);z=min(len(y),len(out)-j)
        if z<=0:return
        out[j:j+z]+=col(y[:z])*np.sqrt([1.-pan,1.+pan])
    def whistle(at,f,end,d,g,pan=.0,r=.15):
        t=np.arange(int(d*hz))/hz
        tone=tau*(f*t+(end-f)*t*t/(2*d))
        y=(np.sin(tone)+r*np.sin(2.01*tone)+.07*np.sin(3.04*tone))
        put(at,pan,y*g*np.sin(pi*(t/d)**.544)**2)
    def hit(at,f,d,v,pan=.0):
        u=np.arange(round(hz*d*4.6))/hz
        z=tau*f*u-3.72*np.exp(-u*103)
        put(at,pan,v*(np.sin(z)+.29*np.sin(2.009*z)+.191*np.sin(4.134*z))*np.exp(-u/d)*(1.-np.exp(-u*1903)))
    def air(at,d,lo,hi,v,pan=.0,r=.4):
        u=np.arange(int(hz*d))/hz
        a=rng.normal(size=len(u))
        f=np.fft.rfftfreq(len(u),1/hz)
        y=np.fft.irfft(np.fft.rfft(a)*np.exp(-(f/hi)**2)*(1-np.exp(-(f/lo)**2)),n=len(a))
        put(at,pan,v*y/np.std(y)*np.sin(pi*(u/d)**r)**2)
    base=783.99 if ginger else 329.63
    for k in range(3):hit(.047+k*.123,base*[.75,1.,1.5][k],.119,.064,-.31+.23*k)
    air(.31,.641,150,545,.057,-.28,.8)
    air(.76,.743,80,1477,.072,.29,.78)
    if ginger:whistle(.705,246,762,.426,.133,-.26)
    else:air(.724,.793,54,421,.12,-.12,.83)
    air(1.472,.35,64,811,.263,.0,.202)
    hit(1.493,97 if ginger else 63,.158,.52)
    if ginger:
        for j in range(23):
            at=1.49+.507*rng.random()**2
            pan=rng.uniform(-.79,.79)
            air(at,.027+rng.random()*.03,810,6471,.11,pan,.363)
            hit(at,rng.choice([442.,663.,882.,1104.,1327.]),.061,.061,pan)
        # Squeaky panic with a small catch at the top.
        whistle(1.65,364,1311,.29,.173,-.16,.248)
        whistle(1.878,1247,697,.25,.113,.141)
        for j in range(5):whistle(2.258+j*.1,499.+61*j,393.+72*j,.098,.087,-.34+j*.143)
        whistle(2.876,927,184,.431,.124,.378)
    else:
        hit(1.518,42,.257,.361)
        air(1.457,1.221,40,382,.205,.0,.247)
        air(1.49,.769,210,5067,.093,.0,.205)
        for j in range(68):
            air(1.52+1.37*rng.random(),.017+.056*rng.random(),1231,5164,.056,rng.uniform(-.95,.95))
        for k in [-1,1]:
            air(1.991+k*.194,.714,186,2804,.139,.69*k,.768)
            whistle(2.033+k*.14,585+k*147,127,.727,.122,.73*k)
    for j in [-1,1]:
        stamp=(.716+.157*j) if ginger else (.641+.068*j)
        beat=min(np.linspace(1.5,3.8,750),key=lambda x:abs(timing(x)-stamp))
        air(beat,.17,356,3550,.104,.57*j,.19)
        hit(beat,254 if ginger else 122,.128,.15,.57*j)
        for k in range(21):
            hit(beat+rng.random()*.367,rng.choice([1046.,1319.,1568.,2093.]),.088,.028,.59*j)
    for k in range(10):
        shift=round((.036+.026*k)*hz)
        out[shift:]+=out[:-shift,::-1]*.091*np.exp(-.17*k)
    out*=np.clip(np.arange(len(out))[::-1,None]/(hz*.44),0.,1.)
    p=RETAKE/f'{n:02}.wav'
    with pcm.open(str(p),'wb') as stream:
        stream.setparams((2,2,hz,0,'NONE','not compressed'))
        stream.writeframes((32767*.884*np.tanh(1.47*out)).astype('<i2').tobytes())
    return p
def film(n):
    log('take',n)
    sc=Feast(1080,4,n)
    try:
        with writer(RETAKE/f'{n:02}.mp4',sc.size,audio=sound(n)) as push:
            for i in range(228):
                t=timing(i/60)
                data=sc.draw(t)
                push(data)
                if i in (26,73,97,118,126,134,142,157,177):
                    im=Image.frombytes('RGB',sc.size,data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                    im.save(RETAKE/f'{n:02}-{i}.png',compress_level=2)
                    log(n,'frame',i,t)
                if i%12==0:assert sc.c.error=='GL_NO_ERROR'
        with writer(RETAKE/f'{n:02}-orbit.mp4',sc.size) as push:
            for i in range(156):
                t=.377 if n==4 else .474
                angle=-1.239+2.671*smooth(i/155)
                push(sc.draw(t,angle))
                if i%12==0:assert sc.c.error=='GL_NO_ERROR'
    finally:sc.c.release()
    log('done',n)
def combine():
    src=[RETAKE/f'{i:02}.mp4' for i in (4,5)]
    play(RETAKE,src,'preview',3.8)
    play(RETAKE,[TD/f'{i:02}.mp4' for i in (1,2,3)]+src,'all',3.8)
    play(RETAKE,[RETAKE/f'{i:02}-orbit.mp4' for i in (4,5)],'orbit',2.6,False)
    report=[]
    for p,c,a in [('04',228,True),('05',228,True),('preview',456,True),('all',1140,True),
                   ('04-orbit',156,False),('05-orbit',156,False),('orbit',312,False)]:
        report.append(read_file('Throws/V2/'+p+'.mp4',c,a)[0])
    (RETAKE/'qa.json').write_text(json.dumps(report,indent=2))
    print('PASS',len(report),flush=True)
if __name__=='__main__':
    for n in (4,5):film(n)
    combine()
