"""Three native point-grip trajectories, with selected-point skin compensation."""
import sys
import json
import numpy as np
import subprocess
from PIL import Image,ImageDraw
from model import N,DT,rot,affine,head
from record_v3 import V3Studio,Costume,Geometry,shot,write,ffmpeg,font,W,H,cast
from drive import vector_rotation,smooth,IDENTITY
from export_v3 import DEST,sha
from pack_v3 import model
from gaze_v3 import attach,GAZE

LABELS=['左侧帽檐','雪人头顶','右侧帽檐']
CAPTURE=DEST/'live_grips.f32'


def label(i):
    im=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(im)
    for x,y,s,z,c,a in [(66,74,'程序模拟 · 实际抓取算法',29,'#ffe7bc','lm'),
                         (66,140,LABELS[i],51,'#fff7e8','lm')]:
        d.text((x,y),s,font=font(z),fill=c,anchor=a,stroke_width=2,stroke_fill='#0b243a80')
    return im


def solve(h,m):
    t=np.arange(N)
    held=h[:,16]==1
    idx=int(np.flatnonzero(held)[0])
    end=int(np.flatnonzero(h[:,16]==2)[0])
    assert (idx,end)==(46,180)
    frame=np.where(h[:,16]==0,0,np.where(held,np.minimum(130,t),np.minimum(539,t-end+131)))
    anim=np.load(DEST/'base.npy')[1,frame].astype(float)
    fear=np.load(DEST/'fear.npy')[1,t%90,0].astype(float)
    site=h[idx,112:115]
    k=int(np.linalg.norm(m.pos-site,axis=1).argmin())
    assert np.linalg.norm(m.pos[k]-site)<1.e-6
    A=rot(h[:,22:26])*h[:,26,None,None]
    p=h[:,19:22]
    finger=h[:,8:11]
    raw=p+A@site
    d=np.linalg.norm(raw-finger,axis=1)
    desired=np.where(held,.2,np.where(t<idx,smooth((.22-d)/.19),0))
    level=np.zeros(N)
    for j in range(1,N):
        level[j]=level[j-1]+(desired[j]-level[j-1])*(1-np.exp(-24*DT))
    anim[:,0,:3]+=level[:,None]*fear[:,:3]
    tremor=vector_rotation(level[:,None]*fear[:,3:6]*2)
    glob=[]
    for j,parent in enumerate(m.parent):
        rest=m.inv[parent]@m.bind[j] if j else m.bind[0]
        R=rest[:3,:3]@rot(anim[:,j,3:])
        if not j:
            R=R@tremor
        local=affine(R,rest[:3,3]+anim[:,j,:3])
        glob.append(glob[parent]@local if j else local)
    skin=m.globals_to_skin(np.stack(glob,axis=1))
    pin=m.deform(skin)[:,k]
    move=np.einsum('fij,fj->fi',A,pin-site)
    before=p+np.einsum('fij,fj->fi',A,pin)
    blend=smooth((t-idx+7)/7)*(1-smooth((t-end+1)/12))
    world=affine(A,p-blend[:,None]*move)
    attach(m,world,h)
    def peak(point):
        return float(1000*np.linalg.norm((point-finger)[held],axis=1).max())
    actual=world[:,:3,3]+np.einsum('fij,fj->fi',A,pin)
    info=dict(rest_vertex=k,grip_xyz=site.tolist(),held_samples=int(held.sum()),
              native_peak_mm=peak(raw),uncompensated_peak_mm=peak(before),adjusted_peak_mm=peak(actual))
    assert info['adjusted_peak_mm']<.002
    return skin,world,info


def take(s,h,i,stream):
    h=np.pad(h,((0,N-len(h)),(0,0)),mode='edge')
    m=model(2)
    skin,w,info=solve(h,m)
    print(i,info,flush=True)
    suit=Costume(s,m,skin,w,IDENTITY)
    # Rotate the right wrist about the two-finger axis, retaining the measured pad spacing.
    R=vector_rotation(np.array([0.,.48,-.87726])*[np.pi,-.91,.03][i])
    Hpose=head(h)
    focus=w[:,:3,:3]@np.array([0,.151,0])+w[:,:3,3]
    path=np.stack([np.convolve(np.pad(v,(20,20),mode='edge'),np.hanning(41)/20,'valid') for v in focus.T],1)
    low=1
    for f in range(90) if stream else [0,12,17,24,32,44,55,61,67,77,86]:
        j=f*3
        pad=h[j,11]*1000
        fade=float(smooth(np.float64((j-179)/39)))
        at=path[j]+[.052*(i-1)*(1-fade),.012*(i==1)*(1-fade)-.104*fade,0]
        eye,vp=shot(at,np.array([.034-.207*(i==1)*(1-fade),.016,.591+.45*fade]),2.14)
        write(s.main['vp'],vp)
        s.main['eye'].value=tuple(eye)
        s.actor.obj=Hpose[j]
        s.coat.obj=Hpose[j]
        objs=[s.actor,s.coat,*suit.frame(j)]
        hand=None
        if j<211:
            hand=Geometry(s,*cast.hand(pad))
            hand.obj=affine(R,h[j,8:11])
            objs.append(hand)
        buf,_=s.composite(2,j,h,objs,eye,vp,lambda:label(i),('grip',i))
        if hand:
            hand.release()
        M=vp@w[j]
        q=suit.local[j]@M[:,:3].T+M[:,3]
        low=min(low,1.-float(np.abs(q[:,:2]/q[:,3:4]).max()))
        if stream:
            stream.write(buf)
        if not stream or f in (17,32,44):
            Image.frombytes('RGB',(W,H),buf).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(
                DEST/'frames'/f'grip{i}_{f:03d}.jpg',quality=95,subsampling=0)
    suit.close()
    info['min_margin_ndc']=low
    print('margin',low,flush=True)
    return info


def main():
    h=np.fromfile(CAPTURE,'<f4').reshape(3,270,120).astype(float)
    assert np.isfinite(h).all()
    s=V3Studio()
    temp=DEST/'grip_test.part.mp4'
    film=None
    if '--proof' not in sys.argv:
        cmd=[ffmpeg(),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r','30','-i','pipe:0','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
             '-an','-c:v','libx264','-preset','veryfast','-crf','14','-g','90','-threads','8',
             '-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-movflags','+faststart',str(temp)]
        film=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        info=[take(s,v,i,film.stdin if film else None) for i,v in enumerate(h)]
    finally:
        if film:
            film.stdin.close()
            assert film.wait()==0
    if film:
        assert min(t['min_margin_ndc'] for t in info)>.005
        check=subprocess.run([ffmpeg(),'-v','error','-xerror','-progress','pipe:1','-nostats',
                              '-i',str(temp),'-f','null','-'],capture_output=True,text=True,check=True)
        assert 'frame=270\n' in check.stdout
        temp.replace(DEST/'grip_test.mp4')
        data=dict(capture_sha256=sha(CAPTURE),samples=info)
        (DEST/'grip_test.json').write_text(json.dumps(data,indent=2),encoding='utf8')


if __name__=='__main__':
    main()
