"""Render high-quality preview movies of the live scenes. No camera plates, flipbooks or effect textures."""
from volume import *
from sound import score
import argparse
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
import sys
RATE=60
HERO_SECONDS=8.2
ORBIT_FRAMES=324

def clock(sec,n):
    # Hold the apex for the reader. Each gesture starts and ends on the same beat.
    beat=[0.,-.057,.085,-.03,.036,.082,-.034,-.074,.034,-.074,.053,.072][n-1]
    mid=smooth(sec,1.42,1.97)*(1.-smooth(sec,2.60,3.35))
    return sec-.6*smooth(sec,1.89,3.29)+beat*mid

def orbit_key(i):
    # Three hard cuts. Within a shot time is *identical*, only the camera moves.
    if i<132:return 2.303,1.17-2.48*(i/131.)
    if i<210:return 3.126,-.98+1.728*((i-132)/77.)
    return 4.86,-.608+3.3*((i-210)/113.)

@contextmanager
def writer(path,size,rate=RATE,audio=None):
    w,h=size
    path=Path(path)
    pending=path.with_suffix('.part.mp4')
    opts=[ff,'-y','-nostdin','-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(rate),'-i','pipe:0']
    if audio:opts.extend(['-i',str(audio)])
    opts+=['-filter_threads','5','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-c:v','h264_nvenc','-preset','p6','-rc','constqp','-qp','14','-bf','2','-g','30','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709']
    if audio:opts+=['-c:a','aac','-b:a','256k']
    opts+=['-movflags','+faststart',str(pending)]
    with sp.Popen(opts,stdin=sp.PIPE) as job:
        try:yield job.stdin.write
        finally:
            job.stdin.close()
            status=job.wait()
            if status:raise RuntimeError(f'ffmpeg {status}: {pending.name}')
    pending.replace(path)

def log(*a):
    print(datetime.now().strftime('%H:%M:%S'),*a,flush=True)

def render(n,height,aa,mode):
    stem=f'{n:02}'
    start=time.perf_counter()
    log(stem,'start',mode)
    for sub in ('audio','orbit','frames'):(OUT/sub).mkdir(exist_ok=True)
    scene=Stage(height,aa,n)
    try:
        if mode!='orbit':
            score(n-1)
            # The stills are direct GPU reads, before movie encoding.
            events={48:'charge', min(range(120,190),key=lambda i:abs(clock(i/RATE,n)-2.293)):'flight',
                222:'burst', 327:'wish'}
            with writer(OUT/(stem+'.mp4'),scene.size,audio=OUT/'audio'/(stem+'.wav')) as push:
                for i in range(round(HERO_SECONDS*RATE)):
                    t=clock(i/RATE,n)
                    data=scene.draw(t)
                    push(data)
                    if i in events:
                        im=Image.frombytes('RGB',scene.size,data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                        im.save(OUT/'frames'/f'{stem}-{events[i]}.png',compress_level=2)
                        if events[i]=='flight':im.resize((960,540),Image.Resampling.LANCZOS).save(OUT/'frames'/f'{stem}.jpg',quality=95)
                        log(stem,events[i],round(t,3),round(time.perf_counter()-start,2))
                    if i%17==0:
                        err=scene.c.error
                        if err!='GL_NO_ERROR':raise RuntimeError((stem,i,err))
            log(stem,'main',round(time.perf_counter()-start,2))
        if mode!='main':
            with writer(OUT/'orbit'/(stem+'.mp4'),scene.size) as push:
                for i in range(ORBIT_FRAMES):
                    t,a=orbit_key(i)
                    data=scene.draw(t,angle=a)
                    push(data)
                    if i in (98,150,279):
                        im=Image.frombytes('RGB',scene.size,data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                        im.save(OUT/'frames'/f'{stem}-side{i}.jpg',quality=96,subsampling=0)
            log(stem,'orbit',round(time.perf_counter()-start,2))
        err=scene.c.error
        if err!='GL_NO_ERROR':raise RuntimeError((stem,err))
        log(stem,'OK',round(time.perf_counter()-start,2))
    finally:scene.c.release()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('nums',type=int,nargs='*')
    p.add_argument('--height',type=int,default=1080)
    p.add_argument('--aa',type=int,default=4)
    p.add_argument('--mode',choices=['main','orbit','both'],default='both')
    arg=p.parse_args()
    for n in arg.nums or range(1,13):render(n,arg.height,arg.aa,arg.mode)
