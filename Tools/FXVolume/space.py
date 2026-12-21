"""All dimensions in metres. Shared object, particle, lettering and camera transforms."""
import os, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output'/'FXVolume'
OUT.mkdir(exist_ok=True,parents=True)
sys.path[:0]=[str(OUT/'deps')]
from stage import *
OUT=ROOT/'output'/'FXVolume'
HERE=ROOT/'Tools'/'FXVolume'
import players as objects, shaders
import json
CAT=json.loads((HERE/"input/catalogue.json").read_text())["hats"]
import numpy as np
from math import tau
F=np.float32
def norm(a):
    return a/np.maximum(1e-8,np.linalg.norm(a,axis=-1,keepdims=True))

# The simulation has no screen-space input. Metres of travel along the world curve.
_rail_path=hermite([
 [-2,-.272,-.024,.79],[0,-.254,-.018,.82],[.66,-.218,.023,.795],
 [1.02,-.235,.014,.816],[1.37,-.364,-.094,.878],
 [1.6,-.224,-.049,.81],[1.88,.063,.20,.633],[2.13,.354,.397,.422],
 [2.32,.519,.445,.238],[2.50,.577,.396,.088],[2.66,.539,.265,.018],
 [2.83,.506,.144,.0],[3.0,.506,.144,0.]])
VARIANT=1
def track(t):
    p=_rail_path(t)
    i=VARIANT
    if i==1:return p
    u=np.clip((np.asarray(t)-1.37)/1.43,0,1)
    a=tau*u
    if i==2:x,y,z=-.123*np.sin(a),.049*np.sin(a),.128*np.sin(a+.1)
    if i==3:x,y,z=.062*np.sin(a),.088*np.cos(2*a+.24),-.078*np.cos(a)
    if i==4:x,y,z=-.041*np.cos(3*a),.074*np.sin(3*a-.61),.105*np.cos(2*a)
    if i==5:x,y,z=.027*np.cos(2*a),.048*np.sin(2*a),.177*np.cos(2*a)
    if i==6:x,y,z=.084*np.sin(a),-.055*np.cos(a+.4),-.122*np.sin(a)
    if i==7:x,y,z=.023*np.sin(a),.063*np.sin(a*1.58),.124*np.cos(a*1.58)
    if i==8:x,y,z=.086*np.sin(2*a),.048*np.cos(2*a),.165*np.sin(2*a)
    if i==9:x,y,z=-.122*np.sin(a),.043*np.sin(a+.42),-.126*np.cos(a)
    if i==10:x,y,z=-.137*np.sin(a),.068*np.cos(a),.206*np.sin(a+.58)
    if i==11:x,y,z=.036*np.cos(a*2.5),.043*np.sin(2.5*a),.088*np.sin(2*a)
    if i==12:x,y,z=.145*np.cos(a),.057*np.sin(a),-.13*np.cos(a)
    return p+(np.sin(np.pi*u)**2)[...,None]*np.stack([x,y,z],axis=-1)
ori=hermite([[0,-.05,-.38,.12],[.82,.02,.18,-.045],[1.34,.17,.49,.24],
 [1.68,-.13,-.57,.38],[1.98,-.22,-3.62,.15],[2.29,-.11,-6.16,-.26],
 [2.54,-.08,-6.51,-.12],[2.80,0,-tau,0]])
def hat_pose(t,s=0):
    x,y,z,scale=CAT[s]['fit']
    sock=body(t)[1]@mat(p=V([x,y,z])*.001,scale=scale)
    if t>=hit:return sock
    rx,ry,rz=ori(t)
    f=np.clip((t-1.37)/1.43,0,1)
    k=sin(pi*f)**2
    ry+=k*(.19+.029*s)*sin(tau*f+s)
    rz+=k*(.06+.038*(s%7))*cos(tau*f*2+s)
    if s in (2,5,9,11):ry=-ry
    motion=mat(rx,ry,rz,p=track(t),scale=scale)@mat(p=(-.006,-.154,0))
    q=smooth(t,2.56,hit)
    return motion*(1-q)+sock*q

aim=hermite([[0,-.042,-.022,.49],[.82,-.043,.001,.49],[1.41,-.046,.016,.42],
 [1.94,.095,.131,.371],[2.27,.192,.194,.32],[2.63,.252,.161,.18],
 [2.807,.37,.096,0],[3.035,.424,.133,0],[3.58,.497,.142,0.],
 [4.32,.50,.188,0],[5.68,.50,.202,0],[7.33,.50,.201,0]])
rail=hermite([[0,-.084,.024,1.67],[.9,-.041,.065,1.6],[1.405,.042,.079,1.908],
 [1.85,.052,.126,2.135],[2.37,.14,.202,2.107],[2.803,.255,.108,1.615],
 [3.13,.424,.205,1.851],[3.61,.602,.227,1.796],
 [4.53,.77,.188,1.569],[5.62,.546,.083,1.452],[7.36,.233,.189,1.536]])
def look(eye,at,f=1.55,bank=0.):
    w=norm(eye-at)
    u=norm(np.cross([0.,1.,0.],w)); v=np.cross(w,u)
    m=mat(z=bank)@affine(np.stack([u,v,w]))@mat(p=-eye)
    near=.028;far=36
    proj=np.diag([2*f/aspect,2*f,-(far+near)/(far-near),0.])
    proj[2,3]=-2.*near*far/(far-near)
    proj[3,2]=-1.
    return eye,proj@m
def main_cam(t):
    eye=rail(t)
    dt=max(0.,t-hit)
    eye[1]+=.013*exp(-14*dt)*sin(60*dt)
    focus=aim(t)
    focus[1]-=.108*smooth(t,5.8,7.45)
    eye[2]-=.23*smooth(t,5.85,7.55)
    return look(eye,focus,1.475-.102*bell(t,2.12,.38),-.042*bell(t,1.66,.35)+.028*bell(t,2.32,.33))
def orbit_cam(t,a):
    centre=V([.135,.143,.395]) if t<2.8 else V([.5,.177,0.])
    radius=2.09 if t<2.8 else (1.98 if t<3.6 else 1.576)
    v=.17+.17*sin(a*1.53)
    return look(centre+radius*V([sin(a)*cos(v),sin(v),cos(a)*cos(v)]),centre,1.326)

def link(p,v,w):
    """Batched transforms with v along local Y, column basis [x, y, z]."""
    u=norm(np.cross(w,v))
    return np.stack([u,norm(v),norm(np.cross(u,v))],axis=-1)
