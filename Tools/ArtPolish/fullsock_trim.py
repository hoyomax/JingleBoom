from pathlib import Path
import numpy as np
from PIL import Image
out=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon/knit_v5/11_sock'
def save(img,f):
    im=Image.fromarray(np.round(img.clip(0,255)).astype('uint8'))
    if f in ['T_Flax','T_Crimson','T_Cinder']:im=im.resize((320,320),Image.Resampling.LANCZOS)
    if f in ['T_Darn','T_Darn_N']:im=im.resize((512,512),Image.Resampling.LANCZOS)
    im.save(out/(f+'.png'))
t=np.arange(1024)/1024;x,y=np.meshgrid(t,t)
phase=(x-y+.011*np.sin(x*6.283))%1
bright=np.array([248,240,226])
ruby=np.array([181,14,29])
s=np.clip((np.cos(phase*6.283185)-.064)*185+.5,0,1)
color=bright+(ruby-bright)*s[:,:,None]
color=color+((np.cos(phase*6.28)+1)*6.1)[:,:,None]
save(color,'T_Mint')
rng=np.random.default_rng(716);X,Y=np.meshgrid(np.arange(1024),np.arange(1024))
loom=np.sin(2*np.pi*X/8)*np.cos(2*np.pi*Y/8)*16+np.cos(2*np.pi*X/4)*7+np.cos(2*np.pi*Y/4)*7
loom+=rng.standard_normal(x.shape)*10.5
stripe=((X%96)<22).astype(float)+((Y%96)<22).astype(float)
stripe2=((X%96)<5).astype(float)+((Y%96)<5).astype(float)
cloth=np.zeros((1024,1024,3))
for j,(r,g,b) in enumerate([(199,162,114),(165,56,48),(153,66,49),(57,101,71)]):
    mask=(X//512==j%2)&(Y//512==j//2)
    col=[r,g,b]+(loom+(stripe-.5)*(-11 if not j else 17)+(stripe2-.15)*13+6*np.sin(x*67+y*52))[:,:,None]
    cloth[mask]=col[mask]
save(cloth,'T_Patchwork')
y=1-y;phase=(x*3+y*5)*6.283185
shade=17*np.sin(phase)+5*np.cos(phase*3)+np.sin(phase*11+x*6.28)*5+rng.standard_normal(x.shape)*11
save([212,168,107]+shade[:,:,None]*[1,.88,.66],'T_Flax')
save([152,28,32]+shade[:,:,None]*[1,.45,.36],'T_Crimson')
save([37,38,41]+(rng.standard_normal(x.shape)*8+3.8*np.sin(33*x+58*y)+2*np.sin(158*x-67*y))[:,:,None],'T_Cinder')
def warp(s):
    cube=rng.standard_normal((s,s)).astype('f')
    return np.array(Image.fromarray(cube).resize((1024,1024),Image.Resampling.BICUBIC))
micro=warp(72);grain=warp(163)
v=11*x+.145*np.sin(4*np.pi*y)+.092*warp(9)+.034*warp(22)+.017*micro
u=(v+.5)%1-.5
h=t=np.sqrt(u*u+.0023)
a=2*np.pi*(16*y-.83*t+.112*np.sin(x*18.8496)+.14*warp(11)+.051*warp(27)+.016*grain)
sh=16*np.cos(a)+4*np.sin(a*2.2+3*u)-17*np.exp(-u*u/.004)-12*np.exp(-((t-.46)**2)/.005)
sh+=rng.standard_normal(x.shape)*9+4*micro+grain*5
save([162,32,35]+sh[:,:,None]*[.88,.43,.41],'T_Darn')
def normal(height,scale,name):
    a=np.stack([np.roll(height,1,axis=1)-np.roll(height,-1,axis=1),np.roll(height,-1,axis=0)-np.roll(height,1,axis=0),np.full(height.shape,scale)],axis=2)
    save(128+127*a/np.linalg.norm(a,axis=2,keepdims=True),name)
normal(9*np.cos(a)+4*np.sin(2*a)+2.1*np.sin(a*5+6.28*x)+micro*5+grain*3,18,'T_Darn_N')
h=np.array(Image.open(out/'T_Sherpa.png'),float)[:,:,0]
normal(h,29,'T_Sherpa_N')
