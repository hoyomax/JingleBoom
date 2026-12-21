"""Sample the authored root tracks in the final, yaw-aligned basket frame. All metres."""
from assets import *
import sys
sys.path.insert(0,str(ROOT/'Tools/HatMotion'))
from model import rot,read_glb
from contact import intersects
def quat(R):
    x,y,z=R.transpose(1,2,0)
    a,b,c=x
    d,e,f=y
    g,h,i=z
    k=np.array([[a-e-i,b+d,c+g,h-f],
                [b+d,e-a-i,f+h,c-g],
                [c+g,f+h,i-a-e,d-b],
                [h-f,c-g,d-b,a+e+i]]).transpose(2,0,1)
    q=np.linalg.eigh(k)[1][:,:,-1]
    if q[0,-1]<0:q[0]*=-1
    assert np.max(abs(rot(q)-R))<1.e-5
    return q

def read_mesh(group):
    f=DIR/(group+'.glb')
    g,read,_=read_glb(f)
    parts=g['meshes'][0]['primitives']
    verts=[]
    faces=[]
    count=0
    for p in parts:
        pts=read(p['attributes']['POSITION']).astype(float)
        verts.append(pts)
        faces.append(read(p['indices']).astype(int).reshape(-1,3)+count)
        count+=len(pts)
    return np.vstack(verts),np.vstack(faces)

def raw(group):
    src=D[group][:96].astype(float)
    base=D['body'][-1]
    yaw=np.arctan2(base[1,0],base[0,0])
    c,s=np.cos(yaw),np.sin(yaw)
    toLocal=AX@np.array([[c,s,0],[-s,c,0],[0,0,1]])
    R=toLocal@src[:,:3,:3]@AX.T
    q=quat(R)
    for i in range(1,len(q)):
        if np.dot(q[i-1],q[i])<0:q[i]*=-1
    p=src[:,:3,3].copy()
    p[:,:2]-=base[None,:2,3]
    if group=='body':
        p+=(src[:,:3,:3]@ORIGIN)-ORIGIN
    xyz=p@toLocal.T*S
    return np.c_[xyz,q]

def gaps(pts,a):
    return (pts@rot(a[:,3:])[:,1,:].T).min(0)+a[:,1]

def joint_test(body,lid,b,l,fb,fl):
    def pose(v,x):return v@rot(x[3:]).T+x[:3]
    return intersects(np.vstack((pose(b,body),pose(l,lid))),fb,fl+len(b))

if __name__=='__main__':
    b,fb=read_mesh('body')
    l,fl=read_mesh('lid')
    body=raw('body')
    lid=raw('lid')
    for t in [0,17]+list(range(18,50))+[55,70,95]:
        hit=joint_test(body[t],lid[t],b,l,fb,fl)
        print(t,round(gaps(b,body)[t],3),round(gaps(l,lid)[t],3),hit,lid[t,3:].round(2))

