"""FX04 camera and metrical event track. All motion is evaluated in seconds."""
import sys, os
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ASSET = ROOT/'app/src/main/assets/winter'
OUT = ROOT/'output/FX04'
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'output/HatLab/_work/lib'))
sys.path.append(str(ROOT/'Tools/HatMotion'))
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

cam=hermite([
    [0,-.052,.002,1.66],[1.04,-.018,.018,1.56],[1.45,.002,.047,1.84],
    [1.95,.036,.116,2.04],[2.31,.131,.162,1.94],[hit,.302,.124,1.54],
    [3.11,.389,.14,1.615],[3.95,.508,.174,1.50],[5.86,.535,.166,1.402],
    [6.48,.527,.159,1.382],[7.58,.485,.073,1.118]])
# Center of the moving hat, in world coordinates, m.
path=hermite([
    [-.6,-.25,-.043,.81],[0,-.236,-.005,.86],[.66,-.202,.042,.805],[.99,-.196,.037,.795],
    [1.39,-.339,-.094,.81],[1.57,-.252,-.076,.739],[1.82,.09,.154,.56],
    [2.055,.369,.349,.36],[2.30,.524,.404,.189],[2.47,.547,.379,.096],
    [2.68,.514,.251,.023],[2.80,.50,.145,0]])
turn=hermite([
    [0,-.03,-.24,.14],[.74,.078,.32,-.06],[1.12,.04,.52,-.115],
    [1.415,.12,.24,.23],[1.68,-.22,-.76,.375],[1.99,-.36,-3.92,.105],
    [2.28,-.18,-6.24,-.25],[2.53,-.12,-6.59,-.137],[hit,0,-2*pi,0]])
follow=hermite([[0,-.45,-.13,.048],[1.43,-.47,-.066,.085],[2.,-.32,-.243,-.065],
                [2.35,-.16,-.24,-.08],[2.76,-.09,.012,0],[hit,-.09,0,0],
                [2.96,-.085,.12,.04],[3.31,-.04,-.09,-.085],[3.77,-.008,-.035,.036],
                [4.52,.061,-.076,.082],[5.16,.01,-.026,.025],[5.9,-.065,.035,-.114],
                [6.46,.003,-.096,.005],[7.14,.091,.003,.085],[7.65,.013,-.036,.051]])
def camera(t):
    eye=cam(t)
    if t>hit:
        eye[1]+=.009*exp(-12*(t-hit))*sin(48*(t-hit))
    m=np.diag([2*lens/aspect,2*lens,-1.01,0.])
    m[2,3]=-.0804
    m[3,2]=-1.
    return eye,m@mat(p=-eye)

def body(t):
    dt=max(t-hit,0)
    h=-.034*sin(12.8*dt)*exp(-5.3*dt)+.005*sin((t-hit)*3.78)+.011*bell(t,2.28,.24)
    yaw,pitch,tilt=follow(t)
    root=mat(p=(.5,h,0))
    head=root@mat(pitch,yaw,tilt,pivot=V([0,-.126,0]))
    return root,head

def place(s,x,y,z,t):
    return cam(t)+np.stack(((x-.5)*aspect*z/lens,(.5-y)*z/lens,-z),axis=-1)

# Columns are time, center in the frame, and lens-to-subject distance.
tracks=[
 hermite([[-.3,.284,.57,.85],[.63,.315,.455,.82],[1,.31,.46,.824],
 [1.4,.2,.625,1.05],[1.56,.234,.58,1.23],[1.8,.434,.527,1.46],
 [1.97,.649,.342,1.59],[2.27,.806,.293,1.79],[2.44,.792,.30,1.75],
 [2.62,.697,.356,1.60],[2.8,.61,.479,1.54]]),
 hermite([[-.3,.373,.563,.89],[.63,.405,.46,.84],[1,.411,.47,.84],
 [1.4,.493,.612,1.12],[1.54,.422,.571,1.35],[1.78,.233,.35,1.628],
 [1.91,.306,.237,1.78],[2.12,.592,.257,1.83],[2.33,.75,.339,1.8],
 [2.47,.741,.336,1.72],[2.62,.676,.37,1.63],[2.8,.61,.479,1.54]])]
def center(t,s):
    x,y,z=np.moveaxis(tracks[s](t),-1,0)
    return place(s,x,y,z,t)

def costume(t,s):
    sc=[1.,1.045][s]
    sock=body(t)[1]@mat(p=(0,-.009+.001*s,0),scale=sc)
    if t>=hit:return sock
    rx,ry,rz=turn(t)
    R=mat(rx,ry,rz if not s else rz*(smooth(t,1.5,1.91)*2-1),p=center(t,s),scale=sc)@mat(p=(-.006,-.154,0))
    b=float(smooth(t,2.50,hit))
    if b>0:
        R[:3,:3]=(1-b)*R[:3,:3]+b*sock[:3,:3]
        R[:3,3]+=b*(sock[:3,3]-place(s,.61,.479,1.54,hit)+[.006*sc,.154*sc,0])
    return R

def matrix(u,m):
    u.write(np.ascontiguousarray(m.T,'f').tobytes())

def points(m,p):
    return np.asarray(p)@m[:3,:3].T+m[:3,3]

def project(m,p):
    return points(m,p)[...,:2]/(m[3,3]-np.asarray(p)[...,2,None])*[.5,-.5]+[.5,.5]
