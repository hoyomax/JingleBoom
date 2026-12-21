"""Independent clips for 03, preserving the previously delivered reel."""
import sys
sys.dont_write_bytecode=True
import json
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from model import ROOT,OUT,Hat,load_trace,head,N,DT,affine
from drive import IDENTITY,smooth,vector_rotation
from record import Studio,Costume,Geometry,write,ffmpeg
from stage import camera,project,screen_sample,view,font,overlay,TITLES,W,H
from export_v3 import DEST,BOX,ZERO,ART,ICE,TREE,playback,sha
from spring_v3 import run,transforms
from contact import intersects
from geometry import components
import cast


def fresh():
    return np.load(OUT/'poses.npz')


def shot(at,delta,f):
    eye=at+delta
    V=view(eye,at-eye)
    P=np.array([[f*H/W,0,0,0],[0,f,0,0],[0,0,-1.004,-.04008],[0,0,-1,0]])
    return eye,P@V


def ease(t,a,b):
    return float(smooth(np.float64((t-a)/(b-a))))


def title_close(i,t,value):
    im=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(im)
    def l(x,y,s,z,c='#fff6e4',anchor='lm'):
        d.text((x,y),s,font=font(z),fill=c,anchor=anchor,stroke_width=2,stroke_fill='#0b253779')
    l(64,70,f'{i:02d}   /   12',27,'#ffd286')
    l(64,132,'软弹簧礼盒' if i==8 else '冰晶帽与温度计',46)
    l(W-61,70,'离线物理测试',25,anchor='rm')
    if i==8:
        if t<.48 or 2.58<t<3.12:
            txt='轻拨盒盖'
        elif t<.65 or 3.12<=t<3.28:
            txt='弹簧受力'
        else:
            txt='回弹与衰减'
        l(64,953,txt,36)
        l(64,1010,'底座固定   ·   盒盖随弹簧摆动',24,'#ffd286')
    else:
        l(64,929,f'{value:04.1f} °C',62,'#ffd286')
        text='静止' if t<.30 else '手持晃动' if t<1.64 else '停止后回零' if t<2.2 else (
             '佩戴后缓慢升温' if value<36 else '到达 36 °C')
        l(64,1009,text,32)
    return im


def box_pose(m,h,close=False):
    if close:
        skin=playback(m,'SoftSpring',np.arange(N)*DT)
        world=IDENTITY.copy()
        world[:,:3,3]=[0.,1.36,-1.]
    else:
        from acting_v3 import world_with_grip
        from pack_v3 import vertex
        world=world_with_grip(h,m,np.broadcast_to(np.eye(4),(N,12,4,4)),vertex(m))
        R=world[:,:3,:3]/np.linalg.norm(world[:,:3,0],axis=1)[:,None,None]
        motion=run(world[:,:3,3],R,h[:,16]==3)
        skin=m.globals_to_skin(transforms(m,motion)@m.bind)
    return skin,world,IDENTITY


def check_box(m,suit,close):
    cs=components(m)
    shell,bow,coil,lid=[m.f[k] for k in cs[:4]]
    assert np.all(m.w[np.unique(bow),11]>.99)
    if not (m.w[np.unique(lid),9]>.99).all():
        coil,lid=lid,coil
    undo=np.linalg.inv(suit.root)
    v=suit.local@undo[:,:3,:3].transpose(0,2,1)+undo[:,None,:3,3]
    top=np.unique(lid)
    base=np.unique(shell)
    tip=v[:,top].mean(1)*1000
    delta=tip-tip[0]
    gap=(v[:,top,1].min(1)-v[:,base,1].max(1))*1000
    report=dict(min_vertical_mm=float(gap.min()),travel_xyz_mm=np.ptp(delta,axis=0).tolist(),
                max_base_motion_mm=float(abs(v[:,base]-v[0,base]).max()*1000))
    # Check every 90 Hz sample, even those that don't end up in the 30 fps reel.
    for label,x,y in [('lid_hits_body',lid,shell),('foot_seated',coil,shell),
                      ('top_seated',coil,lid),('bow_seated',bow,lid)]:
        report[label]=sum(int(intersects(q,x,y)) for q in v)
    if close:
        report['tip_lateral_extrema_mm']=[round(float(delta[j,0]),2)
            for j in range(45,263) if (delta[j,0]-delta[j-1,0])*(delta[j+1,0]-delta[j,0])<0]
        report['residual_mm_at_3s']=float(np.linalg.norm(delta[270]))
    assert report['lid_hits_body']==0 and all(report[n]==N for n in ('foot_seated','top_seated','bow_seated'))
    assert gap.min()>7. and report['max_base_motion_mm']<.01
    (DEST/('tap08.json' if close else 'check08.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
    print(report,flush=True)


class V3Studio(Studio):
    bend_margin=True
    def __init__(self):
        super().__init__()
        self.poke=Geometry(self,*cast.hand(56.))

    def composite(self,i,j,h,objs,eye,vp,title=None,key=None):
        if i==6 and title is None:
            stage=int(h[j,16]) if j<202 else 4
            temp=self.value
            def label():
                im=overlay(i,stage)
                d=ImageDraw.Draw(im)
                d.text((86,192),f'{temp:04.1f} °C',font=font(39),fill='#ffd286',anchor='lm',
                       stroke_width=2,stroke_fill='#0c223799')
                return im
            title=label
            key=(i,stage,round(temp,1))
        return super().composite(i,j,h,objs,eye,vp,title,key)

    def detail(self,i,j,h,suit,point):
        t=j*DT
        objs=list(suit.frame(j))
        if i==8:
            world=suit.world[j]
            target=world[:3,3]+[0,.19,0]
            eye,vp=shot(target,np.array([.008,-.029,.594]),2.36)
            for start in (.48,3.12):
                if start-.47<t<start+.52:
                    amount=min(ease(t,start-.47,start),1-ease(t,start+.12,start+.52))
                    point_gl=suit.local[min(j,int(round(start*90))),point]+world[:3,3]
                    offset=np.array([.008,.001,.002])+np.array([.32,.044,.032])*(1-amount)
                    handR=vector_rotation(np.array([-.10,-.04,.28]))
                    index=np.array([.001,.24*.056,-.43863*.056])
                    self.poke.obj=affine(handR,point_gl+offset-handR@index)
                    objs.append(self.poke)
            self.value=0.
        else:
            from thermo_v3 import close_camera
            eye,vp=close_camera(t,suit.world[j])
            if t>=1.58 and t<3.42:
                seat=ease(t,1.58,2.2)
                self.actor.obj=affine(np.eye(3),[0,1.368-.45*(1-seat),-1.002])
                self.coat.obj=self.actor.obj
                objs.extend([self.coat,self.actor])
            if t<2.1:
                at=(suit.world[j]@np.r_[suit.local[j,point],1.])[:3]
                gap=17.+68.*ease(t,1.62,1.84)
                hand=Geometry(self,*cast.hand(gap))
                R=suit.world[j,:3,:3]@vector_rotation(np.array([-.20,-.18,.045]))
                hand.obj=affine(R,at+np.array([.61,.12,.083])*ease(t,1.69,2.07))
                objs.append(hand)
        write(self.main['vp'],vp)
        self.main['eye'].value=tuple(eye)
        buf=self.composite(i,j,h,objs,eye,vp,lambda:title_close(i,t,self.value),('close',i,int(j)))
        if i==6 and t<2.1:
            hand.release()
        return buf


def render(s,i,close=False,proof=False):
    h=load_trace()[i-1]
    Hpose=head(h)
    TITLES[7]=('弹簧礼盒帽','软弹簧伸缩，盒盖来回摇摆')
    TITLES[5]=('双层冰晶帽','戴上后，红色液柱升到 36 °C')
    name=('close' if close else '')+f'{i:02}'
    point=None
    if hasattr(s,'soft_motion') and not close:
        m,skin,world,nose,base,fear,values=s.soft_motion(i,h)
    elif i==8:
        m=Hat(i,DEST/BOX)
        skin,world,nose=box_pose(m,h,close)
        select=np.where((m.w[:,9]>.999)&(m.pos[:,2]>0)&(m.pos[:,2]<.075))[0]
        point=select[np.argmax(m.pos[select,0]+.28*m.pos[select,2])]
    elif i==6:
        from thermo_v3 import ice_pose
        m=Hat(i,DEST/ZERO)
        skin,world,nose,values=ice_pose(m,h,close)
        from thermo_v3 import hold_point
        point=hold_point(m)
    else:
        from acting_v3 import general_pose
        m,skin,world,nose=general_pose(i,h)
    if not close:
        from reaction_v3 import perform
        from gaze_v3 import attach
        if not hasattr(s,'soft_motion'):
            skin,world,base,fear=perform(m,skin,world,h)
        attach(m,world,h)
    suit=Costume(s,m,skin,world,nose)
    suit.root=skin[:,np.where(m.order==0)[0][0]]
    if i==8 and not proof:
        check_box(m,suit,close)
    if i==6 and not proof:
        from thermo_v3 import check_ice
        check_ice(m,suit,values,close)
    extra=None
    if i==1:
        from tree_v3 import Ornaments
        extra=Ornaments(s,suit,m,skin)
    if i==12:
        from acting_v3 import snow
        snow(m,suit,h)
    screen=np.zeros((180,3),'f')
    proj=np.zeros((180,4),'f')
    temp=DEST/(name+'.part.mp4')
    if not proof:
        cmd=[ffmpeg(),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r','30','-i','pipe:0','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
             '-an','-c:v','libx264','-preset','veryfast','-crf','15','-g','60','-threads','10',
             '-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-movflags','+faststart',str(temp)]
        film=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    frames=[0,15,20,22,25,35,49,52,55,60,69,79,94,111,120,138,158,179] if proof else range(180)
    try:
        for f in frames:
            j=f*3
            if i==6:
                s.value=36*values[j]
            if close:
                buf,vp=s.detail(i,j,h,suit,point)
            else:
                buf,vp=s.draw(i,j,h,Hpose,suit)
            screen[f]=screen_sample(h[j],m,world[j],vp,suit.local[j])
            q=vp@world[j]
            v=suit.local[j]@q[:,:3].T+q[:,3]
            xy=v[:,:2]/v[:,3:4]
            proj[f]=np.r_[(xy.min(0)+1)*[W/2,H/2],(1-xy.max(0))*[W/2,H/2]]
            if extra:
                extra.project(f,j,vp)
            if not proof:
                film.stdin.write(buf)
            if proof or f in [20,94,138]:
                (DEST/'frames').mkdir(exist_ok=True)
                im=Image.frombytes('RGB',(W,H),buf).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                im.save(DEST/'frames'/f'{name}_{f:03d}.jpg',quality=95,subsampling=0)
    finally:
        if not proof:
            film.stdin.close()
            if film.wait()!=0:
                raise RuntimeError('ffmpeg failed')
        suit.close()
        if extra:
            extra.close(proof)
    print(name,'frame margins L B R T',proj[frames].min(0).round(),flush=True)
    if not proof:
        if not close:
            np.save(DEST/f'screen{i:02}.npy',screen)
            look=m.look[1] if hasattr(m,'look') else np.zeros((N,4))
            np.savez(DEST/f'pose{i:02}.npz',skin=skin.astype('f'),world=world.astype('f'),nose=nose.astype('f'),
                     fear=fear.astype('f'),base=base,look=look.astype('f'))
        temp.replace(DEST/(name+'.mp4'))
        meta=dict(source=m.path.relative_to(ROOT).as_posix(),source_sha256=m.sha,clip_sha256=sha(DEST/(name+'.mp4')),
                  min_frame_margin=proj.min(0).tolist())
        (DEST/(name+'.json')).write_text(json.dumps(meta,indent=2),encoding='utf8')


if __name__=='__main__':
    s=V3Studio()
    for arg in sys.argv[1:]:
        if arg.startswith('--'):
            continue
        render(s,int(arg.removeprefix('close')),arg.startswith('close'),'--proof' in sys.argv)
