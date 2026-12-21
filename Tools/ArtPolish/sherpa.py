from PIL import Image
from pathlib import Path
import numpy as np
out=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon/knit_v5/11_sock'
rng=np.random.default_rng(823)
def f(k):
    tile=rng.standard_normal((k,k)).astype('f')
    return np.array(Image.fromarray(tile).resize((512,512),Image.Resampling.BICUBIC))
h=np.abs(f(18)*.59+f(31)*.4+f(89)*.22+f(228)*.15)
a=np.exp(-2.3*h)
d=11-a*30+f(24)*6+f(86)*5+f(512)*5
Image.fromarray(np.uint8(np.clip([233,222,204]+d[:,:,None],0,255))).save(out/'T_Sherpa.png')
