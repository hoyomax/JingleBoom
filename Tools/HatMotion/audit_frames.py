"""Read the compressed output back and isolate suspect joints at the original resolution."""
import sys
sys.dont_write_bytecode=True
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from model import Hat, OUT
from record import ffmpeg
from geometry import components
from stage import camera, project,W,H


def make():
    im=Image.new('RGB',(4*344,5*264),'#102232')
    draw=ImageDraw.Draw(im)
    font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',18)
    z=np.load(OUT/'poses.npz')
    rows=[
        (1,1,[15,75,117,154]),
        (3,4,[26,78,102,155]),
        (3,5,[26,78,102,155]),
        (9,1,[21,60,66,71]),
        (9,1,[74,91,109,146])
    ]
    keys=sorted({(i-1)*180+f for i,_,fs in rows for f in fs})
    expr='+'.join(f'eq(n,{f})' for f in keys)
    cmd=[ffmpeg(),'-v','error','-i',str(OUT/'HatMotion_72s.mp4'),'-vf',f"select='{expr}'",
         '-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','pipe:1']
    p=subprocess.run(cmd,capture_output=True,check=True)
    data=np.frombuffer(p.stdout,'u1').reshape(len(keys),H,W,3)
    for row,(i,part,frames) in enumerate(rows):
        m=Hat(i)
        cs=components(m)
        v=m.deform(z['skin'][i-1],z['nose'][i-1])
        ids=np.unique(m.f[cs[part]])
        for col,f in enumerate(frames):
            j=f*3
            key=(i-1)*180+f
            frame=data[keys.index(key)]
            _,vp=camera(j/90,i)
            center=v[j,ids].mean(0)
            if i==9:
                center[1]=max(center[1],.187)
            x,y=project(center,vp@z['world'][i-1,j]).round().astype(int)
            x=int(np.clip(x,170,W-170))
            y=int(np.clip(y,114,H-114))
            im.paste(Image.fromarray(frame[y-114:y+114,x-170:x+170]),(344*col,264*row))
            draw.text((344*col+10,264*row+231),f'{i:02}    {f/30:.2f} s    [{j}]',font=font,fill='#ffd58a')
    im.save(OUT/'joins.jpg',quality=97,subsampling=0)


if __name__=='__main__':
    make()
