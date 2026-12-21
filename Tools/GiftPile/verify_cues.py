from pathlib import Path
import wave,json
import numpy as np
root=Path(__file__).resolve().parents[2]
D=root/'output/GiftPile/LeftDeck/Pico'
x=np.fromfile(D/'game.f32','<f4').astype(float)
n=2**int(np.ceil(np.log2(len(x)+60000)))
y=np.fft.rfft(x,n)
ss=np.r_[0.,np.cumsum(x*x)]
events={}
for p in sorted((root/'app/src/main/res/raw').glob('jb*.wav')):
 with wave.open(str(p),'rb') as f:
  assert f.getframerate()==48000
  a=np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,2).mean(1)/32768.
  a=a[:len(a)//4*4].reshape(-1,4).mean(1)
  m=len(a)
  cor=np.fft.irfft(y*np.conj(np.fft.rfft(a,n)),n)[:len(x)-m+1]/np.sqrt(np.maximum(1e-6,(ss[m:]-ss[:-m])*(a@a)))
  picks=[]
  for i in range(15):
   at=np.argmax(cor)
   if cor[at]<.22: break
   picks.append([round(float(at)/12000,3),round(float(cor[at]),3)])
   cor[max(0,at-3600):at+3600]=0
  events[p.stem]=sorted(picks)
  print(p.stem,len(picks),picks[:3])
(D/'cue_matches.json').write_text(json.dumps(events,indent=2))

