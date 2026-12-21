"""Project the same 3-D kick plumes and depth-tested chase lights onto the 30fps review render."""
from magic import ROOT,Fx,emit,ff,W,H
from pathlib import Path
from math import sin, cos, pi
import numpy as np
import json, sys, hashlib, subprocess
sys.path.insert(0,str(ROOT/'Tools/HatMotion'))
from stage import camera,project

SRC=ROOT/'output/HatMotionV3'
DEST=ROOT/'output/HatLabV3'
DEST.mkdir(exist_ok=True)
lights=np.load(SRC/'lights.npy')
layout=json.loads((ROOT/'output/christmas_hats_v2_cartoon/thermo_v3/01_xmas_tree/layout.json').read_text(encoding='utf-8-sig'))
screen=np.load(SRC/'screen.npy')
kicks=json.loads((SRC/'kicks.json').read_text())
chimney=np.load(SRC/'chimney.npy')
pose=np.load(SRC/'pose12.npz')
world=pose['world']@pose['skin'][:,0]
assert screen.shape==(12,180,3) and lights.shape==(180,len(layout['lights']),4)
assert np.isfinite(screen).all() and np.isfinite(lights).all()

def glow(f,particles):
    count=len(layout['lights'])
    cursor=f/30*min(12,max(4,count/3.4))
    for j,(x,y,r,visible) in enumerate(lights[f]):
        d=(cursor-j)%count
        if d>count-.4:d-=count
        power=(1+2.5*d if d<0 else max(0,1-d/2.2)**2)*visible
        if power<.008:continue
        color=np.array(layout['lights'][j]['color'])
        particles.extend([(x,y,10*r,1,0,*color,.96*power,0),
                          (x,y,5.1*r,1,.25,*color,1.6*power,.7),
                          (x,y,3.5*r,1,0,1,.92,.76,power,0)])

def snowfall(f,particles):
    vp=camera(f/30,12)[1]
    for e in kicks:
        t=(f-e)/30
        if not 0<=t<.84:continue
        root=world[3*e]
        origin=np.array([-.01022,.190546,.016])
        check=project((root@np.r_[origin,1])[:3],camera(e/30,12)[1])
        assert np.linalg.norm(check-chimney[e])<6
        for k in range(9):
            a=e*1.72+k*2.4
            c,s=cos(a),sin(a)
            p=origin+[.062*c,.0,.055*s]
            p+=np.array([.21*c,.19+.17*abs(sin(3*a)),.20*s])*t
            pos=(root@np.r_[p,1])[:3]
            pos+=np.array([.026*(1-cos(15*t))/15,-.61*t*t,0])
            w=vp[3,:3]@pos+vp[3,3]
            if w<=.16:continue
            x,y=project(pos,vp)
            # Hide far-side flakes while they still sit behind the chimney or the boots.
            if s<0 and t<.13:continue
            opacity=min(1.,(.84-t)*3)*min(1.,.28+12*t)
            scale=np.linalg.norm(root[:3,0])
            radius=(.0017+.0032*abs(sin(13*a)))*scale*1280/w
            radius=min(13,max(1.45,radius))
            particles.append((x,y,3.45*radius,1.08,a+t*4,.78,.95,1.,opacity*1.15,.38 if k%4==1 else 0.))
            particles.append((x,y,1.87*radius,1.1,a+t*3,1,1,1,opacity*1.42,0.))

def layer(i,f):
    p=emit(screen[i],i,f).tolist()
    if i==0:glow(f,p)
    if i==11:snowfall(f,p)
    return np.asarray(p,dtype='f4')

def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def compose(dest,src,ids):
    fx=Fx()
    frames=[[layer(i,f) for f in range(180)] for i in ids]
    raw=['-f','rawvideo','-s','1920x1080','-pix_fmt','rgb24','-framerate','30','-i','pipe:0']
    cmd=[ff,'-v','error','-y','-threads','4','-i',str(src),*raw,'-filter_complex_threads','5','-filter_complex',
         '[0:v]format=gbrp[base];[1:v]format=gbrp[fx];[base][fx]blend=all_mode=screen:shortest=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
         '-an','-c:v','libx264','-crf','16','-preset','veryfast','-threads','8','-g','30',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(dest)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    blank=bytes(W*H*3)
    try:
        for i,shot in zip(ids,frames):
            for data in shot:proc.stdin.write(fx.draw(data) if len(data) else blank)
            print('FX',i+1,flush=True)
    finally:
        proc.stdin.close()
    if proc.wait():raise RuntimeError('encode failed')
    verify(dest,len(ids)*180)

def verify(dest,n=None):
    info=subprocess.check_output([ff,'-loglevel','error','-xerror','-threads','5','-i',str(dest),
         '-an','-progress','pipe:1','-nostats','-f','null','-'],text=True)
    report=dict(line.split('=',1) for line in info.splitlines() if '=' in line)
    assert report['progress']=='end' and (n is None or int(report['frame'])==n)
    return int(report['frame'])

def release():
    marker=SRC/'ice_v4_ready.json'
    assert marker.exists(), 'Ice art pass and binding must finish before publishing'
    ready=json.loads(marker.read_text(encoding='utf-8-sig'))
    for k,v in ready['files'].items():
        assert digest(SRC/k)==v,k
    src=SRC/'HatMotion_72s.mp4'
    before=digest(src)
    temp=DEST/'hat-review.tmp.mp4'
    compose(temp,src,range(12))
    assert before==digest(src)
    final=DEST/'XmasSpace_Winter_12.mp4'
    temp.replace(final)
    short=DEST/'XmasSpace_Closeups.mp4'
    seq=[(final,0),(SRC/'close06.mp4',None),(final,30),(SRC/'close08.mp4',None),(final,42),(final,66)]
    cmd=[ff,'-y','-v','error']
    filt=''
    for i,(fn,sec) in enumerate(seq):
        if sec is not None:cmd+=['-ss',str(sec),'-t','6']
        cmd+=['-threads','2','-i',str(fn)]
        filt+=f'[{i}:v]setpts=PTS-STARTPTS,scale=1920:1080,setsar=1,fps=30,format=yuv420p[s{i}];'
    filt+=''.join(f'[s{i}]' for i in range(len(seq)))+f'concat=n={len(seq)}:v=1:a=0[v]'
    subprocess.run(cmd+['-filter_complex_threads','4','-filter_complex',filt,'-map','[v]','-an','-threads','8',
        '-c:v','libx264','-crf','16','-preset','veryfast','-movflags','+faststart',str(short)],check=True)
    count=verify(short)
    assert count>=900
    (DEST/'release.json').write_text(json.dumps(dict(source=before,hashes={f.name:digest(f) for f in [final,short]},
        fps=30,frames=[2160,count],lamps=lights.shape[1],kicks=kicks),indent=2))
    print('complete',count,flush=True)

if __name__=='__main__':
    if '--preview' in sys.argv:
        for i in [0,11]:
            name=f'{i+1:02d}.mp4'
            compose(DEST/('fx'+name),SRC/name,[i])
    else:release()
