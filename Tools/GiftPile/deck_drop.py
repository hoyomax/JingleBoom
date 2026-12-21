"""Offline launcher drop, SI units, Y up, quaternion xyzw.
The chamber is latched (frame 29). Use glTF geometry for the convex support
map and bake the resulting floor-space motion for MagneticMount at 90 Hz.
"""
from deck_clearance import D, P, read_glb, points, nodes
from model import rot
from math import sin,cos,sqrt,exp
import numpy as np
import json

SCALE=1.18
HZ=90
SUB=10
DT=1/(HZ*SUB)
WAIT=145
Y=np.array([0.,1.,0.])
COM=np.array([.021,-.008,.008])
# Principal radii of gyration of the brass front ring, hollow receiver and handle.
I=np.diag([.0109,.055,.054])
INV=np.linalg.inv(I)

def vertices():
    for child in nodes[40]['children']:
        if child==35:continue
        for i,tri in points(child,29):
            yield nodes[i]['name'],tri.reshape(-1,3)
    grip,r,_=read_glb(D/'SideGrip.glb')
    for n in grip['nodes']:
        assert not any(k in n for k in ('matrix','translation','rotation','scale'))
        for p in grip['meshes'][n['mesh']]['primitives']:
            yield n['name'],r(p['attributes']['POSITION'])

def cloud():
    groups=list(vertices())
    v,idx=np.unique(np.vstack([v for _,v in groups]),axis=0,return_index=True)
    ids=np.concatenate([np.full(len(v),name) for name,v in groups])[idx]
    return v*SCALE,ids

def hull(v):
    # Sample supporting faces of the convex hull. All original vertices are
    # checked after the bake, including poses between two stored frames.
    u=np.arange(3072)+.5
    z=1-u/1536
    r=np.sqrt(1-z*z)
    axes=np.stack([r*np.cos(2.39996323*u),z,r*np.sin(2.39996323*u)],axis=1)
    return np.unique(np.concatenate([(v@m.T).argmin(0) for m in np.array_split(axes,48)]))
def axis(i,a):
    q=np.zeros(4);q[i]=sin(a/2);q[3]=cos(a/2)
    return q
def cross(a,b):
    return np.array((a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]))
def mul(a,b):
    c=np.empty(4)
    c[:3]=a[3]*b[:3]+b[3]*a[:3]+cross(a,b)
    c[3]=a[3]*b[3]-a[:3]@b[:3]
    return c
def advance(q,w,dt):
    a=sqrt(w@w)
    dq=np.empty(4);dq[:3]=w*(sin(.5*dt*a)/max(a,1e-12));dq[3]=cos(.5*dt*a)
    p=mul(dq,q)
    return p/sqrt(p@p)
def smooth(t):
    u=min(1.,max(0.,t))
    return u*u*(3-2*u)
def pose(y,p,r):return mul(axis(1,y),mul(axis(2,p),axis(0,r)))
def simulate(surface,heading=.36,pitch=.07,roll=-.73,spin=-1.05,cor=.20):
    pos=np.array([.452,2.95,-.99])
    vel=np.array([-.092,-.22,.087])
    # Back-integrate from a slightly muzzle-down attitude so the nose and
    # rear saddle are distinct contacts. Angular momentum is conserved in air.
    q=pose(heading,pitch,roll)
    R=rot(q)
    L=R@I@np.array([spin,1.03,.56])
    for _ in range(658):
        R=rot(q)
        q=advance(q,R@INV@R.T@L,-DT)
    rows=[];events=[];peak=0;last=-200
    for n in range(WAIT*SUB+1):
        R=rot(q)
        if n%SUB==0:rows.append(np.r_[pos-R@COM,q])
        W=R@INV@R.T
        vel[1]-=9.81*DT
        pos+=vel*DT
        q=advance(q,W@L,DT)
        R=rot(q);W=R@INV@R.T
        h=surface@R[1]+pos[1]
        depth=float(h.min())
        if depth>0:continue
        pos[1]-=depth
        # Solve at the deepest contacts first. Friction acts at the same
        # lever arm, so translation, rocking and roll trade momentum.
        indices=np.flatnonzero(h<depth+.00012)
        total=0
        for k in indices[h[indices].argsort()[:6]]:
            arm=R@surface[k]
            v=vel+cross(W@L,arm)
            if v[1]>=0:continue
            r=cross(arm,Y)
            bounce=cor*smooth((-v[1]-.28)/1.1)
            j=-(1+bounce)*v[1]/(1+r@W@r)
            vel[1]+=j; L+=j*r;total+=j
            v=vel+cross(W@L,arm);v[1]=0
            speed=sqrt(v@v)
            if speed>1e-9:
                tangent=-v/speed;r=cross(arm,tangent)
                friction=min(.26*j,speed/(1+r@W@r))
                vel+=friction*tangent;L+=friction*r
        if total>.075:
            if n-last>18:
                events.append([n+1,total,int(h.argmin())])
            else:events[-1][1]+=total
            last=n
        # Small rolling resistance for the uneven trim on the barrel.
        L*=exp(-min(.30,total*.30)-DT*9.8)
        vel[[0,2]]*=exp(-DT*4.2)
    return np.array(rows),events

def follow(hits):
    # Damped local modes in radians, triggered by measured impact times.
    # Ring and clapper lag the body. The light ribbon tips flex further
    # than their loops. Return to the closed, idle mechanism at WAIT.
    from deck_clearance import channels
    parts={6:(2,.39,22,4.2,0),4:(2,.23,29,5,.026),8:(2,-.19,61,8,.005),
           12:(0,-.14,32,6,.009),14:(0,.16,31,5.8,.015),
           16:(0,-.28,27,5.4,.025),18:(0,.31,24,5.1,.033)}
    result={}
    for i,(ax,gain,w,decay,delay) in parts.items():
        base=channels[i,'rotation'][28]
        keys=[]
        for j in range(WAIT+1):
            t=j/HZ
            wave=0
            for hit,impulse,k in hits:
                u=t-hit/(HZ*SUB)-delay
                if u>=0:
                    wave+=min(1.,sqrt(impulse/4))*exp(-decay*u)*sin(w*u)
            flutter=.17*sin(w*.45*t)*smooth(t*3)*(1-smooth((t-.56)/.17)) if i!=8 else 0
            ang=gain*(wave+flutter)*smooth((WAIT-j)/19)
            keys.append(mul(base,axis(ax,ang)))
        result[i]=np.array(keys)
    return result

def validate(rows,animated,V,N):
    from deck_clearance import channels
    # Check interpolated poses at 720 Hz; static and articulated vertices
    # are tested separately so a moving bow cannot hide a floor violation.
    steps=np.arange(8*(len(rows)-1)+1)/8
    j=steps.astype(int)
    u=(steps-j)[:,None]
    s=rows[j]*(1-u)+rows[np.minimum(j+1,len(rows)-1)]*u
    s[:,3:]/=np.linalg.norm(s[:,3:],axis=1)[:,None]
    up=rot(s[:,3:])[:,1]
    static=np.array([not n.startswith(('SM_Satin','SM_Swallow','SM_Needle','SM_Split','SM_Sleigh')) for n in N])
    low=np.concatenate([(V[static]@x.T).min(0) for x in np.array_split(up,32)])+s[:,1]
    originals={i:channels[i,'rotation'][28].copy() for i in animated}
    moving=[]
    try:
        for n,(f,frac) in enumerate(zip(j,u[:,0])):
            for i,keys in animated.items():
                a=min(WAIT,f);b=min(WAIT,f+1)
                channels[i,'rotation'][28]=keys[a]*(1-frac)+keys[b]*frac
            bottom=min((tri.reshape(-1,3)@up[n]).min() for root in (6,8,20) for _,tri in points(root,29))
            moving.append(float(bottom*SCALE+s[n,1]))
    finally:
        for i,x in originals.items():channels[i,'rotation'][28]=x
    assert min(low)>0 and min(moving)>0,(min(low),min(moving),low.argmin()/8)
    assert (s[1:,3:]*s[:-1,3:]).sum(1).min()>.999
    return dict(samples=len(s),body_min_mm=round(float(min(low)*1000),3),
                trim_min_mm=round(min(moving)*1000,3))

def bake():
    import struct
    V,N=cloud()
    ids=hull(V)
    rows,hits=simulate(V[ids]-COM,.33,.17,-.86,3.73,.32)
    rows[:,[0,2]]+=[.396,-.918]-rows[-1,[0,2]]
    # Blend the final sub-millimetre solver residual into a true sleep.
    for i in range(121,WAIT):
        rows[i]+=(rows[-1]-rows[i])*smooth((i-121)/22)
        rows[i,3:]/=np.linalg.norm(rows[i,3:])
    rest=rows[-1].copy()
    for i in range(1,35):
        # Rock on the brass edge, then break contact before the arm pull.
        u=i/34
        load=smooth(u/.39)-smooth((u-.39)/.52)
        lift=smooth((u-.38)/.62)
        q=mul(rest[3:],pose(.086*lift,.038*load-.045*lift,.085*load+.21*lift))
        rows=np.vstack((rows,np.r_[rest[0]-.015*lift,.059*lift,rest[2]+.041*lift,q]))
    support=-(rot(rows[:,3:])[:,1]@V.T).min(1)
    rows[:WAIT+1,1]=np.maximum(rows[:WAIT+1,1],support[:WAIT+1])
    rows[WAIT+1:,1]+=support[WAIT+1:]
    rows[:,1]+=.0009
    animated=follow(hits)
    report=validate(rows,animated,V,N)
    report['impacts']=[dict(frame=n/SUB,part=str(N[ids[k]]),impulse=round(float(j),4)) for n,j,k in hits]
    report['vertices']=len(V)
    print(report)
    assert len(rows)==180 and len(hits)>=4
    P.mkdir(parents=True,exist_ok=True)
    (P/'landing_qa.json').write_text(json.dumps(report,indent=2))
    # Preserve the original deck-space offset, removed in readLanding.
    rows[:,0]+=.72
    (D/'landing.bin').write_bytes(rows.astype('>f4').tobytes())
    with (D/'settle.bin').open('wb') as f:
        f.write(struct.pack('>II',1,len(animated)))
        for i,keys in animated.items():
            name=nodes[i]['name'].encode('ascii')
            f.write(struct.pack('>H',len(name))+name+keys.astype('>f4').tobytes())

if __name__=='__main__':bake()
