"""Validate decoded length, timing, projection, coverage and recording metadata."""
import sys
sys.dont_write_bytecode=True
import json
import re
import hashlib
import subprocess
import numpy as np
from PIL import Image
from model import OUT, Hat, load_trace
from stage import camera, screen_sample, W, H
from record import ffmpeg


def main():
    movie=OUT/'HatMotion_72s.mp4'
    p=subprocess.run([ffmpeg(),'-xerror','-hide_banner','-i',str(movie),'-map','0:v:0',
                      '-f','null','-'],capture_output=True,check=True)
    log=p.stderr.decode(errors='replace')
    frames=int(re.findall(r'frame=\s*(\d+)',log)[-1])
    assert '1920x1080' in log and '30 fps' in log and '00:01:12.00' in log and frames==2160
    screen=np.load(OUT/'screen.npy')
    assert screen.shape==(12,180,3) and screen.dtype==np.float32 and np.isfinite(screen).all()
    assert (screen>0).all() and (screen[:,:,:2]<[W,H]).all()
    summary={'dimensions':[W,H],'decoded_frames':frames,'seconds':72,'fps':30,
             'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [
                 movie,OUT/'screen.npy',OUT/'poses.npz',OUT/'liners.npz']},'clips':[]}
    trace=load_trace()
    z=np.load(OUT/'poses.npz')
    proof=Image.new('RGB',(1440,1080))
    src=json.loads((OUT/'sources.json').read_text(encoding='utf8'))
    for i,h in enumerate(trace,1):
        m=Hat(i)
        poses=z['world'][i-1]
        local=m.deform(z['skin'][i-1],z['nose'][i-1])
        edge=[W,H,W,H]
        err=0
        for j in range(0,540,3):
            _,vp=camera(h[j,0],i)
            M=vp@poses[j]
            q=local[j]@M[:,:3].T+M[:,3]
            assert np.all(q[:,3]>0.)
            xy=q[:,:2]/q[:,3:4]
            margins=np.r_[(xy.min(0)+1)*[W/2,H/2],(1-xy.max(0))*[W/2,H/2]]
            edge=np.minimum(edge,margins)
            sample=screen_sample(h[j],m,poses[j],vp,local[j])
            err=max(err,float(abs(screen[i-1,j//3]-sample).max()))
        print(i,'minimum margins L B R T',np.round(edge,1),'screen error',round(err,4),flush=True)
        summary['clips'].append(dict(style=i,margin_lbrt_px=edge.round(2).tolist(),
                                      screen_max_abs_px=err,source_match=m.sha==src['hats'][i-1]['sha256']))
        with Image.open(OUT/f'frame_{i:02}_112.jpg') as pic:
            proof.paste(pic.resize((480,270),Image.Resampling.LANCZOS),(((i-1)%3)*480,((i-1)//3)*270))
    proof.save(OUT/'HatMotion.jpg',quality=96,subsampling=0)
    (OUT/'reel.json').write_text(json.dumps(summary,indent=2),encoding='utf8')


if __name__=='__main__':
    main()
