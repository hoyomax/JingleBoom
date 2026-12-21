"""Replay the actual 90 Hz approach at 30 Hz, one simulation sample per frame."""
import sys
import subprocess
import numpy as np
import json
from PIL import Image,ImageDraw
from pack_v3 import DEST,model
from record_v3 import V3Studio,Costume,Geometry,shot,write,ffmpeg,font,W,H,cast
from model import load_trace,affine
from gaze_v3 import attach
from acting import TITLES


def label(i,j):
    im=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(im)
    def text(x,y,title,size,c='#fff7ed',a='lm'):
        d.text((x,y),title,font=font(size),fill=c,anchor=a,stroke_width=2,stroke_fill='#0b243a88')
    text(63,59,f'{i:02}   /   {TITLES[i-1][0]}',31)
    text(W-63,59,'离线动作特写    ·    1/3 倍速',25,a='rm')
    stages=['正视','追视','发抖','捏住','挣扎']
    selected=sum(j>=k for k in [18,27,46,55])
    for k,s in enumerate(stages):
        x=66+108*k
        text(x,1004,s,32 if k==selected else 26,'#ffd774' if k==selected else '#dae6ea')
        if k==selected:
            d.rounded_rectangle([x,1036,x+64,1041],3,'#ffd774')
    return im


def scene(s,i,writer):
    h=load_trace()[i-1]
    m=model(i)
    z=np.load(DEST/f'pose{i:02}.npz')
    w=z['world']
    attach(m,w,h)
    suit=Costume(s,m,z['skin'],w,z['nose'])
    center=np.array(json.loads((DEST/'gaze/meta.json').read_text())[i-1]['center'])
    offset=np.array([.038,.012,.0]) if i!=2 else np.array([.023,-.046,.0])
    focus=w[:,:3,:3]@(center+offset)+w[:,:3,3]
    path=np.stack([np.convolve(np.pad(v,(12,12),mode='edge'),np.hanning(25)/12,'valid') for v in focus.T],1)
    for j in (range(120) if writer else [0,29,40,52,71,94]):
        eye,vp=shot(path[j],np.array([.027,.012,.245 if i!=2 else .275]),2.54)
        objs=list(suit.frame(j))
        hand=Geometry(s,*cast.hand(h[j,11]*1000))
        hand.obj=affine(np.eye(3),h[j,8:11])
        objs.append(hand)
        write(s.main['vp'],vp)
        s.main['eye'].value=tuple(eye)
        buf,_=s.composite(i,j,h,objs,eye,vp,lambda:label(i,j),('eye',i,j))
        hand.release()
        if writer:
            writer.write(buf)
        if not writer or j in (0,29,40,52,71,94):
            im=Image.frombytes('RGB',(W,H),buf).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            im.save(DEST/'frames'/f'eye{i:02}_{j:03d}.jpg',quality=96,subsampling=0)
    suit.close()


def main():
    s=V3Studio()
    film=None
    if '--proof' not in sys.argv:
        tmp=DEST/'reaction.part.mp4'
        cmd=[ffmpeg(),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r','30','-i','pipe:0','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
             '-an','-c:v','libx264','-preset','veryfast','-crf','14','-threads','8','-color_primaries','bt709',
             '-colorspace','bt709','-color_trc','bt709','-movflags','+faststart',str(tmp)]
        film=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in (4,10,3,2):
            scene(s,i,film.stdin if film else None)
    finally:
        if film:
            film.stdin.close()
            assert film.wait()==0
    if film:
        tmp.replace(DEST/'reaction.mp4')


if __name__=='__main__':
    main()
