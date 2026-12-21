"""Final preview uses the selected mobile GLBs including the isolated new cane."""
from selected_release import *
from detail_video import *
import record,tree_v3,detail_video
from soft_fx import fx
from tree_v3 import Ornaments
from model import ROOT
from stage import camera

def load(i,file=None):
    m=Hat(i,file or active(i))
    z=np.load((NEW if i==8 else SOFT)/f'pose{i:02}.npz')
    h=load_trace()[i-1]
    old=json.loads((SOFT/'fit.json').read_text())['hats'][i-1]
    k=int(np.linalg.norm(m.pos-old['grip_xyz'],axis=1).argmin())
    w=world_with_grip(h,m,z['skin'][:,np.argsort(m.order)],k)
    attach(m,w,h)
    return m,z,h,k,w

def render_final(s,i,proof=False):
    m,z,h,k,w=load(i)
    suit=Costume(s,m,z['skin'],w,z['nose'])
    s.prepare(i,suit,m)
    T=w@z['skin'][:,0]
    A=head(h)
    if i==1:
        s.main['antlers'].value=0
        tree_v3.TREE=SEL/'01_xmas_tree'
        tree_v3.DEST=OUT8
        balls=Ornaments(s,suit,m,z['skin'])
    TITLES[i-1]=(TITLES[i-1][0],{1:'灯珠轮流闪亮，树尖柔软回摆',3:'鹿角彩灯循环闪烁',4:'圆滑的拐杖糖，半透明果冻和糖霜',6:'戴上后，红色液柱升到 36 °C',8:'弹簧逐圈弯曲，盒盖连续回摆'}.get(i,NAMES[i-1]))
    times=[0,20,48,78,103,132,161]
    tmp=OUT8/f'{i:02}.part.mp4'
    if not proof:enc=movie(tmp)
    screen=[]
    try:
        for f in (times if proof else range(180)):
            j=f*3
            if i==6:s.value=np.load(SOFT/'temperature.npy')[j]
            buf,vp=s.draw(i,j,h,A,suit)
            screen.append(screen_sample(h[j],m,w[j],vp,suit.local[j]))
            if i==1:
                balls.project(f,j,vp)
                pic=np.frombuffer(buf,np.uint8).reshape(H,W,3).copy()
                soft_lights.halo(pic,j/90,balls.track[f])
                buf=pic.tobytes()
            if f in times:
                Image.frombytes('RGB',(W,H),buf).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(
                    OUT8/'frames'/f'{i:02}_{f:03}.jpg',quality=95,subsampling=0)
            if not proof:enc.stdin.write(buf)
    finally:
        if not proof:
            enc.stdin.close()
            assert enc.wait()==0
        if i==1:balls.close(proof)
        suit.close()
    if not proof:
        tmp.replace(OUT8/f'{i:02}.mp4')
        np.save(OUT8/f'screen{i:02}.npy',np.array(screen,'f'))
    print('shot',i,flush=True)


def finish():
    files=[f'{i:02}.mp4' for i in range(1,13)]
    (OUT8/'join.txt').write_text(''.join(f"file '{n}'\n" for n in files))
    src=OUT8/'review.mp4'
    subprocess.run([ffmpeg(),'-v','error','-y','-f','concat','-safe','0','-i',str(OUT8/'join.txt'),
                    '-c','copy','-movflags','+faststart',str(src)],check=True)
    fx.verify(src,2160)
    fx.screen=np.stack([np.load(OUT8/f'screen{i:02}.npy') for i in range(1,13)])
    fx.glow=lambda f,p:None
    m,z,h,k,w=load(12)
    fx.world=w@z['skin'][:,0]
    fx.chimney=np.load(SOFT/'chimney.npy')
    tmp=OUT8/'all.part.mp4'
    fx.compose(tmp,src,range(12))
    tmp.replace(OUT8/'XmasSpace_12.mp4')


if __name__=='__main__':
    if '--finish' in sys.argv:finish()
    else:
        ids=[int(x) for x in sys.argv if x.isdigit()]
        tree_level,tree_col=soft_lights.level,soft_lights.TINT
        init()
        s=Studio()
        record.lining=lambda i:None
        for i in ids or (4,3,1,8,2,5,6,7,9,10,11,12):
            soft_lights.level,soft_lights.TINT=(tree_level,tree_col) if i==1 else (level,COLORS)
            render_final(s,i,'--proof' in sys.argv)
        if not ids and '--proof' not in sys.argv:finish()
