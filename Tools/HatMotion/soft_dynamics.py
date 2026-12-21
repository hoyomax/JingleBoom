"""Material response, layered over the recorded performances in the cuff frame."""
import json
from pathlib import Path
import numpy as np
from model import N,DT,affine,Hat,load_trace,ROOT
from drive import spring,smooth,vector_rotation
from export_v3 import Writer
from geometry import components

SOURCE=ROOT/'output/HatMotionV3'
SOFT=SOURCE/'soft'
NAMES=['树尖垂下来，顶星慢半拍','雪人缩成一团，再慢慢挺起','鹿脸软弹，鹿角跟着点头',
       '姜饼弯腰，糖果手晚一步','糖杖轻弯，小糖人荡起来','冰壳托住，绒球在里面弹跳',
       '毛呢塌下，两只铃铛晃开','簧圈弯曲，丝带结跟着颤动','果皮不动，小虫蜷身再探头',
       '球身轻滚，金环回摆','袜筒折弯，袜尖甩出去再卷回','两腿轮流发力，靴子慢半拍']


def rig_path(i):
    return SOFT/'rig'/f'{i:02d}.glb'


def rig(i,path,dest=None):
    """Redistribute weights on authoring copies. Preserve UVs, mat IDs, eye keys and the twelve bind frames."""
    m=Hat(i,path)
    y=m.pos[:,1]
    w=m.w.copy()
    eye=m.mat=='MAT_PorcelainEyes'
    blend=lambda a,b:smooth((y-a)/(b-a))
    def replace(mask,j,u):
        w[mask]=0
        w[mask,0]=1-u[mask]
        w[mask,j]=u[mask]
    if i==3:
        # pom_pom is unused on the reindeer. It can carry the soft upper head.
        assert not w[:,11].any()
        u=blend(.037,.130)
        u[eye]=.875
        u[m.ruby]=.19
        replace(w[:,5:11].sum(1)<1.e-5,11,u)
    if i==4:
        # Carry the icing, eyeballs, mouth, and body together. Dedicated candy bones stay rigid.
        u=blend(.028,.178)
        u[eye]=.61
        replace(w[:,6:].sum(1)<1.e-5,5,u)
    if i==6:
        # Only the soft knitted insert, never the outer crystal, dial or meniscus.
        mask=np.char.startswith(m.mat,'M_06_FrozenBeanie')
        mask|=np.isin(m.mat,['MAT_Boucle','MAT_CurlyTips'])
        replace(mask,5,blend(.070,.20))
    if i==7:
        # Let the cap tip fold over the band, avoiding the sewn front attachment.
        main=np.unique(m.f[components(m)[0]])
        u=blend(.028,.117)*(1-.65*smooth((m.pos[:,2]-.035)/.073))
        v=blend(.097,.173)
        w[main]=0
        w[main,0]=1-u[main]
        w[main,5]=u[main]*(1-v[main])
        w[main,6]=u[main]*v[main]
    a=Writer(path)
    slot=np.argsort(m.order)
    start=0
    for node in a.g['nodes']:
        if 'mesh' not in node:continue
        for p in a.g['meshes'][node['mesh']]['primitives']:
            attr=p['attributes']
            n=len(a.read(attr['POSITION']))
            x=w[start:start+n]
            if not np.array_equal(x,m.w[start:start+n]):
                jj=np.argsort(-x,axis=1)[:,:4]
                ww=np.take_along_axis(x,jj,1)
                assert np.allclose(ww.sum(1),1.)
                j=slot[jj]
                j[ww==0]=0
                attr['JOINTS_0']=a.add(j.astype('u1'),where=34962)
                attr['WEIGHTS_0']=a.add(ww.astype('f'),where=34962)
            start+=n
    assert start==len(w)
    dst=rig_path(i) if dest is None else dest
    dst.parent.mkdir(parents=True,exist_ok=True)
    a.save(dst)
    new=Hat(i,dst)
    assert new.blink==m.blink and np.allclose(w,new.w,atol=2.e-6) and np.array_equal(m.pos,new.pos)


def physics(m,h,z):
    """Two underdamped stages delay the tip. Energy comes from the moving attachment, gravity and contact."""
    i=m.i
    world=z['world'].astype(float)
    R=world[:,:3,:3]/np.linalg.norm(world[:,:3,0],axis=1)[:,None,None]
    anchor=world[:,:3,3]+.16*R[:,:,1]
    a=np.gradient(np.gradient(anchor,DT,axis=0),DT,axis=0)
    force=-np.einsum('fji,fj->fi',R,a+[0,9.81,0])+[0,9.81,0]
    f=np.arange(N)
    time=f*DT
    grip,release,seat=[int(np.flatnonzero(h[:,16]==k)[0]) for k in (1,2,3)]
    rise=lambda start,duration:smooth((time-start)/duration)
    t=grip*DT
    land=seat*DT
    # Lift straightens the fold briefly. The catch and the seat propagate up the fabric.
    on=rise(t,.092)
    settle=1-rise(5.69,.299)
    active=on*settle
    grab=rise(t,.095)*(1-rise(t+.18,.255))
    held=rise(t,.19)*(1-rise(release*DT,.205))
    squeeze=rise(land-.035,.112)*(1-rise(land+.09,.127))
    def damp(start,hz,decay=4.45):
        u=np.maximum(0,time-start)
        return np.exp(-decay*u)*np.sin(2*np.pi*hz*u)*smooth(u/.04)
    rebound=damp(land+.103,2.7,4.5)
    yank=damp(t,2.86,3.9)
    wave=damp(release*DT,2.18,4.3)
    freq=[1.52,1.97,2.23,2.08,2.15,3.44,1.86,3.54,2.05,2.95,1.48,2.35][i-1]
    raw=np.tanh(force/[5.4,6.5,5.7])
    steer=spring(raw,freq,.33)
    follow=spring(steer,freq*1.23,.385)
    x,y,d=np.tanh(.8*steer+.36*follow).T
    delay=np.tanh(follow[:,0])
    sweep=np.tanh(1.02*x-.43*grab+.36*yank+.28*wave)
    lump=np.tanh(.58*y-1.1*squeeze+.72*rebound-.435*grab+.3*wave)
    pitch=np.tanh(.85*d+.45*grab-.24*wave+.34*squeeze)
    S=z['skin'][:,np.argsort(m.order)].astype(float)
    original=S.copy()
    root=S[:,0].copy()
    ir=np.linalg.inv(root)
    def vector(a,b,c):
        return np.stack(np.broadcast_arrays(a,b,c,time)[:3],axis=1)
    def turn(parts,pivot,rx=0.,ry=0.,rz=0.,dx=0.,dy=0.,dz=0.,envelope=active):
        rv=np.deg2rad(vector(rx,ry,rz))*envelope[:,None]
        shift=vector(dx,dy,dz)*(.001*envelope[:,None])
        T=affine(vector_rotation(rv),shift,np.asarray(pivot)*.001)
        A=root@T@ir
        for k in parts:
            S[:,k]=A@S[:,k]
    def weld(tip,part,site,n=15):
        # Keep a rigid accessory seated on its original, deforming attachment patch.
        pts=np.unique(m.f[components(m)[part]])
        sel=pts[np.linalg.norm(m.pos[pts]-np.array(site)*.001,axis=1).argsort()[:n]]
        v=np.c_[m.pos[sel],np.ones(n)]
        anchor=np.einsum('vjb,vj->jb',np.broadcast_to(v[:,None],(n,12,4)),m.w[sel])/n
        old=np.einsum('fjab,jb->fa',original[:,:,:3,:],anchor)
        q=np.einsum('fjab,jb->fa',S[:,:,:3,:],anchor)
        offset=np.linalg.solve(original[:,tip,:3,:3],(old-original[:,tip,:3,3])[:,:,None])[:,:,0]
        S[:,tip,:3,3]=q-np.einsum('fij,fj->fi',S[:,tip,:3,:3],offset)
    if i==1:
        # Soft taper. The lower tier and the three metal hooks remain seated.
        lean=.82*sweep+.21*delay+.17*held+.19*squeeze
        nod=.9*pitch+.2*held+.18*squeeze
        curl=.67*lump-.34*squeeze+.14*yank
        for j,u,v in [(5,0.,0.),(6,.015,.012),(7,.115,.105),(8,.54,.46),
                      (9,.89,.86),(10,1.,1.),(11,1.03,1.)]:
            turn([j],[7,112 if j<=7 else 159,8],rx=22*u*nod,ry=-8*u*delay,rz=-35*u*lean,
                 dx=5*v*sweep,dy=v*(23*curl-6*abs(lean)),dz=5*v*nod)
        turn([11],[48,246,0],rx=6*wave+6*rebound,rz=10*(x-delay)+4*yank)
        weld(11,0,[48,252,-5])
    elif i==2:
        # A heavy puddle with a yielding neck. Keep the belly on the top hat.
        turn(range(6,12),[0,178,0],dy=-1.5)
        for j,k in [(7,.12),(8,.53),(9,.86),(10,1.),(11,1.)]:
            turn([j],[0,187,37],rx=k*(10*pitch+4*held),rz=-k*(14*sweep+4*delay),
                 dy=k*(14*lump-6*grab),dx=4*k*delay)
    elif i==3:
        turn(range(5,12),[0,92,0],rx=6*pitch,rz=-7.2*sweep,dx=5*sweep,dy=10*lump,dz=3*pitch)
        for j,k in [(5,-1),(8,1)]:
            turn([j,j+1,j+2],[k*54,160,-5],rx=3*(pitch+rebound),rz=k*2.6*lump)
    elif i==4:
        turn(range(5,12),[0,94,0],rx=10*pitch,ry=6*delay,rz=-13*sweep,dy=13*lump)
        for j,k in [(6,-1),(7,1)]:
            turn([j],[k*92,101,9],rx=8*(pitch-wave),rz=k*12*(delay-x))
    elif i==5:
        for j,k in [(5,.04),(6,.15),(7,.38),(8,.67),(9,.88),(10,.96),(11,.96)]:
            turn([j],[4,119,0],rx=9*k*pitch,rz=-12*k*sweep,dy=6*k*lump)
        turn([11],[95,209,-5],rx=10*(x-delay),rz=9*wave-6*rebound)
    elif i==6:
        # The frozen exterior is a rigid barrier. Soften the knitted insert only.
        turn([5],[0,133,0],rx=3*pitch,rz=-4*sweep,dy=4.5*lump-2.1*squeeze)
    elif i==7:
        turn([5],[0,82,0],rx=6*pitch,rz=-8*sweep,dy=8*lump)
        turn([6],[0,95,0],rx=16*pitch,rz=-19*sweep-7*delay,dy=17*lump)
        for j,k in [(8,-1),(10,1)]:
            turn([j,j+1],[33*k,98,127],rx=6*pitch,rz=5*(delay-x)+3*k*wave)
    elif i==8:
        # Keep the tested, curved spring. Flutter the tied ends about the knot.
        turn([11],[-25,263,2],rx=3.8*(pitch+rebound),rz=-4.5*(x-delay)+3*wave)
    elif i==9:
        for j,k in [(9,.25),(10,.82),(11,1.)]:
            turn([j],[61,165,62],rx=11*k*pitch,rz=-17*k*sweep,dy=10*k*lump)
        turn([11],[73,201,62],ry=14*(delay-x),rz=-12*(delay-x))
    elif i==10:
        turn([11],[0,248,0],rx=14*pitch+8*rebound,ry=19*wave+10*delay,rz=-18*sweep)
    elif i==11:
        # Stocking heel takes the load first. The toe overshoots with a second, slower mode.
        for j,k in [(5,.06),(6,.31),(7,.62),(8,.94),(9,1.),(10,1.),(11,1.)]:
            turn([j],[-28,90,10],rx=17*k*pitch,rz=-21*k*sweep,dy=20*k*lump)
        turn([9,10,11],[35,183,22],rx=8*pitch,ry=-13*delay,rz=-16*(delay-x)+8*wave,dy=8*lump)
    elif i==12:
        for j,k in [(5,-1),(8,1)]:
            turn([j+1,j+2],[k*67,243,4],rx=6*pitch+4*wave,rz=-6*sweep,dy=5*lump)
            turn([j+2],[k*85,291,9],rx=k*9*(delay-x),rz=-k*7*rebound)
    return S[:,m.order].astype('f')
