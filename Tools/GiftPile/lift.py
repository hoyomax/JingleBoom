"""Drive a spring-backed velvet tray after the lid has cleared the mouth."""
from pile import *
backup=OUT/'backup12'
initial=np.load(backup/'pile212.npz')
shelf=float(initial['shelf'])
def integrated():
    offset=speed=0.
    h=1/480
    heights=[];acc=[]
    for j in range(96):
        heights.append(offset)
        acc.append(0.)
        for n in range(16):
            t=(j+n/16)/30
            u=np.clip((t-23/30)/.45,0.,1.)
            target=.324*u*u*(3.-2.*u)
            omega=14.5
            force=(target-offset)*omega**2-2*.37*omega*speed
            speed+=h*force
            offset+=h*speed
            acc[-1]+=force/16
    motion=np.array(heights)
    u=np.clip((np.arange(96)-75)/20.,0.,1.)
    motion+=(.324-motion)*u*u*(3-2*u)
    return motion,np.array(acc)
def build():
    T=initial['frames'].copy()
    lift,acc=integrated()
    T[:,:,1]+=lift[:,None]
    print('tray',lift.max(),np.round(lift[22:56],3),'acc',acc.min(),acc.max())
    np.savez(OUT/'pile312.npz',frames=T,trayY=lift,shelf=shelf)
    # Approximate additional elastic shortening from force on each material.
    # The continuous 480 Hz solution is sampled before the per-item pressure solve.
    _,sizes,soft,masses=motion(12)
    R=rot(T[:,:,3:7])
    base=R[:,:,1,:]**2
    gain=soft[None,:]*(.44+.56*np.clip((.5-(T[:,:,1]-lift[:,None]-shelf))/.38,0,1))
    load=acc[:,None]/9.81
    strain=gain*np.clip(load*.055,-.013,.085)
    strain[:24]=0
    strain[69:]=0
    T[:,:,7:]*=1-strain[:,:,None]*(base*.94+.06)
    # Give the upper layer a delayed inertial response at the crest.
    T[:,:,1]+=np.maximum(0,-load-.84)*.027*(.35+soft[None,:])
    T[:,:,1]-=lift[:,None]
    np.savez(OUT/'pile313.npz',frames=T,shelf=shelf)
if __name__=='__main__':build()

