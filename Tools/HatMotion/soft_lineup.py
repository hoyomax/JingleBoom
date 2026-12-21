"""Cuff-stabilized, equal time and scale before/after review. 4 s per style."""
from soft_compare import *
from model import ROOT
from soft_lights import project,halo


def labels(i):
    a=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(a)
    def line(x,y,f,size,c):
        d.text((x,y),f,font=font(size),fill=c,anchor='mm',stroke_width=2,stroke_fill='#1025389a')
    line(480,68,'上一版',38,'#ffefde')
    line(1440,68,'柔软版',38,'#ffd579')
    line(960,68,f'{i:02d}   /   12',25,'#e4f8ff')
    line(480,1014,TITLES[i-1][0],37,'#ffe7b8')
    line(1440,1014,NAMES[i-1],33,'#ffe7b8')
    d.line((960,118,960,H-118),fill='#eee4cc50',width=2)
    img=np.asarray(a)[::-1]
    mask=img[:,:,3]>0
    alpha=img[mask,3:4]/255
    return mask,alpha,img[mask,:3]*alpha


def lineup():
    s=V3Studio()
    test='--proof' in sys.argv
    tmp=SOFT/'lineup.part.mp4'
    if not test:
        cmd=[ffmpeg(),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080',
             '-r','30','-i','pipe:0','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
             '-an','-c:v','libx264','-preset','veryfast','-crf','15','-g','60','-threads','7',
             '-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-movflags','+faststart',str(tmp)]
        film=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    empty=Image.new('RGBA',(W,H))
    try:
        for i,h in enumerate(load_trace(),1):
            parts=[]
            corners=[]
            for folder in [SOURCE,SOFT]:
                path=ROOT/json.loads((folder/f'{i:02}.json').read_text())['source']
                m=Hat(i,path)
                z=np.load(folder/f'pose{i:02}.npz')
                w=z['world']
                attach(m,w,h)
                suit=Costume(s,m,z['skin'],w,z['nose'])
                balls=Ornaments(s,suit,m,z['skin']) if i==1 else None
                root=z['skin'][:,m.order.tolist().index(0)]
                T=w@root
                inv=np.linalg.inv(root)
                v=suit.local@inv[:,:3,:3].transpose(0,2,1)+inv[:,None,:3,3]
                corners.append(v[30:390:3])
                parts.append((suit,balls,T))
            p=np.concatenate(corners).reshape(-1,3)
            center=(p.min(0)+p.max(0))*.5
            eye,vp0=shot(center,np.array([.032,.012,.64]),1.)
            q=p@vp0[:,:3].T+vp0[:,3]
            scale=.765/np.max(abs(q[:,:2]/q[:,3,None])*[2,1])
            vp0[:2]*=scale
            mask,alpha,tint=labels(i)
            try:
                for f in ([58] if test else range(120)):
                    j=30+f*3
                    strips=[]
                    for suit,balls,T in parts:
                        vp=vp0@np.linalg.inv(T[j])
                        world_eye=T[j,:3,:3]@eye+T[j,:3,3]
                        write(s.main['vp'],vp)
                        s.main['eye'].value=tuple(world_eye)
                        buf,_=s.composite(i,j,h,suit.frame(j),world_eye,vp,lambda:empty,('compare',1))
                        img=np.frombuffer(buf,np.uint8).reshape(H,W,3)
                        if balls:
                            img=img.copy()
                            halo(img,j/90,project(balls,j,vp))
                        strips.append(img[:,W//4:W*3//4])
                    rgb=np.concatenate(strips,axis=1)
                    rgb[mask]=tint+rgb[mask]*(1.-alpha)
                    if f in [18,58,92]:
                        Image.fromarray(rgb[::-1]).save(SOFT/'frames'/f'side{i:02}_{f}.jpg',quality=95)
                    if not test:film.stdin.write(rgb.tobytes())
            finally:
                for suit,balls,T in parts:
                    if balls:balls.close(True)
                    suit.close()
            print('comparison',i,flush=True)
    finally:
        if not test:
            film.stdin.close()
            assert film.wait()==0
    if not test:
        from soft_fx import fx
        fx.verify(tmp,12*120)
        tmp.replace(SOFT/'compare_12.mp4')


if __name__=='__main__':
    lineup()
