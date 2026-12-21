"""Independent readback checks on the actual selected/mobile topology."""
from selected_video import *
from contact import intersects
from geometry import point_distance_sq
from qa import cap_checks
from pack_v3 import channels
from drive import FIT

JOINS={
 1:[('star',1,0)],
 2:[('snowman',1,0)],
 3:[('nose',3,0),('left_sock',4,1),('right_sock',5,2)],
 4:[('cane_grip',1,2),('arm',2,0)],
 8:[('coil_foot',2,0),('coil_top',2,3),('bow',1,3)],
 9:[('worm',1,0)],
 12:[('hips',1,0)]}
SEPARATE={3:[('sock_left_ear',4,0),('sock_right_ear',5,0)],4:[('cane_head',1,0)],
          7:[('bells',2,3),('hammers',8,9)],8:[('lid',3,0)],9:[('worm_stick',1,2)]}

def test(i):
    m,z,h,k,w=load(i)
    S=z['skin']
    local=m.deform(S,z['nose'])
    assert np.isfinite(local).all()
    held=h[:,16]==1
    worn=h[:,16]==3
    active=h[:,16]>=2
    q=w[:,:3,:3]@local[:,k,:,None]+w[:,:3,3,None]
    grip=np.linalg.norm(q[held,:,0]-h[held,8:11],axis=1)*1000
    rel=np.linalg.inv(head(h))@w
    fit=np.array(FIT[i-1])
    cuff=(rel@S[:,0]@np.r_[-fit[:3]*.001/fit[3],1.])[worn,:3]
    drift=np.linalg.norm(cuff,axis=1)*1000
    p=local@rel[:,:3,:3].transpose(0,2,1)+rel[:,None,:3,3]
    hits=[]
    for j in np.flatnonzero(active&(p[:,:,1].min(1)<=-.04)):
        t=p[j,m.f]
        t=t[(t[:,:,1].min(1)<=-.04)&(t[:,:,2].max(1)>=0)]
        if len(t) and np.any(point_distance_sq(np.zeros(3),(t-[0,-.062,0])/[.084,.115,.095])<1.):hits.append(int(j))
    # Use all meshes, including the two bound liners.
    open_frames,holes=cap_checks(p[worn],m.f)
    cs=components(m)
    joined={}
    crossing={}
    for name,a,b in JOINS.get(i,[])+SEPARATE.get(i,[]):
        x,y=m.f[cs[a]],m.f[cs[b]]
        joint=(name,a,b) in JOINS.get(i,[])
        seen=[j for j,v in enumerate(local) if intersects(v,x,y)!=joint]
        (joined if joint else crossing)[name]=seen
    if i==8:
        v=local@np.linalg.inv(S[:,0])[:,:3,:3].transpose(0,2,1)+np.linalg.inv(S[:,0])[:,None,:3,3]
        margin=float((v[:,np.unique(m.f[cs[3]]),1].min(1)-v[:,np.unique(m.f[cs[0]]),1].max(1)).min()*1000)
    else:margin=None
    _,err=channels(m,S)
    info=dict(hat=i,sha=m.sha,faces=len(m.f),grip_vertex=k,peak_grip_mm=float(grip.max()),peak_cuff_mm=float(drift.max()),
              face=hits,open_frames=int(open_frames),holes=int(holes),missed=joined,crossing=crossing,lid_gap_mm=margin,fk_error=err)
    atomic(OUT8/f'audit_{i}.json',json.dumps(info,indent=2).encode())
    print('checked',i,round(grip.max(),4),round(drift.max(),3),len(hits),open_frames,
          {s:len(x) for s,x in {**joined,**crossing}.items()},margin,flush=True)
    return info


if __name__=='__main__':
    for i in ([int(k) for k in sys.argv[1:]] or [4,2,8,3,1,5,6,7,9,10,11,12]):
        test(i)
