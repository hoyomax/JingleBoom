"""V3 read-only rig analysis. All generated files stay in HatMotionV3."""
import numpy as np
import json
import sys
from pack_v3 import model,vertex,DEST,sha
from model import load_trace,N
from geometry import components
from qa import metrics
from contact import intersects
from acting_v3 import REACT
from drive import native


def audit(i,h):
    m=model(i)
    z=np.load(DEST/f'pose{i:02}.npz')
    grip=vertex(m)
    pose=z['skin'],z['world'],z['nose']
    cs=components(m)
    before=metrics(m,h,cs,native(h,m),grip,False)
    from gaze_v3 import attach
    attach(m,z['world'],h)
    stats=metrics(m,h,cs,pose,grip,True)
    if i==6:
        # The old witness indices refer to the single ice shell. The new asset
        # has a physically separate bulb, rim and double wall, checked separately.
        stats['joins']={}
        before['joins']={}
    confirmed={}
    local=m.deform(pose[0],pose[2])
    if i==6:
        from model import head
        from geometry import point_distance_sq
        worn=h[:,16]==3
        H=(np.linalg.inv(head(h))@pose[1])[worn]
        p=local[worn]@H[:,:3,:3].transpose(0,2,1)+H[:,None,:3,3]
        lowest=p[:,:,1].min(0)
        faces=m.f[lowest[m.f].min(1)<-.03]
        if len(faces):
            norm=(p[:,faces]-[0,-.062,0])/[.084,.115,.095]
            distance=float(np.sqrt(point_distance_sq(np.zeros(3),norm).min()))
            stats['lower_trim']=dict(unit_ellipsoid_distance=distance,
                                     min_clearance_bound_mm=(distance-1)*84.,
                                     lowest_body_mm=float(1000*lowest[m.mat==m.mat[0]].min()),
                                     materials=np.unique(m.mat[lowest<-.03]).tolist())
            print('06 overhang',stats['lower_trim'],flush=True)
            assert distance>1
    edges={1:[('star',1,0),('arm_left',10,0),('arm_right',11,0)],2:[('snowman',1,0)],
           3:[('nose',3,0),('sock_left',4,1),('sock_right',5,2)],
           9:[('worm',1,0)],12:[('hips',1,0)]}
    for label,a,b in edges.get(i,[]):
        f,g=m.f[cs[a]],m.f[cs[b]]
        missed=[int(k) for k,v in enumerate(local) if not intersects(v,f,g)]
        confirmed[label]=dict(no_contact=missed,rest_contact=intersects(m.pos,f,g))
    print(i,stats['peak_cuff_mm'],stats['grip_peak_mm'],len(stats['face']),stats['exposed_frames'],
          {k:len(v['crossings']) for k,v in stats['pairs'].items()},
          {k:len(v['no_contact']) for k,v in confirmed.items()},flush=True)
    row=dict(id=i,blink=m.blink,source=m.sha,clip=sha(DEST/f'{i:02}.mp4'),before=before,
             adjusted=stats,confirmed=confirmed,reaction=REACT[i-1])
    (DEST/f'audit{i:02}.json').write_text(json.dumps(row,ensure_ascii=False,indent=2),encoding='utf8')


if __name__=='__main__':
    hats=[int(x) for x in sys.argv[1:]] or range(1,13)
    trace=load_trace()
    for i in hats:
        audit(i,trace[i-1])
