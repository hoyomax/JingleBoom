"""V3 secondary motion. The lower cuff and all authored bone lengths remain explicit."""
import numpy as np
import json
from model import OUT, Hat, N, DT, affine, head
from drive import vector_rotation,spring,smooth,FIT
from export_v3 import DEST,TREE,sock_path
from stage import project,camera,TITLES

KICKS=[(.56,-1),(.83,1),(1.07,-1),(1.45,1),(1.69,-1),(2.06,1),(2.35,-1),
       (2.57,1),(2.82,-1),(3.12,1),(3.68,-1),(3.90,1),(4.10,-1),(4.30,1),
       (4.89,1),(5.08,-1),(5.28,1),(5.54,-1)]
REACT=['捏起时顶星一惊，挂球随后荡开','捏起时缩肩，落头后打寒战','捏起时竖角，落头后吸鼻子',
       '捏起时举手，左右挥动糖果','捏起时糖果人向后荡，回头张望','戴上后，红色液柱升到 36 °C',
       '捏起时双铃弹开，随后一唱一和','软弹簧伸缩，盒盖来回摇摆','受惊缩回，探出果皮四处张望',
       '捏起时金环摇晃，圆球侧耳听','捏起时袜尖卷起，再害羞地舒展','捏起就蹬腿，卡住后再使劲']


def world_with_grip(h,m,S,grip):
    held,flight,worn=[np.flatnonzero(h[:,16]==s)[0] for s in (1,2,3)]
    f=np.arange(N)
    from drive import trajectory
    p,R=trajectory(h)
    seat=smooth((f-flight)/(worn-flight))
    fit=np.array(FIT[m.i-1])
    scale=h[:,26]*(1+seat*(fit[3]-1))
    A=R*scale[:,None,None]
    pinch=np.einsum('fjab,j,b->fa',S[:,:,:3],m.w[grip],np.r_[m.pos[grip],1.])
    correction=h[:,8:11]-p-np.einsum('fij,fj->fi',A,pinch)
    correction[:held]=correction[held]
    correction[flight:]=correction[flight-1]
    correction*=(1-smooth((f-flight+1)/24))[:,None]
    p+=correction+(R@(fit[:3]*.001))*seat[:,None]
    return affine(A,p).astype('f')


def general_pose(i,h):
    meta=json.loads((OUT/'sources.json').read_text(encoding='utf8'))['hats'][i-1]
    z=np.load(OUT/'poses.npz')
    path=TREE/'01_xmas_tree.glb' if i==1 else sock_path() if i==11 else None
    m=Hat(i,path)
    original=Hat(i) if path else m
    assert np.array_equal(original.parent,m.parent)
    S=z['skin'][i-1][:,np.argsort(original.order)].astype(float)
    nose=z['nose'][i-1].copy()
    t=h[:,0]
    grab=t[np.flatnonzero(h[:,16]==1)[0]]
    def window(a,b,c,d):
        return smooth((t-a)/(b-a))*(1-smooth((t-c)/(d-c)))
    def ring(start,frequency=2.75,decay=4.5):
        u=np.maximum(0.,t-start)
        return np.sin(2*np.pi*u*frequency)*np.exp(-u*decay)*smooth(u/.048)
    def v3(x,y,z):
        return np.stack(np.broadcast_arrays(x,y,z,t)[:3],1)
    def add(j,x=0.,y=0.,z=0.,up=0.,side=0.,pivot=None):
        point=m.pivot[j] if pivot is None else np.array(pivot)
        d=affine(vector_rotation(np.deg2rad(v3(x,y,z))),v3(side,up,0.)/1000,point)
        branch=S[:,j]@d@np.linalg.inv(S[:,j])
        for child in range(j,12):
            p=child
            while p>j:
                p=m.parent[p]
            if p==j:
                S[:,child]=branch@S[:,child]
    # Phase is measured from first physical capture, never from proximity.
    grab_wave=ring(grab,2.8,3.65)
    rebound=ring(grab+.09,3.65,4.45)
    close=window(grab,grab+.095,grab+.126,grab+.34)
    # Elastic secondary response follows local acceleration of a point above the brim.
    w=z['world'][i-1]
    R=w[:,:3,:3]/np.linalg.norm(w[:,:3,0],axis=1)[:,None,None]
    acc=np.gradient(np.gradient(w[:,:3,3]+.145*R[:,:,1],DT,axis=0),DT,axis=0)
    force=-np.einsum('fji,fj->fi',R,acc)
    sway=spring(np.tanh(force/6.),2.27,.30)
    bend=sway[:,0]
    bounce=sway[:,1]+.46*rebound
    nod=sway[:,2]
    # Roll the crown over a stable, fitted origin. Spread extra travel through the
    # authored branches so faces, eyelids, and embellishments retain their own rig.
    soft=[.63,.36,.68,.87,.47,.12,.56,.1,.43,.47,.89,.30][i-1]
    add(0,x=soft*(2.7*nod-1.8*grab_wave),z=soft*(-2.6*bend+2.8*grab_wave),
        up=soft*(1.5*bounce-.85*close))
    for j in (1,2,3,4):
        add(j,up=soft*.85*rebound)
    if i==1:
        for j in (5,6,7):
            add(j,x=1.25*nod,z=-1.15*bend+1.1*grab_wave,up=1.65*bounce)
        add(11,x=15*grab_wave,y=-13*rebound,z=11*rebound,pivot=[.036,.259,.016],up=-5.9)
    elif i==2:
        add(6,up=-4.8)
        for j in (7,8):
            add(j,x=3.8*grab_wave+2.2*nod,z=-2.3*bend,up=3.1*bounce-3.8*close-1.2)
    elif i==3:
        add(10,up=4.4)
        for j,k in [(5,-1),(8,1)]:
            add(j,x=5*rebound,z=k*5.5*grab_wave,pivot=[k*.053,.15,-.005])
            add(j+2,x=15*rebound,z=-k*4*grab_wave,pivot=[k*.163,.210,.002])
    elif i==4:
        add(5,x=3.1*nod,z=-2.8*bend,up=6.6*bounce)
        for j,k in [(6,-1),(7,1)]:
            add(j,x=13*rebound,z=k*20*grab_wave,pivot=[k*.091,.102,.009])
    elif i==5:
        for j in (5,6):
            add(j,x=1.7*nod,z=-1.6*bend,up=2.2*bounce)
        add(11,x=18*grab_wave,y=11*rebound,pivot=[.094,.206,-.007])
    elif i==7:
        add(7,x=2.6*nod,z=-2.7*bend,up=2.3*bounce)
        for j,k in [(8,-1),(10,1)]:
            add(j,x=-19*grab_wave,z=k*9*close)
            add(j+1,x=11*rebound,z=-k*9*rebound)
    elif i==9:
        add(6,x=3.6*nod,z=-3.7*bend)
        add(9,x=6*grab_wave,z=4*rebound)
    elif i==10:
        add(0,y=-9*grab_wave,z=-1.25*bend)
        add(11,x=22*grab_wave,y=30*rebound,z=8*nod)
    elif i==11:
        for j in (5,6,7):
            add(j,x=1.5*nod,z=-1.9*bend,up=2.7*bounce)
        add(9,x=13*rebound,z=11*grab_wave)
    elif i==12:
        # The hips are caught. Overlap knee and boot motion and let them jam twice.
        jam=window(3.24,3.43,3.60,3.75)+window(4.44,4.58,4.80,5.00)
        for j,k in [(5,-1),(8,1)]:
            times=[u for u,side in KICKS if side==k]
            drive=sum(window(u-.085,u+.047,u+.078,u+.244) for u in times)
            delay=sum(window(u-.032,u+.097,u+.129,u+.283) for u in times)
            snap=sum(ring(u+.06,4.6,10.8) for u in times)
            add(j,x=k*(7*drive+3*jam),z=k*(-5*drive+3*jam),up=2.7*drive-3.9*jam)
            add(j+1,x=k*(19*drive-12*delay)+10*jam,z=k*(16*drive-8*jam+8*snap))
            add(j+2,x=-22*delay+11*snap,z=-k*(16*delay+10*snap))
    from pack_v3 import vertex
    grip=vertex(m)
    world=world_with_grip(h,m,S,grip)
    TITLES[i-1]=(TITLES[i-1][0],REACT[i-1])
    return m,m.globals_to_skin(S@m.bind),world,nose


def snow(m,suit,h):
    # Centroid of the snowy lip, separate from the kicking legs.
    sel=(m.pos[:,1]>.172)&(m.w[:,0]>.7)
    center=(m.pos[sel].min(0)+m.pos[sel].max(0))/2
    center[2]=.016
    ids=np.flatnonzero(sel)
    colors=np.linalg.norm(m.pos[ids]-center,axis=1)
    ids=ids[colors.argsort()[:30]]
    offset=suit.local[:,ids].mean(1)-m.pos[ids].mean(0)
    px=np.array([project((suit.world[j]@np.r_[center+offset[j],1])[:3],camera(h[j,0],12)[1])
                 for j in range(0,N,3)],'f')
    np.save(DEST/'chimney.npy',px)
    events=[round((t+.048)*30) for t,k in KICKS]
    (DEST/'kicks.json').write_text(json.dumps(events),encoding='utf8')
    print('kicks',events,'outlet',center,flush=True)
