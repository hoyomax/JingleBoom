from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon'
dst=ROOT/'finish_v2';src=ROOT/'eye_studio_v1'
def group(d,items,mode='face',w=480,n=3):
    paths=[next(d.glob(f'{i:02d}_*'))/(('hero' if mode=='face' and i==12 else mode)+'.png') for i in items]
    out=Image.new('RGB',(w*n,w*((len(items)+n-1)//n)),(20,37,49))
    for j,p in enumerate(paths):
        if p.is_file():out.paste(Image.open(p).convert('RGB').resize((w,w),Image.Resampling.LANCZOS),(j%n*w,j//n*w))
    return out
if __name__=='__main__':
    which=sys.argv[1];base=dst if which=='done' else src
    ids=[int(k) for k in sys.argv[2:] if k.isdigit()] or list(range(1,13))
    for mode in ['face','hero','side']:
        group(base,ids,mode).save(dst/'_qa'/f'{which}{mode}.jpg',quality=94)
