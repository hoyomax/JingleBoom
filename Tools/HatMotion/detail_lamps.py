"""Uninterrupted real-time lamp clock; no state transitions or video cuts, 21 s."""
from detail_video import *
from soft_fx import fx
from tree_v3 import Ornaments
from model import affine
from drive import vector_rotation


def main():
    global NEW,OUTFILES
    if '--selected' in sys.argv:
        from selected_release import OUT8,SEL
        import tree_v3
        NEW=OUT8
        OUTFILES=NEW/'frames'
        tree_v3.TREE=SEL/'01_xmas_tree'
    oldfunc,oldcol=soft_lights.level,soft_lights.TINT
    init()
    s=Studio()
    parts=[]
    data=[]
    for i in (1,3):
        m=Hat(i,NEW/f'winter/hat_{i}.glb') if '--selected' in sys.argv else (model(1) if i==1 else Hat(3,NEW/'hat_3.glb'))
        h=load_trace()[i-1]
        S=np.broadcast_to(np.eye(4),(N,12,4,4)).copy().astype('f')
        w=np.broadcast_to(np.eye(4),(N,4,4)).copy().astype('f')
        w[:,:3,3]=[0,1.36,-1.]
        suit=Costume(s,m,S,w,S[:,0])
        lights=Ornaments(s,suit,m,S) if i==1 else LampTrack(s,suit,m)
        parts.append((i,suit,lights,w[0],h))
    empty=Image.new('RGBA',(W,H))
    art=empty.copy()
    d=ImageDraw.Draw(art)
    def text(x,y,t,k,c):
        d.text((x,y),t,font=font(k),fill=c,anchor='mm',stroke_width=2,stroke_fill='#0b203b90')
    text(480,76,'圣诞树  ·  15 颗彩灯',38,'#fff3d6')
    text(1440,76,'麋鹿  ·  14 颗彩灯',38,'#fff3d6')
    text(960,1010,'循环灯光    ·    正常速度    ·    离线预览',27,'#ffe3ac')
    d.line((960,128,960,944),fill='#ffffff52',width=2)
    lay=np.asarray(art)[::-1]
    mask=lay[:,:,3]>0
    a=lay[mask,3:]/255.
    tint=lay[mask,:3]*a
    tmp=NEW/'loops.part.mp4'
    movieproc=movie(tmp)
    try:
        for f in range(630):
            t=f/30
            strips=[]
            levels=[]
            for i,suit,lights,world,h in parts:
                tree=i==1
                j=(3*f+(0 if tree else 87))%360
                s.main['antlers'].value=0 if tree else 1
                s.lamps=None if tree else lights
                soft_lights.level=oldfunc if tree else level
                soft_lights.TINT=oldcol if tree else COLORS
                s.clock=t
                alpha=np.sin(t*2*np.pi/7+(.0 if tree else -.65))*(.32 if tree else .64)
                target=np.array([.008,.164,.0]) if tree else np.array([0,.151,0])
                e,vp=shot(target,np.array([.57*np.sin(alpha),.016,.57*np.cos(alpha)]),2.32 if tree else 2.03)
                vp=vp@np.linalg.inv(world)
                eye=world[:3,3]+e
                write(s.main['vp'],vp)
                s.main['eye'].value=tuple(eye)
                buf,_=s.composite(i,j,h,suit.frame(j),eye,vp,lambda:empty,'pair')
                rgb=np.frombuffer(buf,np.uint8).reshape(H,W,3).copy()
                if tree:
                    track=soft_lights.project(lights,j,vp)
                    soft_lights.halo(rgb,t,track)
                else:track=s.positions
                levels.extend(np.c_[soft_lights.level(t),track])
                strips.append(rgb[:,W//4:3*W//4])
            data.append(levels)
            rgb=np.concatenate(strips,axis=1)
            rgb[mask]=tint+rgb[mask]*(1-a)
            if f in (0,10,22,35,80,262,420,629):
                Image.fromarray(rgb[::-1]).save(OUTFILES/f'lamps_{f}.jpg',quality=95)
            movieproc.stdin.write(rgb.tobytes())
    finally:
        movieproc.stdin.close()
        for i,suit,lights,w,h in parts:
            if i==1:lights.close(True)
            suit.close()
        assert movieproc.wait()==0
    fx.verify(tmp,630)
    a=np.asarray(data,'f')
    assert np.isfinite(a).all() and np.all(a[:,:,0].max(0)>.99) and np.all(a[:,:,0].min(0)<.046)
    assert np.allclose(a[42:,:15,0],a[:-42,:15,0]) and np.allclose(a[45:,15:,0],a[:-45,15:,0])
    np.save(NEW/'loop_brightness.npy',a)
    tmp.replace(NEW/'loop_lights.mp4')


if __name__=='__main__':main()
