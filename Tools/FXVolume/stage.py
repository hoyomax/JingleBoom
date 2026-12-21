"""FXVolume camera and metrical event track. All motion is evaluated in seconds."""
import sys, os
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ASSET = HERE/'input'
OUT = ROOT/'output/FXVolume'
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(OUT/'deps'))

os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
import moderngl as gl
from math import sin, cos, pi, exp
from model import affine, Hat, read_glb
from cast import Model, unit, normalize
from functools import lru_cache

fps, duration = 60, 7.6
release, hit = 1.42, 2.80
aspect, lens = 16/9, 1.58
V=np.array

def smooth(t,a=0,b=1):
    v=np.clip((t-a)/(b-a),0,1)
    return v*v*(3-2*v)

def bell(t,c,w):
    return np.exp(-((t-c)/w)**2)

def mat(x=0,y=0,z=0,p=(0,0,0),pivot=None,scale=1):
    c,s=cos(x),sin(x)
    u,v=cos(y),sin(y)
    a,b=cos(z),sin(z)
    R=V([[a,-b,0],[b,a,0],[0,0,1.]])@V([[u,0,v],[0,1,0],[-v,0,u]])@V([[1,0,0],[0,c,-s],[0,s,c]])
    return affine(R*scale,p,pivot)

def hermite(rows):
    a=V(rows,dtype='d')
    keys=a[:,0]
    pts=a[:,1:]
    diff=np.diff(pts,axis=0)/np.diff(keys)[:,None]
    tan=np.zeros_like(pts)
    ab,bc=diff[:-1],diff[1:]
    tan[1:-1]=np.where(ab*bc>0, 2*ab*bc/np.where(ab+bc==0,1,ab+bc),0.)
    def curve(t):
        t=np.clip(t,keys[0],keys[-1])
        i=np.searchsorted(keys[1:-1],t)
        dt=keys[i+1]-keys[i]
        u=((t-keys[i])/dt)[...,None]
        return pts[i]+(pts[i+1]-pts[i])*u*u*(3-2*u)+dt[...,None]*u*(1-u)*((1-u)*tan[i]-u*tan[i+1])
    return curve

follow=hermite([[0,-.45,-.13,.048],[1.43,-.47,-.066,.085],[2.,-.32,-.243,-.065],
                [2.35,-.16,-.24,-.08],[2.76,-.09,.012,0],[hit,-.09,0,0],
                [2.96,-.085,.12,.04],[3.31,-.04,-.09,-.085],[3.77,-.008,-.035,.036],
                [4.52,.061,-.076,.082],[5.16,.01,-.026,.025],[5.9,-.065,.035,-.114],
                [6.46,.003,-.096,.005],[7.14,.091,.003,.085],[7.65,.013,-.036,.051]])
def body(t):
    dt=max(t-hit,0)
    h=-.034*sin(12.8*dt)*exp(-5.3*dt)+.005*sin((t-hit)*3.78)+.011*bell(t,2.28,.24)
    yaw,pitch,tilt=follow(t)
    root=mat(p=(.5,h,0))
    head=root@mat(pitch,yaw,tilt,pivot=V([0,-.126,0]))
    return root,head

def matrix(u,m):
    u.write(np.ascontiguousarray(m.T,'f').tobytes())

def points(m,p):
    return np.asarray(p)@m[:3,:3].T+m[:3,3]
