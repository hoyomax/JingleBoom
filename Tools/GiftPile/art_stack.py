"""Authored pre-seat constraints, expressed in basket coordinates with absolute glTF scales."""
from pile import *
def rotation(angles):
    x,y,z=np.radians(angles)/2
    a,b,c=np.sin([x,y,z]);d,e,f=np.cos([x,y,z])
    return np.array([a*e*f-b*c*d,b*d*f+a*c*e,c*d*e-a*b*f,d*e*f+a*b*c])

def ramp(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)

def stage():
    return np.array(json.loads(Path(__file__).with_name("art_targets.json").read_text()))
if __name__=='__main__':
    np.savez(OUT/'pile701.npz',frames=np.tile(stage(),(96,1,1)),shelf=.164,trayY=np.full(96,.431))
