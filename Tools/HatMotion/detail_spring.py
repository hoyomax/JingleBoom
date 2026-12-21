"""Low-force coil response. Keep early forces bounded and leave overshoot to the free solver."""
from soft_pass import *
from model import ROOT
from spring_v3 import transforms, run as old_run
from record_v3 import box_pose
import record_v3
from reaction_v3 import perform

NEW=SOFT/'detail_v2'
NEW.mkdir(exist_ok=True)
HZ=np.array([2.17,2.73,2.14])
OMEGA=HZ*2*np.pi
DRAG=2*np.array([.092,.115,.13])*OMEGA
CAP=np.array([2.2,4.5,2.2])
GAIN=np.array([.91,.86,.72])


def run(p,R,worn,touch=None,dt=DT):
    point=p+.23*R[:,:,1]
    velocity=np.zeros(3)
    accel=np.zeros(3)
    x=np.zeros(3)
    v=np.zeros(3)
    count=max(1,int(np.ceil(dt*480)))
    h=dt/count
    motion=[]
    for j,at in enumerate(point):
        if j:
            speed=(at-point[j-1])/dt
            accel+=dt/(dt+.051)*(np.clip((speed-velocity)/dt,-26,26)-accel)
            velocity=speed
            inertial=-(R[j].T@accel)-1.35*R[j,1]+[0,1.35,0]
            force=CAP*GAIN*np.tanh(inertial/CAP)
            if touch is not None:force+=touch[j]
            if worn[j] and not worn[j-1]:v[1]-=.245
            for _ in range(count):
                v+=h*(force-DRAG*v-OMEGA**2*x*(1+680*x*x))
                x+=h*v
        span=.034 if x[1]>0 else .0155
        a=np.array([15*x[2],0.,-26*x[0]])
        magnitude=np.linalg.norm(a)
        a*=.798*np.tanh(magnitude/.798)/max(magnitude,1e-10)
        motion.append([[0,span*np.tanh(x[1]/span),0],a])
    return np.array(motion)


def taps():
    t=np.arange(N)*DT
    f=np.zeros((N,3))
    for a,w,impulse in [(.48,.128,[-4.48,-1.8,.27]),(3.12,.138,[-5.12,-2.1,-.45])]:
        f+=np.sin(np.pi*np.clip((t-a)/w,0,1))[:,None]**2*impulse
    return run(np.zeros_like(f),np.broadcast_to(np.eye(3),(N,3,3)),np.zeros(N,bool),f)


def profile(a):
    x=np.rad2deg(a[:,1,2])
    return dict(peak_deg=float(abs(x).max()),over_41_pct=float(100*(abs(x)>41).mean()),
       max_step_30fps_deg=float(abs(np.diff(x[::3])).max()),max_step_90hz_deg=float(abs(np.diff(x)).max()),
       intermediate_pct=float(100*(abs(x[181:])<20).mean()))


def pose08(i,h):
    m=Hat(8,NEW/BOX)
    world=world_with_grip(h,m,np.broadcast_to(np.eye(4),(N,12,4,4)),vertex(m))
    p=world[:,:3,3]
    R=world[:,:3,:3]/np.linalg.norm(world[:,:3,0],axis=1)[:,None,None]
    old=old_run(p,R,h[:,16]==3)
    motion=run(p,R,h[:,16]==3)
    report=dict(old=profile(old),new=profile(motion),tap=profile(taps()))
    print('angles',report,flush=True)
    assert report['new']['max_step_30fps_deg']<20 and report['new']['over_41_pct']==0
    atomic(NEW/'spring_metrics.json',json.dumps(report,indent=2).encode())
    np.save(NEW/'spring_rotation.npy',np.stack([old[:,1],motion[:,1],taps()[:,1]]).astype('f'))
    skin=m.globals_to_skin(transforms(m,motion)@m.bind)
    nose=np.broadcast_to(np.eye(4),(N,4,4)).copy()
    skin,w,base,fear=perform(m,skin,world,h)
    skin=physics(m,h,dict(world=w,skin=skin))
    w=world_with_grip(h,m,skin[:,np.argsort(m.order)],vertex(m))
    TITLES[7]=('弹簧礼盒帽','簧圈弯曲，盒盖连续回摆')
    return m,skin,w,nose,base,fear,None


def main():
    # Exporter points only at this revision. Old tap and gameplay clips remain unchanged.
    export_v3.DEST=record_v3.DEST=NEW
    export_v3.tap_test=taps
    export_v3.gift()
    s=V3Studio()
    s.soft_motion=pose08
    render(s,8,False)
    render(s,8,True)
    import pack_v3,coil_check
    pack_v3.DEST=coil_check.DEST=NEW
    assert not any(row['hits'] for row in coil_check.test())


if __name__=='__main__':main()
