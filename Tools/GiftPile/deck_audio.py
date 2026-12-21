"""Split the author's deterministic cues, including ringing tails. Reassemble for PCM validation."""
from pathlib import Path
import json, wave, numpy as np
root=Path(__file__).resolve().parents[2]
src=root/'Art/JingleBell'
D=root/'app/src/main/res/raw'
D.mkdir(parents=True,exist_ok=True)
out=root/'output/GiftPile/LeftDeck'
with wave.open(str(src/'HOYO-BooM.wav')) as w:
    assert w.getparams()[:3]==(2,2,48000)
    ref=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)
timings={'lift':3,'open':30,'stop':50,'draw':66,'seat':77.4,'close':93,'lock':104.8,'press':116,'snap':131.3,'boom':137.35}
parts={k:np.zeros_like(ref,dtype=float) for k in timings}
bell=np.zeros_like(ref,dtype=float)
# Evaluate only the original foley synthesis, omitting all output and file access.
code=(src/'Source/sound.py').read_text(encoding='utf-8-sig')
assert code.index("with wave.open")>code.index("for d,g in")
first=code[code.index("rng=np.random"):code.index("air(3,.046")]
def add(f,y,p=0):
    key=next(k for k in reversed(timings) if timings[k]<=f)
    start=round(48000*(f-1)/30)
    sm=y[:len(ref)-start,None]*np.sqrt([1-p,1+p])
    parts[key][start:start+len(sm)]+=sm
    if f==50 and len(y)==round(1.37*48000):bell[start:start+len(sm)]+=sm
env={'np':np,'out':out,'Path':Path,'__file__':str(src/'Source/sound.py')}
exec(first,env)
env['add']=add
exec(code[code.index("air(3,.046"):code.index('for d,g in')],env)
def reverb(mix):
    exec(code[code.index('for d,g in'):code.index('mix=np.tanh')],dict(fs=48000,mix=mix))
for p in list(parts.values())+[bell]:reverb(p)
total=sum(parts.values())
refmix=np.tanh(total*1.44)
gain=.862/np.max(abs(refmix))
assert np.max(abs(np.int16(refmix*gain*32767).astype(int)-ref))<=1
# Distribute the same master limiter gain among overlapping cues, so the summed PCM remains identical.
linear=np.divide(refmix,total,out=np.full_like(refmix,1.44),where=abs(total)>1e-10)*gain*32767
pcm=np.stack([np.rint(v*linear).astype(np.int32) for v in parts.values()])
resid=ref-pcm.sum(axis=0)
np.put_along_axis(pcm,np.argmax(abs(pcm),axis=0)[None,:,:],np.take_along_axis(pcm,np.argmax(abs(pcm),axis=0)[None,:,:],axis=0)+resid[None,:,:],axis=0)
assert np.array_equal(pcm.sum(0),ref)
info={}
def save(key,p,start):
    assert np.max(abs(p))<=32767
    end=min(len(p),np.where(np.any(p!=0,axis=1))[0][-1]+16)
    data=p[start:end].astype('<i2').tobytes()
    assert len(data)<1e6
    with wave.open(str(D/('jb_'+key+'.wav')),'wb') as w:
        w.setparams((2,2,48000,0,'NONE',''));w.writeframes(data)
    info[key]=[start,int(end),round(len(data)/192000,4)]
for k,v in zip(parts,pcm):save(k,v,round(48000*(timings[k]-1)/30))
save('bell',np.tanh(bell*1.44)*gain*32767,round(48000*49/30))
print(info)
check=np.zeros_like(ref,dtype=int)
for k in parts:
    with wave.open(str(D/('jb_'+k+'.wav'))) as w:
        a,b,_=info[k]
        check[a:b]+=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)
assert np.array_equal(ref,check)
(out/'audio.json').write_text(json.dumps(dict(original='Art/JingleBell/HOYO-BooM.wav',rate=48000,stereo=True,peak_pcm_error=0,stems=info),indent=2))

