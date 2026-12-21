from pathlib import Path
from PIL import Image
import numpy as np
out=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon/knit_v4/11_sock'
rng=np.random.default_rng(52771)
y,x=np.mgrid[:512,:256];x=x/256;y=y/512
for k,c in enumerate(([163,61,48],[78,125,80],[211,114,93],[95,145,91])):
    th=2*np.pi*(x*3-y*5)
    h=np.sin(th)+np.sin(2*th+.73)*.32+np.cos(th*4+.31)*.12
    fibre=5*np.sin(th*7.3+y*7.05)+5*np.sin(th*3.9+x*27.24)+4*np.sin(20*th)+10*rng.normal(0,1,h.shape)
    q=1+(fibre+17*h)/126
    im=np.clip(q[:,:,None]*np.array(c)+.18*fibre[:,:,None],0,255)
    Image.fromarray(im.astype('uint8')).save(out/f'T_Spun{k}.png')
