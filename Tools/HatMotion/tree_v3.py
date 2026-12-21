"""Per-hook pendulums, solid clearance tests and depth-aware lamp tracking."""
import json
import numpy as np
from model import N,DT,affine,load_trace,read_glb
from geometry import components,point_distance_sq
from drive import vector_rotation
from record import Geometry
from stage import W,H
from export_v3 import TREE,DEST,sha


def pendulum(anchors,R,length,k,states):
    """Matches OrnamentSwing.kt. The radial stop clears the wound wire."""
    rx=[.469472,-.559193,-.961262][k]
    rz=[.882948,.829038,.275637][k]
    omega=np.sqrt(9.81/np.clip(length,.016,.080))*(.78+.057*k)
    sign=[1,-1,1][k]
    count=int(np.ceil(DT*480))
    h=DT/count
    a=np.zeros(3)
    prev=np.zeros(3)
    sw=rate=lift=lr=0.
    out=[]
    for j in range(N):
        dp=anchors[j]-anchors[j-1]
        if not j or dp@dp>.0484:
            sw=rate=lift=lr=0.
            a[:]=prev[:]=0.
        else:
            speed=dp/DT
            a+=DT/(DT+.024)*(np.clip((speed-prev)/DT,-28.,28.)-a)
            prev=speed
            fx,_,fz=-R[j].T@(a+[0,9.81,0])
            if states[j]==1 and states[j-1]!=1:
                rate+=sign*10.6
            if states[j]!=1 and states[j-1]==1:
                rate-=sign*5.8
            if states[j]==3 and states[j-1]!=3:
                rate+=sign*8.5
                lr+=5.4
            drive=.91*np.tanh((rz*fx-rx*fz)/8.6)
            flare=.39*np.tanh((rx*fx+rz*fz)/8.6)
            for _ in range(count):
                rate+=h*(omega**2*(drive-sw)-.32*omega*rate)
                sw+=h*rate
                lr+=h*(1.32*omega**2*(flare-lift)-.48*omega*lr)
                lift+=h*lr
        tangent=.74*np.tanh(sw/.74)
        radial=[.833,.615,1.086][k]+.137*np.tanh(lift/.24)
        out.append([rx*tangent-rz*radial,0,rz*tangent+rx*radial])
    return vector_rotation(np.array(out))


def clearance(local,centers,faces,radius):
    # A sphere enclosing the entire ornament, measured against moving triangles.
    lowest=[]
    for j in range(0,N,10):
        tr=local[j:j+10,faces]
        ds=point_distance_sq(centers[j:j+10,None,:],tr)
        lowest.extend(np.sqrt(ds.min(1))-radius)
    return np.asarray(lowest)*1000


class Ornaments:
    def __init__(self,studio,suit,m,skin):
        self.studio=studio
        self.suit=suit
        layout=json.loads((TREE/'layout.json').read_text(encoding='utf8'))
        self.lights=layout['lights']
        self.xy=[]
        self.radii=[]
        self.track=np.zeros((180,len(self.lights),4),'f')
        for entity in self.lights:
            center=np.array(entity['xyz'])
            radius=entity['radius']
            d=np.linalg.norm(m.pos-center,axis=1)
            # Only the lamp sphere, not its socket, contributes to the centroid.
            sel=abs(d-radius)<.000005
            assert sel.sum()>=6
            a=suit.local[:,sel].mean(1)+(center-m.pos[sel].mean(0))
            self.xy.append(a)
            self.radii.append(radius)
        self.xy=np.stack(self.xy,axis=1)
        self.radii=np.array(self.radii)
        self.objs=[]
        root=skin[:,np.where(m.order==0)[0][0]].astype(float)
        parent=suit.world@root
        R=parent[:,:3,:3]/np.linalg.norm(parent[:,:3,0],axis=1)[:,None,None]
        states=load_trace()[0,:,16]
        cs=components(m)
        self.report=[]
        self.centers=[]
        self.local=[]
        solids=m.f[np.concatenate([cs[0],cs[2],cs[3]])]
        tinsel=m.f[np.char.startswith(m.mat[m.f[:,0]],'M_01_Tinsel')]
        for k,b in enumerate(layout['balls']):
            anchor=np.array(b['xyz'])
            length=b['length']
            p=parent[:,:3,:3]@anchor+parent[:,:3,3]
            offset=pendulum(p,R,length,k,states)
            T=affine(offset,anchor)
            self.local.append(T)
            world=parent@T
            g,read,digest=read_glb(TREE/b['asset'])
            for idx,primitive in enumerate(g['meshes'][0]['primitives']):
                attr=primitive['attributes']
                points=read(attr['POSITION'])
                normals=read(attr['NORMAL'])
                faces=read(primitive['indices'])
                pbr=g['materials'][primitive['material']]['pbrMetallicRoughness']
                mat=dict(studio.plain,factor=tuple(pbr['baseColorFactor']),metallic=pbr['metallicFactor'],
                         roughness=pbr['roughnessFactor'])
                geom=Geometry(studio,np.column_stack((points,normals,np.ones_like(points))),faces,mat)
                self.objs.append((geom,world))
                if idx:
                    continue
                center=points.mean(0)
                rr=np.linalg.norm(points-center,axis=1).max()
                c=offset@center+anchor
                centers=np.einsum('fij,fj->fi',root[:,:3,:3],c)+root[:,:3,3]
                self.centers.append(centers)
                solid=clearance(suit.local,centers,solids,rr)
                trim=clearance(suit.local,centers,tinsel,rr)
                d=1000*np.linalg.norm(c-c[0],axis=1)
                rest=np.sqrt(point_distance_sq(center+anchor,m.pos[solids]).min())-rr
                self.report.append(dict(asset=b['asset'],sha256=digest,peak_swing_mm=float(d.max()),
                                        body_wire_min_mm=float(solid.min()),rest_body_wire_mm=float(rest*1e3),
                                        trim_min_mm=float(trim.min()),trim_proxy_overlaps=int((trim<0).sum()),
                                        worst=int(solid.argmin()),radius_mm=float(1000*rr)))
                print(self.report[-1],flush=True)
        self.original=suit.frame
        suit.frame=self.frame

    def frame(self,j):
        for obj,world in self.objs:
            obj.obj=world[j]
        return [*self.original(j),*[o for o,w in self.objs]]

    def project(self,f,j,vp):
        q=vp@self.suit.world[j]
        h=self.xy[j]@q[:,:3].T+q[:,3]
        w=h[:,3]
        xy=(h[:,:2]/w[:,None]*[1,-1]+1)*[W/2,H/2]
        r=self.radii*np.linalg.norm(q[0,:3])*W/2/w
        # Use resolved depth of the rendered scene, including the moving hand,
        # foliage cutouts, recipient, and all independent ornament meshes.
        view=self.studio.final.read(components=1,attachment=-1,dtype='f4',alignment=1)
        depth=np.frombuffer(view,'<f4').reshape(H,W)[::-1]
        a=np.arange(8)*np.pi/4
        taps=np.vstack([[0.,0.],.52*np.column_stack((np.sin(a),np.cos(a)))])
        px=np.floor(xy[:,None]+r[:,None,None]*taps).astype(int)
        sample=depth[px[:,:,1].clip(0,H-1),px[:,:,0].clip(0,W-1)]
        z=.04008/(2.004-2*sample)
        radius=self.radii*np.linalg.norm(self.suit.world[j,:3,0])
        ok=(z>w[:,None]-radius[:,None]*1.12)&(z<w[:,None]+radius[:,None]*.72)
        visible=np.clip((ok.sum(1)-1)/6.,0.,1.)
        self.track[f]=np.column_stack([xy,r,visible])

    def close(self,proof):
        for obj,_ in self.objs:
            obj.release()
        self.suit.frame=self.original
        print('visible lamps',np.sum(self.track[:,:,3]>0,axis=0),flush=True)
        if not proof:
            assert 1<self.track[:,:,3].sum(1).mean()<12
            np.save(DEST/'lights.npy',self.track)
            np.save(DEST/'ornaments.npy',np.stack(self.local,axis=1).astype('f'))
            (DEST/'balls.json').write_text(json.dumps(self.report,indent=2),encoding='utf8')
