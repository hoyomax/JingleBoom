"""Bake a real Bullet simulation in basket space. Blender background only, no external blend."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion,Euler
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/HatMotion'))
from model import read_glb
app=root/'app/src/main/assets/opening'
out=root/'output/GiftPile'
fit=json.loads((app.parent/'winter/catalogue.json').read_text())
K=np.array(json.loads((app/'docks.json').read_text()))[:,3]
size=np.r_[[v['fit'][3] for v in fit['hats']],np.array([1.31,1.34,1.37,1.34,1.32,1.36])]/K
drop=json.loads((app/'drop.json').read_text())
seed=int(sys.argv[-1]) if sys.argv[-1].isdigit() else 7
rng=np.random.default_rng(seed)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=30
s.gravity=(0,-9.81,0)
start=134
s.frame_end=start+96
s.frame_start=1
s.frame_set(1)
bpy.ops.rigidbody.world_add()
world=s.rigidbody_world
world.point_cache.frame_start=1
world.point_cache.frame_end=s.frame_end
world.substeps_per_frame=12
world.solver_iterations=32
world.use_split_impulse=True

def mesh(name,v,f,kind,shape):
    me=bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(),[],f.tolist())
    me.update()
    o=bpy.data.objects.new(name,me)
    s.collection.objects.link(o)
    bpy.context.view_layer.objects.active=o
    o.select_set(True)
    bpy.ops.rigidbody.object_add(type=kind)
    o.select_set(False)
    r=o.rigid_body
    r.collision_shape=shape
    r.use_margin=True
    r.collision_margin=.0007 if kind=='ACTIVE' else .0003
    return o
def box(name,dims):
    v=np.array([[-1,-1,-1],[1,-1,-1],[1,-1,1],[-1,-1,1],[-1,1,-1],[1,1,-1],[1,1,1],[-1,1,1]])*.5*dims
    f=np.array([[0,1,2,3],[4,7,6,5],[0,4,5,1],[3,2,6,7],[0,3,7,4],[1,5,6,2]])
    obj=mesh(name,v,f,'PASSIVE','BOX')
    obj.rigid_body.kinematic=True
    obj.rigid_body.friction=.76
    obj.rigid_body.restitution=.14
    return obj
# Reference plane y=0 is the physical red support. Translate whole simulated container
# to the measured height at export. A compliant liner filters the high-acceleration root.
def drive(j):
    if j<0:return np.array([0,.215,0])
    b=drop['body'][j]
    t=j/17.
    y=.215*(1-t*t) if j<=17 else b[1]*.115
    x=.019*min(1,t*t) + (b[0]-.092764)*.47*(j>17)
    z=.017*min(1,t*t) + (b[2]+.059786)*.48*(j>17)
    return np.array([x,y,z])
passives=[]
floor=box('Velvet_base',[1.25,.04,1.25])
passives.append((floor,[0,-.02,0]))
for i in range(28):
    a=2*np.pi*i/28
    wall=box('Wall%d'%i,[.093,1.25,.054])
    wall.rotation_euler=(0,a,0)
    passives.append((wall,[.348*np.sin(a),.60,.348*np.cos(a)]))
# A rigid lid is brought down onto the loaded contents, then removed with its actual opening.
lid=box('Ceiling',[1.18,.035,1.18])
lid.rigid_body.friction=.4
passives.append((lid,[0,.0175,0]))
H=.95
for obj,p in passives:
    for j in [-start+1,-42,-21,-1]+list(range(96)):
        v=drive(j)+p
        if obj==lid:
            v[1]+=3.25 if j<=-42 else (H if j<=17 else H+min(2.,.19*(j-17)))
        obj.location=v
        obj.keyframe_insert(data_path='location',frame=j+start)
s.frame_set(1)
mass=[.19,.27,.24,.185,.215,.39,.13,.27,.23,.18,.14,.29,.09,.11,.07,.125,.095,.10]
soft=[.92,.46,.79,.72,.57,.03,1.,.35,.58,.30,.98,.51,.45,.25,.72,.15,.5,.63]
# Drop, not final transforms. Stagger the layers with no imposed resting positions.
bottom=[11,5,1,9,4,6]
middle=[7,10,3,8]
top=[2,0]
initial={}
order=bottom+middle
for layer in range(3):
    for j in range(3):
        a=6.283185*j/3+.11+layer*.97
        initial[order[layer*3+j]]=(.153*np.sin(a),.215+layer*.395,.153*np.cos(a))
initial[8]=(-.04,1.41,.026)
for i in range(6):
    a=6.283185*i/6+.18
    initial[12+i]=(.211*np.sin(a),1.69+.066*(i%2),.211*np.cos(a))
initial[2]=(-.096,2.02,-.024)
initial[0]=(.125,2.405,-.08)
items=[]
for i in range(18):
    g,r,_=read_glb(app/f'mini/{i}.glb')
    ps=[];fs=[];count=0
    for prim in g['meshes'][0]['primitives']:
        v=r(prim['attributes']['POSITION'])*size[i]
        ps.append(v)
        fs.append(r(prim['indices']).astype(int).reshape(-1,3)+count)
        count+=len(v)
    v=np.vstack(ps)
    o=mesh('Item_%02d'%i,v,np.vstack(fs),'ACTIVE','CONVEX_HULL')
    o.location=drive(-1)+initial[i]+rng.uniform(-.007,.007,3)
    ang=rng.uniform([-.86,-.77,-.63],[.18,.77,.63])
    if i in top:ang=np.array([-.60,rng.uniform(-.36,.36),rng.uniform(-.32,.32)])
    o.rotation_euler=ang
    r=o.rigid_body
    r.mass=mass[i]
    r.friction=.50+.32*soft[i]
    r.restitution=.37-.19*soft[i]
    r.linear_damping=.18+.24*soft[i]
    r.angular_damping=.46+.39*soft[i]
    r.use_deactivation=False
    items.append(o)
s.frame_set(1)
bpy.context.view_layer.update()
tr=[]
for f in range(1,start+96):
    s.frame_set(f)
    bpy.context.view_layer.update()
    if f>=start:
        poses=[]
        for i,o in enumerate(items):
            m=o.matrix_world
            q=m.to_quaternion().normalized()
            poses.append([*(np.array(m.translation)-drive(f-start)),q.x,q.y,q.z,q.w])
        tr.append(poses)
    if f in [1,50,90,start,start+17,start+22,start+95]:
        print(f,'positions',np.round([o.matrix_world.translation.y-drive(f-start)[1] for o in items],2),flush=True)
np.savez(out/f'raw{seed+300}.npz',poses=tr,sizes=size,soft=soft,masses=mass,seed=seed)

