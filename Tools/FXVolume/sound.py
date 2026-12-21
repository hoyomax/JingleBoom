"""Original stereo celesta, orchestral pad and Foley for each event. No samples."""
import numpy as np
import wave
from stage import OUT
from math import pi
def score(s):
    rng=np.random.default_rng(75+s)
    hz=48000
    n=int(8.2*hz)
    A=np.zeros((n,2))
    def put(t,y,pan=0):
        a=round(t*hz)
        if a<n:
            l=min(n-a,len(y));A[a:a+l]+=y[:l,None]*np.sqrt([1-pan,1+pan])
    def time(d):return np.arange(int(d*hz))/hz
    def note(t,key,amp,pan=0,decay=.51,style=0):
        f=440*2**((key-69)/12)
        u=time(4.5*decay)
        w=2*pi*u*f
        if style==0:
            a=np.sin(w)+.33*np.sin(w*2.006)*np.exp(-u*6)+.15*np.sin(w*3.97)*np.exp(-u*9)+.12*np.sin(w*5.43)*np.exp(-u*11)
            a*=1-np.exp(-u*400)
        elif style==1:
            a=(np.sin(w)+.51*np.sin(.998*w+.21)+.33*np.sin(w*2.003)+.125*np.sin(w*3))*(1-np.exp(-u*5.7))
        else:
            a=(np.sin(w-4.2*np.exp(-u*79))+.33*np.sin(w*2))*(1-np.exp(-u*280))
        put(t,amp*a*np.exp(-u/decay)*np.clip((u[-1]-u)*30,0,1),pan)
    def air(t,d,lo,hi,amp,pan=0,tilt=1):
        u=time(d);z=rng.standard_normal(len(u))
        c=np.fft.rfftfreq(len(u),1/hz)
        w=np.fft.irfft(np.fft.rfft(z)*np.exp(-(c/hi)**2)*(1-np.exp(-(c/lo)**2)),n=len(u))
        w/=np.std(w)
        put(t,w*np.sin(pi*(u/d)**tilt)**3*amp,pan)
    base=[60,67,58,62,64,59,65,61,57,63,60,55][s]
    for t,shift,notes,dec in [(0,0,[0,4,7,14],.91),(1.43,-5,[0,4,7,9],.82),(2.49,-2,[0,5,7,10],.45),
         (3.4,0,[0,4,7,14],.73),(4.43,-5,[0,4,7,12],.77),(5.45,-2,[0,5,7,10],.63),(6.51,0,[0,4,7,12],.56)]:
        for j,v in enumerate(notes):note(t,base-12+shift+v,.057,(-1)**j*.42,dec,1)
        note(t,base-24+shift,.20,0,.264,2)
    for j,v in enumerate([7,12,16,19,24,28,31,36]):
        note(.087+j*.168,base+v,.114-.007*j,-.42+j*.05,.48)
    air(.61,1.06,111,630,.055,-.23,1.8);air(.91,.95,780,2700,.028,.26,1.48)
    air(1.282,.514,60,250,.13,-.41);air(1.449,.735,250,1100,.048,.48)
    for j in range(36):
        note(1.44+1.28*rng.random(),base+rng.choice([16,19,24,28,31,36]),.014+rng.random()*.013,rng.uniform(-.8,.8),.16)
    for t,o in [(2.415,12),(2.56,19),(2.698,24)]:note(t,base+o,.14,.41,.74)
    air(2.86,.58,70,440,.108,.28,1.86)
    air(3.35,.46,80,850,.089,.0,.4)
    air(3.31,1.16,680,6800,.021,-.2,.49)
    u=time(.9)
    put(3.396,.52*np.sin(2*pi*(53*u-3.2*np.exp(-41*u)))*np.exp(-10*u)*(1-np.exp(-320*u)))
    for j,v in enumerate([0,7,12,16,19,24,28,31,36]):
        note(3.41+j*.059,base+v,.18-.012*j,-.6+j*.15,.52)
    for j in range(74):
        note(3.5+1.1*rng.random(),base+rng.choice([16,19,24,28,31,36]),.013*rng.random(),rng.uniform(-1,1),.094)
    for j,v in enumerate(([16,12,19,21,16,14,12,7,12,19] if s%2==0 else [12,16,19,24,19,16,14,11,12,24])):
        j0=(s//2)%3
        v=(v, [19,16,12,7,11,14,19,16,12,24][j], [7,11,14,19,24,19,14,16,19,12][j])[j0]
        note(4.17+j*.262+.038*(j%2)*(s%3-1),base+v,.132,-.2+.045*j,.47)
    air(6.83,.68,140,1700,.017,-.2)
    for k in range(31):
        delay=int((.048+k*.0291)*hz)
        A[delay:]+=A[:-delay,::-1]*(.084*np.exp(-.113*k))
    A*=np.clip((n-np.arange(n))[:,None]/(hz*.37),0,1)
    A=.87*np.tanh(1.65*A)
    file=OUT/'audio'/f'{s+1:02}.wav'
    with wave.open(str(file),'wb') as out:
        out.setnchannels(2);out.setframerate(hz);out.setsampwidth(2)
        out.writeframes((32767*A).astype('<i2').tobytes())
    print(file.name,'rms',np.sqrt(np.mean(A*A)),flush=True)

if __name__=='__main__':
    for s in range(2):score(s)
