"""11 hand-laid tear. Dimensions in mm in the tilted toe frame."""
import sys,math,json
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from v3_core import *
from mathutils.bvhtree import BVHTree
from math import pi,tau,sin,cos
import bmesh
sc,o,src=read(11,True);out=ROOT/'knit_v4'/src.stem
me=o.data;replace_images(me.materials[0],out,'T_Loops')
c,m=local_axes(11)
shell=here(11,np.asarray([v.co for v in me.vertices])*1000)
surf=BVHTree.FromPolygons(shell,[list(f.vertices) for f in me.polygons if f.material_index==0])
bm=bmesh.new();bm.from_mesh(me)
bm.verts.ensure_lookup_table()
uv=bm.loops.layers.uv.active;skin=bm.verts.layers.deform.verify();keys=list(bm.verts.layers.shape.values())
old={v for f in bm.faces if f.material_index==2 for v in f.verts}
assert len(old)==360 and all(f.material_index==2 for v in old for f in v.link_faces)
vs=[v for v in bm.verts if v not in old and v.link_faces and v.link_faces[0].material_index==0 and abs(shell[v.index][0])<46 and abs(shell[v.index][1])<28 and shell[v.index][2]>-18]
near=np.array([shell[v.index] for v in vs])
bmesh.ops.delete(bm,geom=list(old),context='VERTS')
for i,n in enumerate(['Garnet','Spruce','Salmon','Fern']):
    mat=material('MAT_Yarn_'+n,(1,1,1),.81,coat=0,tex=out/f'T_Spun{i}.png')
    p=mat.node_tree.nodes.get('Principled BSDF')
    p.inputs['Specular IOR Level'].default_value=.27
    if i==0:me.materials[2]=mat
    else:me.materials.append(mat)
def weight(pt):
    weights={}
    d=np.linalg.norm(near-pt,axis=1)
    for idx in np.argsort(d)[:5]:
        for g,w in vs[idx][skin].items():weights[g]=weights.get(g,0)+w/(d[idx]**2+15)
    w=dict(sorted(weights.items(),key=lambda t:-t[1])[:4]);return {k:v/sum(w.values()) for k,v in w.items()}
def vert(p,w):
    v=bm.verts.new(Vector((np.array(p)@m+c)*.001))
    for key in keys:v[key]=v.co
    for g,k in w.items():v[skin][g]=k
    return v
def surface(x,h):
    q=surf.ray_cast((x,h+.095*x,36),(0,0,-1),64)[0]
    return q[2] if q else -8
def spin(line,slot,n=5):
    rows=[];fs=[];last=None;distance=0
    for j,(x,h,d,r) in enumerate(line):
        p=Vector((x,h,d))
        v0=Vector(line[max(0,j-1)][:3]);v1=Vector(line[min(len(line)-1,j+1)][:3])
        tangent=(v1-v0).normalized()
        if last is None:last=tangent.cross(Vector((0,0,1))).normalized()
        U=tangent.cross(last).normalized();S=U.cross(tangent).normalized();last=S
        if j:distance+=(p-v0).length
        w=weight(np.array(p));row=[]
        for i in range(n):
            a=tau*i/n+.07*sin(distance*.9)
            row.append(vert(p+(S*cos(a)+U*sin(a))*r,w))
        rows.append((row,distance))
    for (a,s),(b,t) in zip(rows,rows[1:]):
        for j in range(n):
            f=bm.faces.new([a[j-1],a[j],b[j],b[j-1]]);f.material_index=slot+2;f.smooth=True;fs.append(f)
            for l,u,v in zip(f.loops,[j,j+1,j+1,j],[s,s,t,t]):l[uv].uv=(u/n,v/6.8)
    for row,_ in rows[0],rows[-1]:
        f=bm.faces.new(row);f.material_index=slot+2;fs.append(f)
    bmesh.ops.recalc_face_normals(bm,faces=fs)
    assert all(e.is_manifold for f in fs for e in f.edges)
def path(points,slot,r,st=2,n=5,fitted=True):
    # fourth coordinate controls the amount of unraveling at each end.
    raw=np.array([(x,h+.095*x,(surface(x,h) if fitted else 0)+d,r*k) for x,h,d,k in points])
    sm=[]
    for j in range(len(raw)-1):
        a=raw[max(0,j-1)];b=raw[j];e=raw[j+1];f=raw[min(len(raw)-1,j+2)]
        for k in range(st):
            t=k/st
            val=.5*(2*b+(-a+e)*t+(2*a-5*b+4*e-f)*t*t+(-a+3*b-3*e+f)*t**3)
            val[3]=max(r*.073,val[3]);sm.append(val)
    spin(sm+[raw[-1]],slot,n)
# Rolled, deliberately uneven lip. Keep all yarn clear of the eyelids.
path([(-23,2,-.85,.62),(-19,6,.14,.82),(-14,8.5,1.1,1),(-10,9.9,1.9,1.13),(-9,12,.72,.88),(-6,13.3,-.8,.71)],1,1.65)
path([(-11,13,-.9,.71),(-8,10.6,1.38,.91),(-4,10,2.4,1.03),(.6,11.35,1.2,1.1),(4,10.2,1.5,.91),(8.5,9.8,1.83,1),(12,11,.84,1),(15,13.4,-.75,.42)],1,1.58)
path([(12.3,11.1,-.45,.9),(15.8,10,1.22,1),(19.3,7.55,1.36,1.05),(21.6,3,.82,.72),(23,2.6,-.66,.53)],1,1.62)
path([(-24,-1,-1,.37),(-21,-4,1,.94),(-18,-5.3,.67,1.15),(-15,-7.4,2.06,.87),(-12,-9.7,1.82,.99),(-8,-10.4,2.22,1.13),(-5,-12.6,-1,.53)],1,1.6)
path([(-8,-13.4,-.8,.53),(-5,-11.2,2.05,.89),(-3,-10.1,2.6,1.15),(1,-10.8,1.8,.94),(5,-11.4,1.4,1.05),(9,-10.9,1.8,.85),(13.5,-9.1,1.36,1.1),(16.5,-8.5,.44,.84),(20,-10.8,-.83,.54)],1,1.57)
path([(16,-9.1,-.66,.58),(18.4,-6.8,.43,.8),(20.8,-5.4,1.79,1.02),(21.3,-3.2,1.84,.88),(22.9,-1.4,.98,.71),(24.2,-1.1,-.68,.49)],1,1.48)
# Loose cabling / dropped stitches. Tips curve away from the green fabric.
def loose(knots,col,r,split=True):
    line=[(x,h,d,k) for x,h,d,k in knots]
    path(line,col,r*.89,st=2,n=6,fitted=False)
    if split:
        for side in [-1,1]:
            curl=[]
            for j,(x,h,d,k) in enumerate(line):
                t=j/(len(line)-1);f=t**3;g=sin(j*1.78+side)
                curl.append((x+side*f*1.23,h+side*(.53*g+1.64*f),d+.58+.57*cos(j*1.69)+side*.64*f,.15 if j==len(line)-1 else .76+.2*cos(t)))
            path(curl,(col+2)%4 if side==-1 else col,r*(.37 if side==-1 else .275),st=2,n=4,fitted=False)
        for side in [-1,1]:
            wisp=[]
            for j,(x,h,d,k) in enumerate(line):
                t=j/(len(line)-1)
                wisp.append((x+side*(.45*sin(j*1.75)+t*t*1.62),h+side*(1.16*sin(j*1.21)+t*t*1.77),d+.72+sin(j*2.49+side)*.53,.18 if j==len(line)-1 else 1))
            path(wisp,col+2,.126 if side==-1 else .088,st=2,n=3,fitted=False)
loose([(-15.5,7.2,4,.82),(-13.7,7.9,6.1,1),(-10,9.42,8.1,1.03),(-8.1,12.6,8.95,.98),(-8.33,15.2,8.1,.63),(-10.4,16,8.5,.21)],0,.81)
loose([(-10.4,14.2,5.6,.82),(-8.2,12.5,8.6,.99),(-4.7,10.63,9.6,1),(-1,11.34,8.33,.95),(2.5,12.78,7.82,.66),(4.1,14.1,8.7,.14)],0,.76)
loose([(9.8,11.3,2.28,.77),(12.6,10.2,5.33,1),(15.8,11.5,5.3,.93),(16.86,14.28,6.1,.76),(16.1,16.64,5.3,.2)],1,.9)
loose([(-18.4,6.5,4.1,.73),(-18,4.5,6.8,1),(-18.73,1.8,6.86,1.03),(-21.82,-.54,6.98,.87),(-23.6,-3.8,7.24,.81),(-27.32,-5.74,6,.21)],0,.85)
loose([(-16.2,-8.5,6,.62),(-18.2,-6.24,7.8,.92),(-21.76,-5.58,7,1),(-24.5,-3.38,7.51,.61),(-24.9,.3,6.87,.15)],1,.73,False)
loose([(-8,-14.4,13.1,.73),(-6.5,-12.7,14.3,.92),(-6.6,-10.85,13.5,1),(-8.4,-9.3,10.75,.74),(-10.8,-8.84,8.7,.22)],0,.8)
loose([(10,-11.54,7.3,.64),(11.65,-9.35,8.2,1.06),(15.3,-8.76,7.22,.98),(18.3,-6.7,6.11,1),(19.5,-4.1,4.37,.24)],0,.9)
loose([(19.9,-3.86,1.27,.85),(20.12,-.8,3.7,.91),(22.8,1.5,4.09,.92),(25.7,2.3,3.3,.89),(29.1,.44,2.6,.78),(31.87,.74,2.86,.21)],0,.89)
loose([(21.3,6.5,-4.6,.66),(22.2,5.3,-1.3,.9),(22.7,3,2.2,.84),(24.8,.62,2.91,.63),(27.3,.9,3.45,.11)],1,.67,False)
# Knitted loops pulling back into the two raised banks.
for s,points in [(1,[-15.4,-11.5,-6.4,-2.6,1.6,6.3,10.6]),(-1,[-14,-10.9,-7.3,-2.8,1.5,5.3,9.6,14.4])]:
    for j,x in enumerate(points):
        h=s*(10.7-.012*x*x+.62*sin(3.4*x))
        path([(x-1.8,h+5.9*s,-.76,.69),(x-1.19,h+3.22*s,.32,.91),(x-.8,h+1.28*s,1.32,.96),(x+.28,h+.72*s,1.79,.96),(x+1.42,h+1.7*s,.68,.96),(x+1.22,h+4.21*s,-.6,.72)],1 if j%3 else 3,.56,st=1,n=5)
bm.normal_update();bm.verts.index_update();bm.to_mesh(me);bm.free();me.update()
compose(sc,o,11);sc.cycles.samples=10
report=export(sc,o,src,out)
report.update(old_stitches_removed=True,loose_yarns=9,knit_loops=15,reference=str(next(ROOT.glob('11_*.png'))))
save(sc,o,out)
compose(sc,o,11,'face');sc.camera.data.ortho_scale=.072
render(sc,out/'face.png',1100)
compose(sc,o,11,'face',32);sc.camera.data.ortho_scale=.079
render(sc,out/'side.png',904)
compose(sc,o,11);render(sc,out/'hero.png',1000)
compose(sc,o,11,'face');sc.camera.data.ortho_scale=.072;sc.frame_set(CUES[11][0][0])
render(sc,out/'blink.png',756)
report['roundtrip']=readback(out);doc(out/'validation.json',report)
print('OK KNIT')
