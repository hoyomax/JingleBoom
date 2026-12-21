"""Authored placement rails + gravity and mesh seating for the actual 18 miniatures."""
from compact import *

ORDER=[7,10,8,13,16,14,17,6,2,11,15,12,3,5,4,9,1,0]
# model id : x, z (millimetres), pitch yaw roll in degrees
GUIDE=[
 (-92,14,-8,2,-11),
 (119,-72,-10,-13,-19),
 (-174,231,-19,-4,13),
 (-318,-5,-14,13,16),
 (318,-4,-14,-16,-13),
 (-257,-166,-14,12,11),
 (-332,98,-29,6,22),
 (95,-148,-9,-9,-18),
 (-105,62,-7,-6,13),
 (25,105,-18,1,9),
 (-117,-152,-12,-3,17),
 (230,213,-8,-15,-18),
 (119,333,-21,0,0),
 (108,97,-12,-2,11),
 (162,20,17,-15,-46),
 (16,265,-12,2,2),
 (-53,220,-13,-5,27),
 (-134,-48,-7,-8,-11)]
def rotation(angles):
    x,y,z=np.radians(angles)/2
    a,b,c=np.sin([x,y,z]);d,e,f=np.cos([x,y,z])
    return np.array([a*e*f-b*c*d,b*d*f+a*c*e,c*d*e-a*b*f,d*e*f+a*b*c])

def ramp(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)

def pose():
    _,scale,soft,mass=motion(312)
    scale[12:]=np.array([1.10,1.26,1.09,1.55,1.12,1.11])/np.array(json.loads((APP/'docks.json').read_text()))[12:,3]
    row=np.zeros((18,10))
    for i,(x,z,a,b,c) in enumerate(GUIDE):
        row[i,:3]=[x*.001,0,z*.001]
        row[i,3:7]=rotation([a,b,c])
        row[i,7:]=scale[i]
    return row

def solver(maps,row,height,show=False):
    uv=(np.arange(maps.n)+.5)/maps.n-.5
    radius=np.sqrt(uv**2+uv[:,None]**2)
    depth=np.full((maps.n,maps.n),height,'f')
    depth[(radius>.343)&(radius<.44)]=.853
    sup=np.full_like(depth,-1,dtype=int)
    sup[depth>.85]=-2
    for i in ORDER:
        p,a,b,low,high=maps.surface(i,row[i])
        region=np.s_[a[0]:b[0],a[1]:b[1]]
        field=depth[region]
        owners=sup[region]
        h=field+p[:,:,1]
        at=np.unravel_index(h.argmax(),h.shape)
        dy=h[at]+.0002
        row[i,1]+=dy
        if show:print(i,'y', round(row[i,1],3),'top', round(high+dy,3),'support',owners[at])
        top=p[:,:,0]+dy
        owners[top>field]=i
        np.maximum(field,top,out=field)
    return row

if __name__=='__main__':
    q=solver(Maps(800),pose(),.50,True)
    np.savez(OUT/'pile701.npz',frames=np.tile(q,(96,1,1)),shelf=.164,trayY=np.full(96,.336))

