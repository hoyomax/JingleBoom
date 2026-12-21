"""Compare the same played-back rig in a stabilized cuff frame, at half speed."""
import sys
from soft_pass import *
from record import Geometry,Costume,write,ffmpeg
from record_v3 import shot
from tree_v3 import Ornaments
from stage import W,H,font,view
from PIL import Image,ImageDraw
from gaze_v3 import attach
from soft_lights import project,halo
import subprocess


def caption(state,k):
    art=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(art)
    def text(x,y,s,size,c):
        d.text((x,y),s,font=font(size),fill=c,anchor='mm',stroke_width=2,stroke_fill='#09233388')
    text(W//2,72,['上一版','柔软版'][k],43,['#feeee2','#ffcf79'][k])
    if k:
        text(W//2,1018,'帽口固定   ·   半速回放',28,'#e2edec')
    else:
        text(W//2,1018,['悬浮','提起','甩出','落头回弹','跟随摇头','停下'][state],32,'#ffdc99')
    d.line((480,1,480,H-2),fill='#e8c38260',width=2)
    return art


def main():
    s=V3Studio()
    h=load_trace()[0]
    parts=[]
    for folder in [SOURCE,SOFT]:
        m=model(1)
        z=np.load(folder/'pose01.npz')
        w=z['world']
        attach(m,w,h)
        suit=Costume(s,m,z['skin'],w,z['nose'])
        baubles=Ornaments(s,suit,m,z['skin'])
        # Account for global motion, uniform display scale AND the root-bone recoil.
        T=w@z['skin'][:,0]
        parts.append((suit,baubles,T))
    test='--proof' in sys.argv
    filename=SOFT/'tree_compare.mp4'
    tmp=SOFT/'tree_compare.part.mp4'
    if not test:
        cmd=[ffmpeg(),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r','30','-i','pipe:0','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
             '-an','-c:v','libx264','-preset','veryfast','-crf','14','-g','60','-threads','8',
             '-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-movflags','+faststart',str(tmp)]
        film=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    keys=[0,45,79,119,131,163,196,244,285,330]
    empty=Image.new('RGBA',(W,H))
    print('drawing',flush=True)
    try:
        for frame in (keys if test else range(360)):
            j=round(frame*1.5)
            state=sum(j>=n for n in [46,131,181,220,508])
            strips=[]
            for k,(suit,balls,T) in enumerate(parts):
                origin=T[j,:3,3]
                R=T[j,:3,:3]
                center=np.array([.018,.166,.0])
                eye=origin+R@(center+[.024,.015,.56])
                target=origin+R@center
                A=R/np.linalg.norm(R[:,0])
                vp=shot(center,np.array([.024,.015,.56]),2.05)[1]@np.linalg.inv(T[j])
                objs=suit.frame(j)
                write(s.main['vp'],vp)
                s.main['eye'].value=tuple(eye)
                buf,_=s.composite(1,j,h,objs,eye,vp,lambda:empty,('compare',1))
                img=np.frombuffer(buf,np.uint8).reshape(H,W,3).copy()
                halo(img,frame/60,project(balls,j,vp))
                strips.append(img[:,W//4:W*3//4])
            rgb=np.concatenate(strips,axis=1).copy()
            if frame==0 or last_state!=state:
                raw=[np.asarray(caption(state,k))[::-1,W//4:W*3//4] for k in range(2)]
                layer=np.concatenate(raw,axis=1)
                mask=layer[:,:,3]>0
                alpha=layer[mask,3:4]/255.
                tint=layer[mask,:3]*alpha
            last_state=state
            rgb[mask]=tint+rgb[mask]*(1.-alpha)
            if frame in keys:
                Image.fromarray(rgb[::-1]).save(SOFT/'frames'/f'cmp_{frame:03}.jpg',quality=96)
            if not test:
                film.stdin.write(rgb.tobytes())
    finally:
        for suit,balls,T in parts:
            suit.close()
            balls.close(True)
        if not test:
            film.stdin.close()
            assert film.wait()==0
    if not test:
        tmp.replace(filename)


if __name__=='__main__':
    main()
