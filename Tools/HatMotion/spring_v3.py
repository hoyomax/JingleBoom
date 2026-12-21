"""Lateral and axial compliance for the 08 fixture. Mirrors GiftSpring.kt."""
import numpy as np
from drive import vector_rotation
from model import affine, DT, N

# Physical bending over the free turns. crown_01 is the static foot.
FLEX = np.array([0.,.185,.555,1.])
LIFT = np.array([.17,.35,.48])
LOW = np.array([[-.11694,-.02443,-.07797],[.11037,.01211,.06869],
                [-.06907,-.04164,.10831],[.06336,.02677,-.11828],
                [-.0944,-.03459,-.00214],[-.11423,-.02711,-.07777],[-.09116,-.03645,.03093]])
OMEGA = np.array([1.78,2.38,1.94])*2*np.pi
ZETA = np.array([.142,.158,.157])
GAIN = np.array([1.34,1.06,1.13])
KNOT = np.array([.0047,-.0226,.0004])


def bounded(q):
    """Convert energy to curvature. The coil foot stays vertical."""
    span = .034 if q[1]>0 else .0155
    dy = np.tanh(q[1]/span)*span
    a=np.array([19*q[2],0.,-37*q[0]])
    length=np.linalg.norm(a)
    a*=.798*np.tanh(length/.798)/max(length,1.e-10)
    return np.array([0.,dy,0.]),a


def run(p, R, worn, touch=None, dt=DT):
    """World-space inertial anchor sampled at lid height, before any LBS offsets."""
    pos = p+.23*R[:,:,1]
    velocity = np.zeros(3)
    accel = np.zeros(3)
    q = np.zeros(3)
    v = np.zeros(3)
    n = max(1,int(np.ceil(dt*480)))
    sub = dt/n
    output=[]
    for j in range(len(p)):
        if j:
            speed = (pos[j]-pos[j-1])/dt
            target = ((speed-velocity)/dt).clip(-26,26)
            accel += dt/(dt+.025)*(target-accel)
            velocity = speed
            local = -R[j].T@accel
            local -= 3.2*R[j,1]
            local[1] += 3.2
            force = local*GAIN
            if worn[j] and not worn[j-1]:
                v[1] -= .245
            if touch is not None:
                force += touch[j]
            for _ in range(n):
                v += (force-2*ZETA*OMEGA*v-OMEGA**2*q)*sub
                q += v*sub
        output.append(bounded(q))
    return np.array(output)


def tap_test():
    # Short, finite pushes directly onto the lid, then only spring and drag.
    time=np.arange(N)*DT
    pushes=np.zeros((N,3))
    for start,width,force in [(.48,.128,[-6.45,-2.7,.35]),(3.12,.138,[-7.35,-2.8,-.55])]:
        phase=((time-start)/width).clip(0.,1.)
        pushes+=np.sin(phase[:,None]*np.pi)**2*force
    return run(np.zeros((N,3)),np.broadcast_to(np.eye(3),(N,3,3)),np.zeros(N,bool),pushes)


def transforms(m, motion):
    """Integrate three segments along the curved centreline with tilted cross sections."""
    shift,angle=motion.transpose(1,0,2)
    S=np.broadcast_to(np.eye(4),(len(shift),12,4,4)).copy()
    phi=angle[:,None]*FLEX[None,:,None]
    R=vector_rotation(phi)
    mid=vector_rotation(.5*(phi[:,:-1]+phi[:,1:]))
    line=m.pivot[5:9]
    steps=np.einsum('fkij,kj->fki',mid,np.diff(line,axis=0))
    tip=line[0]+steps.sum(1)
    floor=(R[:,-1,1,:]@LOW.T).min(1)+tip[:,1]
    # Smooth contact constraint using seven extremal points on the actual canted lid.
    needed=.178-floor-shift[:,1]
    extension=shift[:,1]+.5*(needed+np.sqrt(needed*needed+.000016))
    steps[:,:,1]+=LIFT*extension[:,None]
    points=line[0]+np.cumsum(steps,axis=1)
    for k in range(3):
        S[:,k+6]=affine(R[:,k+1],points[:,k]-line[k+1],line[k+1])
    S[:,9:]=S[:,8:9]
    return S


def local_tracks(m, motion):
    """glTF local equivalents of transforms for the named optional performance."""
    S=transforms(m,motion)
    G=S@m.bind
    angle=motion[:,1]
    for j in (6,7,8):
        local=np.linalg.inv(G[:,j-1])@G[:,j]
        base=m.inv[j-1]@m.bind[j]
        yield j,'translation',local[:,:3,3]-base[:3,3]
        a=(angle@m.bind[j,:3,:3])*(FLEX[j-5]-FLEX[j-6])
        length=np.linalg.norm(a,axis=1,keepdims=True)
        yield j,'rotation',np.hstack([a*.5*np.sinc(.5*length/np.pi),np.cos(.5*length)])
