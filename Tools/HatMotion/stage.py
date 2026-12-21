"""Camera, projected event coordinates and original graphics for the offline reel."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from functools import lru_cache
from acting import TITLES
from drive import FIT, smooth

W,H=1920,1080
ASPECT=W/H
LIGHT=np.array([-.55,.74,.61])
LIGHT/=np.linalg.norm(LIGHT)


def view(cam, forward):
    w=-forward/np.linalg.norm(forward)
    u=np.cross([0,1,0],w)
    u/=np.linalg.norm(u)
    m=np.eye(4)
    m[:3,:3]=[u,np.cross(w,u),w]
    m[:3,3]=-m[:3,:3]@cam
    return m


def camera(t, style=1):
    # Keep the thrower, tray and recipient in the opening shot. Follow the flight
    # with one smooth dolly, then lock the camera so head sway is measurable.
    ease=lambda a,b: float(smooth(np.float64((t-a)/(b-a))))
    lift=ease(.44,1.09)
    flick=ease(1.12,1.68)
    pan=ease(1.27,1.92)
    push=ease(1.49,2.55)
    settle=ease(1.63,2.36)
    eye=np.array([.035+.22*push,1.59+.09*push,.125-.767*push])
    yaw=(-.09+.095*lift+.145*pan)*(1-push)
    margin=[.038,.024,.015,-.058,-.034,.003,-.085,.059,-.03,-.025,-.008,.052][style-1]
    tilt=-.174+.114*lift+.205*flick-(.152-margin)*settle
    V=view(eye,np.array([yaw,tilt,-1.]))
    f=2.39+([0.,0.,0.,.20,.11,.01,.33,-.025,.11,.10,.06,-.02][style-1])*push
    P=np.array([[f/ASPECT,0,0,0],[0,f,0,0],[0,0,-1.004,-.04008],[0,0,-1,0]])
    return eye, P@V


def lighting():
    at=np.array([.09,1.55,-.99])
    return np.diag([.87,.87,-.38,1.])@view(at+LIGHT*2.6,-LIGHT)+np.array(
        [[0,0,0,0],[0,0,0,0],[0,0,0,-.99],[0,0,0,0]])


def project(p, vp):
    c=vp[:3,:3]@p+vp[:3,3]
    w=vp[3,:3]@p+vp[3,3]
    return np.array([W/2*(1+c[0]/w),H/2*(1-c[1]/w)])


def screen_sample(h, m, world, vp, local):
    # Project the actual cuff center and horizontal radius. In flight use the body
    # centre, after contact use the precise target so the landing flare stays fixed.
    fit=np.array(FIT[m.i-1])
    anchor=-fit[:3]*.001/fit[3]
    cuff=m.pos[(m.pos[:,1]<.04)&(m.mat==m.mat[0])]
    r=np.percentile(abs(cuff[:,0]-anchor[0]),94)
    center=anchor.copy()
    center[1]=np.percentile(local[:,1],97)*.48
    point=world[:3,:3]@center+world[:3,3]
    if h[16]==3:
        point=h[1:4]
    rad=np.linalg.norm(project(point+world[:3,0]*r,vp)-project(point,vp))
    return [*project(point,vp),rad]


@lru_cache(1)
def backdrop():
    # A deliberately soft winter cyclorama with backlit spruces, pendant lights and a
    # cool pool of negative space behind the hats. No particles or trail effects.
    y,x=np.mgrid[0:H,0:W]
    f=np.exp(-((x/W-.52)**2*4.9+(y/H-.57)**2*2.3))
    sky=np.array([9,24,46])+f[...,None]*[25,76,87]
    base=Image.fromarray(sky.astype('uint8'))
    rng=np.random.default_rng(2718)
    layers=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(layers)
    for x,y,w,height in [(-70,1090,510,890),(275,1120,410,694),(456,1120,390,398),
                         (1470,1150,380,540),(1690,1100,465,766),(1910,1130,595,1050)]:
        for j in range(6):
            yy=y-height+j*height*.13
            r=w*(j+1)/12.
            d.polygon([(x,yy),(x+r,yy+height*.38),(x-r,yy+height*.38)],(6,45,63,192))
        for k in range(22):
            b=rng.uniform(.08,1.)
            xx=x+rng.normal(0,.21)*b*w
            yy=y-height+b*height
            rad=float(rng.uniform(3,15))
            col=[(255,188,93,185),(255,148,74,140),(147,216,234,143)][k%3]
            d.ellipse((xx-rad,yy-rad,xx+rad,yy+rad),col)
    for i in range(45):
        x=rng.uniform(0,W)
        y=rng.uniform(.05*H,.89*H)
        r=rng.uniform(1,5)
        d.ellipse((x-r,y-r,x+r,y+r),(221,247,255,75))
    base=Image.alpha_composite(base.convert('RGBA'),layers.filter(ImageFilter.GaussianBlur(13)))
    lights=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(lights)
    for side in [0,1]:
        pts=[]
        for x in range(-10,710,44):
            y=258-310*(x/660.)**1.6 if x>=0 else 258
            pts.append((W-x if side else x,y))
        d.line(pts,(12,26,32,155),7)
        for x,y in pts:
            r=rng.uniform(7,17)
            d.ellipse((x-r,y+17-r,x+r,y+17+r),(255,202,110,160))
    base=Image.alpha_composite(base,lights.filter(ImageFilter.GaussianBlur(6.5)))
    return base.convert('RGB')


@lru_cache(12)
def font(sz):
    return ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',sz)


def overlay(i, stage):
    im=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(im)
    title, action=TITLES[i-1]
    amber='#ffd286'
    white='#fcf7ef'
    def label(x,y,txt,size,col=white,anchor='lm'):
        d.text((x+1,y+2),txt,fill='#0c1c3477',font=font(size),anchor=anchor,stroke_width=2,stroke_fill='#0c1c3433')
        d.text((x,y),txt,fill=col,font=font(size),anchor=anchor)
    d.rounded_rectangle((64,56,71,136),3,fill=amber)
    label(91,69,f'{i:02d}   /   12',24,amber)
    label(89,116,title,39)
    label(W-63,72,'离线物理测试',26,white,'rm')
    label(W-63,111,'圣诞礼炮',20,'#90c6d5','rm')
    label(65,H-114,action,30)
    for k,(x,name) in enumerate(zip([66,220,330,440,550],['右手靠近','捏起','甩投','落头','摇头'])):
        col=amber if k==stage else '#a7c6ce'
        d.ellipse((x,H-65,x+10,H-55),fill=col)
        label(x+21,H-61,name,23,col)
    return im
