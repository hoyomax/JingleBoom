"""Original toy-scale test actor and right hand. Coordinates in the builders are mm."""
from functools import lru_cache
import numpy as np

SKIN='f4aa79'
ROSE='da704f'
HAIR='472329'
INK='281724'
SHELL='fff3dc'
RED='c12031'
PINE='076161'
HONEY='f6ae30'


@lru_cache(None)
def strip(rings, steps):
    a = np.arange((rings-1)*steps)
    b = a+1 - ((a+1)%steps==0)*steps
    return np.stack((a,b,a+steps,b,b+steps,a+steps),1).ravel()


@lru_cache(None)
def unit(rings, steps):
    a = np.linspace(-np.pi/2,np.pi/2,rings)[:,None]
    b = np.arange(steps)*np.pi*2/steps
    return np.stack((np.cos(a)*np.sin(b),np.sin(a)+0*b,np.cos(a)*np.cos(b)),2)


def normalize(q):
    return q / np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1e-9)


class Model:
    def __init__(self):
        self.vertices, self.faces = [], []
        self.n=0

    def add(self, pos, normal, col):
        a,b = pos.shape[:2]
        rgb = np.array(list(bytes.fromhex(col))) / 255
        self.vertices.append(np.concatenate((pos*.001,normal,np.broadcast_to(rgb,pos.shape)),axis=2).reshape(-1,9))
        self.faces.append(strip(a,b)+self.n)
        self.n+=a*b

    def ball(self, p, scale, col, angle=0, rings=17, steps=28):
        q=unit(rings,steps)
        n=normalize(q/scale)
        v=q*scale
        if angle:
            a=np.deg2rad(angle)
            mat=np.array([[np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1]])
            v=v@mat
            n=n@mat
        self.add(v+p,n,col)

    def rope(self, path, radius, col, steps=16, caps=True):
        p=np.array(path,float)
        r=np.broadcast_to(radius,(len(p),))
        if len(p)>=3:
            # Interpolate the center line, retaining the distal pad positions.
            ps=np.vstack((p[0],p,p[-1]))
            a,b,c,d=ps[:-3],ps[1:-2],ps[2:-1],ps[3:]
            t=np.linspace(0,1,4,endpoint=False)[None,:,None]
            line=b[:,None]+.5*((c-a)[:,None]*t+(2*a-5*b+4*c-d)[:,None]*t*t+(-a+3*b-3*c+d)[:,None]*t*t*t)
            p=np.vstack((line.reshape(-1,3),p[-1]))
            r=np.interp(np.arange(len(p))*.25,np.arange(len(r)),r)
        u=normalize(np.gradient(p,axis=0))
        ref=np.eye(3)[np.argmin(np.max(abs(u),axis=0))]
        v=normalize(np.cross(ref,u))
        w=np.cross(u,v)
        t=(np.arange(steps)*2*np.pi/steps)[None,:,None]
        n=v[:,None]*np.cos(t)+w[:,None]*np.sin(t)
        self.add(p[:,None]+n*r[:,None,None],n,col)
        if caps:
            for j in [0,-1]:
                self.ball(p[j],[r[j]]*3,col,rings=9,steps=steps)

    def buffers(self):
        return np.vstack(self.vertices).astype('f'),np.hstack(self.faces).astype('u4')


def face():
    s=Model()
    s.ball([0,-62,0],[84,115,95],SKIN,rings=45,steps=72)
    # Sculpted hair cap confined to the forehead band and head collider envelope.
    q=unit(32,72)
    a=np.arctan2(q[:,:,0],q[:,:,2])
    low=.07+.35*np.cos(a)+.07*np.sin(3*a)+.045*np.sin(6*a)
    u=np.linspace(0,1,32)[:,None]
    phi=low+(np.pi/2-low)*u
    n=np.stack((np.sin(a)*np.cos(phi),np.sin(phi),np.cos(a)*np.cos(phi)),axis=2)
    s.add(n*[86,117,97]+[0,-62,0],n,HAIR)
    s.ball([-21,-13,79],[34,11,7],HAIR,19)
    s.ball([-44,-20,64],[23,9,8],HAIR,32)
    for k in [-1,1]:
        s.ball([k*83,-76,2],[13,21,13],SKIN)
        s.ball([k*88,-76,10],[7,13,5],ROSE)
        s.ball([k*78,-27,11],[6,29,25],HAIR,-k*13)
        s.ball([k*29,-63,88],[13,16,5.3],'ffefd5',-k*6)
        s.ball([k*28,-63,92],[8.8,12,5],INK)
        s.ball([k*28-2.5,-59,96.8],[2.6,3,1.2],'fffaf1')
        s.rope([[k*16,-40,91],[k*29,-36.5,86],[k*43,-41,79]],[2.6,3.8,2.2],HAIR)
        # Curved cheek highlights follow the exact ellipse.
        for j in (-1,0,1):
            x=k*(42+5*j)
            y=-90+(-1)**j*2
            z=95*np.sqrt(1-(x/84)**2-((y+62)/115)**2)
            s.ball([x,y,z],[1.54,1.6,1.7],'bc6049')
    s.ball([0,-84,94],[10.8,9,9],'ef9061')
    s.rope([[-22,-105,85],[-15,-110,84.5],[-4,-114,84.3],[8,-113,84.3],[18,-108,84],[22,-103,85]],
           [2,3.7,4,3.7,2.6,2],INK)
    s.rope([[-14,-108,87],[-5,-111,87],[6,-110.2,87],[16,-106.5,86]],[.85,1.6,1.55,.9],SHELL)
    return s.buffers()


def body():
    s=Model()
    # Head origin is 62 mm above the ellipsoid centre.
    s.ball([0,-193,1],[46,84,44],SKIN)
    # Extend the test actor past the lower edge of the opening wide shot.
    q=unit(50,64)
    height=np.minimum(q[:,:,1],0)
    torso=q*[209,210,126]+[0,-417,-15]
    torso[:,:,1]+=height*175
    torso[:,:,[0,2]]/=np.maximum(.45,1-height[:,:,None]**2*.72)
    s.add(torso,normalize(q/[209,210,126]),PINE)
    s.ball([0,-715,-12],[194,102,119],'073941')
    for k in [-1,1]:
        s.ball([k*92,-925,-20],[92,255,108],'1a2b42')
        s.rope([[k*141,-311,-26],[k*193,-371,-21],[k*226,-510,-3],[k*229,-666,36]],
               [64,61,57,47],PINE,32)
        s.rope([[k*229,-656,34],[k*228,-675,38]],[49,49],'073941',28)
        s.ball([k*225,-726,40],[40,59,49],RED)
        s.ball([k*208,-714,78],[20,36,23],RED)
    for y,col in [(-204,'90162b'),(-190,RED),(-179,RED),(-171,'df3c2a')]:
        s.ball([0,y,-6],[101,29,94],col,rings=17,steps=48)
    s.rope([[50,-195,61],[56,-221,75],[65,-259,92],[86,-303,100],[77,-368,117]],
           [26,29,26,27,25],RED,28)
    for y in (-276,-310,-344):
        s.ball([-15,y,111-((y+417)/210)**2*66],[7,7,9],HONEY)
    for y in (-410,-483,-556,-629):
        s.ball([-15,y,111],[8,8,8],HONEY)
    for k in (-1,1):
        for j in range(7):
            ang=(j+.45)*.207
            x=k*185*np.sin(ang)
            y=-323+8*np.cos(ang)
            z=111*np.cos(ang)-15
            s.rope([[x-7,y-8,z+k*4],[x,y,z+1],[x+7,y-8,z-k*4]],2.6,SHELL,8)
    return s.buffers()


@lru_cache(120)
def hand(gap):
    """Right glove. Fixed fingertip centers from the trace; flexion fills missing phalanges."""
    s=Model()
    # Hand-local +X points towards wrist. Index further from viewer, thumb on near side.
    a=np.array([1.,.24*gap,-.43863*gap])
    b=-a
    spread=(gap-16)/83
    s.rope([a,a+[14,14,-4],a+[35,26,-8],[65,35+16*spread,-23-8*spread],[90,24,-14]],
           [8.1,9,10,11.5,12.5],SHELL,24)
    s.rope([b,b+[14,1,5],b+[32,1,12],[59,3-11*spread,26],[88,12,21],[106,13,10]],
           [8.6,9.7,11.8,14.5,18,18],SHELL,24)
    s.ball([98,16,0],[43,25,37],SHELL,-10)
    for j in range(3):
        x=60+j*12
        z=-16+16*j
        s.rope([[x+23,23,z],[x,12,z-2],[x-8,-6,z],[x+13,-16,z+4],[x+24,-10,z+5]],
               [11,10.8,10,9.5,8.3],SHELL,18)
    # The forearm runs off the lower right of frame.
    s.rope([[113,13,1],[166,-11,20],[250,-78,65],[410,-238,151]],[27,34,44,54],RED,36)
    s.rope([[123,10,4],[138,4,11],[147,0,14]],[35,38,35],SHELL,32)
    s.rope([[157,-5,17],[163,-9,19]],[35,35],HONEY,32,False)
    s.rope([[174,-16,23],[177,-18,25]],[37,37],SHELL,32,False)
    return s.buffers()
