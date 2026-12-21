"""Procedural foley, no outside samples."""
from pathlib import Path
import numpy as np,wave
rng=np.random.default_rng(773)
out=Path(__file__).resolve().parents[1]
fs=48000
mix=np.zeros((int(6.4*fs),2))
def add(f,y,p=0):
    start=round(fs*(f-1)/30); sm=y[:len(mix)-start]
    mix[start:start+len(sm)]+=sm[:,None]*np.sqrt([1-p,1+p])
def axis(d):return np.arange(round(fs*d))/fs
def noise(t,sz):
    v=rng.normal(size=len(t))
    return np.convolve(v,np.ones(sz)/np.sqrt(sz),'same')
def tone(f,hz,amp,rate,dur=.54,p=0,atk=.001,delta=0):
    t=axis(dur)
    add(f,amp*np.sin(2*np.pi*(hz*t+delta*.029*(1-np.exp(-t/.029))))*(1-np.exp(-t/atk))*np.exp(-rate*t),p)
def click(f,v=1,p=.35,mul=1):
    t=axis(.23)
    add(f,v*(noise(t,5)*.1+noise(t,28)*.2)*np.exp(-95*t),p)
    for n,a,r in [(190,.14,29),(480,.044,31),(807,.059,58),(1786,.06,40),(3242,.025,89)]:tone(f,n*mul,v*a,r,.24,p,delta=59)
def ring(f,v=1,h=1):
    for n,a,r in [(1640,.037,6.3),(1723,.033,7.4),(2817,.041,9.2),(3993,.012,12),(4597,.015,16),(5167,.011,21)]:
        tone(f,n*h,v*a,r,1.37,-.12,atk=.0017)
def air(f,v,d,sz,p=-.19):
    t=axis(d)
    add(f,noise(t,sz)*v*np.sin(np.pi*t/d)**1.88,p)
air(3,.046,.55,90)
click(5,.43,-.04,.7);ring(11,.57,.987);ring(17,.33)
click(30,.68,.36,1.35);click(31.5,.45,.28,.83)
air(32,.032,.542,9,.37);air(30,.035,.658,74,.36)
tone(32,502,.019,4.3,.46,.41,.046,delta=-248)
click(50,.62,.4,.75);ring(50,.23,1.03)
air(66,.041,.4,44,.41)
tone(77.4,109,.22,18,.51,.42,delta=40);click(78,.46,.35,.49);click(81,.20,.38,.57)
air(93,.057,.403,66,.28);click(104.8,1,.34,.58);click(106,.87,.34,1.07)
ring(106,.45,.97);ring(109,.21,1.03)
click(118,.44,-.027,1.48);click(120.6,.75,.05,.89)
air(116,.04,.342,6,-.27)
for j in range(5):click(119+j*1.36,.17+j*.028,-.26,1.21+j*.13)
tone(123,577,.033,6,.48,-.33,.05,delta=-364)
air(126,.095,.20,24,-.53)
click(131.3,1.14,-.31,.65);tone(131.6,256,.105,12,.38,-.31,.001,323)
t=axis(.63)
add(137.35,(.308*noise(t,68)+.135*noise(t,5))*np.exp(-16*t)*(1-np.exp(-t/.003)),-.45)
tone(137.35,64,.53,12,.59,-.19,.001,192);tone(137.58,115,.187,21,.52,-.54,.002,336)
air(137.6,.073,.23,18,-.74);ring(139.5,.99);ring(141.4,.52,1.087);ring(146,.72,.965)
click(147.4,.78,-.26,.72);click(151.2,.29,-.23,1.27)
ring(151.5,.45,.991);ring(158.2,.3);ring(165,.17,1.02);ring(171,.09)
for d,g in [(.024,.098),(.041,.065),(.063,.054),(.099,.054),(.148,.028)]:
    n=round(d*fs);mix[n:]+=g*mix[:-n,::-1]
mix=np.tanh(mix*1.44);mix*=.862/np.max(abs(mix))
with wave.open(str(out/'HOYO-BooM.wav'),'wb') as w:
    w.setparams((2,2,fs,0,'NONE','not compressed'))
    w.writeframes(np.int16(mix*32767).tobytes())
print('RMS',np.sqrt(np.mean(mix**2)))

