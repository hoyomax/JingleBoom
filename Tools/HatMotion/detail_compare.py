"""A/B with one 90 Hz sample per encoded frame, 60 fps to expose the interpolation."""
from detail_video import *
from soft_fx import fx


def make():
    s=V3Studio()
    h=load_trace()[7]
    parts=[]
    for source_dir in (SOFT,NEW):
        z=np.load(source_dir/'pose08.npz')
        m=Hat(8,source_dir/BOX)
        attach(m,z['world'],h)
        suit=Costume(s,m,z['skin'],z['world'],z['nose'])
        parts.append((suit,z['world']@z['skin'][:,0]))
    empty=Image.new('RGBA',(W,H))
    def caption(phase):
        art=empty.copy()
        d=ImageDraw.Draw(art)
        def line(x,y,label,k,c='#fff3d6'):
            d.text((x,y),label,font=font(k),fill=c,anchor='mm',stroke_width=2,stroke_fill='#0b203b90')
        line(480,73,'上一版',41)
        line(1440,73,'连续回摆',41,'#ffd47b')
        line(960,73,['悬浮','捏起','甩出','落头','摇头'][phase],28)
        line(960,1015,'底座固定    ·    同一段动作    ·    2/3 速度',28,'#e2f6ff')
        d.line((960,122,960,944),fill='#f2debb70',width=2)
        rgba=np.asarray(art)[::-1]
        mask=rgba[:,:,3]>0
        a=rgba[mask,3:4]/255.
        return mask,a,rgba[mask,:3]*a
    labels=[caption(j) for j in range(5)]
    tmp=NEW/'compare08.part.mp4'
    enc=movie(tmp,60)
    try:
        eye,vp0=shot(np.array([.002,.191,0.]),np.array([.018,-.037,.599]),2.01)
        for j in range(N):
            strips=[]
            for suit,T in parts:
                e=T[j,:3,:3]@eye+T[j,:3,3]
                vp=vp0@np.linalg.inv(T[j])
                write(s.main['vp'],vp)
                s.main['eye'].value=tuple(e)
                buf,_=s.composite(8,j,h,suit.frame(j),e,vp,lambda:empty,'empty')
                strips.append(np.frombuffer(buf,np.uint8).reshape(H,W,3)[:,480:1440])
            rgb=np.concatenate(strips,axis=1)
            mask,a,tint=labels[sum(j>=x for x in (46,131,181,230))]
            rgb[mask]=tint+rgb[mask]*(1-a)
            if j in (48,120,235,257,264,315,390,510):
                Image.fromarray(rgb[::-1]).save(OUTFILES/f'compare08_{j}.jpg',quality=95)
            enc.stdin.write(rgb.tobytes())
    finally:
        for suit,_ in parts:suit.close()
        enc.stdin.close()
        assert enc.wait()==0
    fx.verify(tmp,540)
    tmp.replace(NEW/'compare08.mp4')


if __name__=='__main__':make()
