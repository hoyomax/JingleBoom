"""A separate, reproducible pass, preserving the previous accepted V3 bank."""
import sys
sys.dont_write_bytecode=True
import json
import shutil
import numpy as np
import export_v3
from soft_dynamics import SOURCE,SOFT,NAMES,physics,rig,rig_path
export_v3.DEST=SOFT
from export_v3 import DEST,BOX,ZERO,sha
from pack_v3 import model,vertex,bank,assemble,atomic
from record_v3 import V3Studio,render
from model import N,DT,Hat,load_trace,OUT,source
from acting_v3 import world_with_grip
from gaze_v3 import generate
from stage import TITLES
from qa_v3 import audit
from delivery_v3 import report


def setup():
    DEST.mkdir(exist_ok=True)
    for name in (BOX,ZERO,'runtime.json','fear.npy','close08.mp4','close06.mp4','tap08.json','tap06.json',
                 'temperature_close.npy','grip_test.mp4','grip_test.json','live_grips.f32'):
        if (SOURCE/name).exists():
            shutil.copyfile(SOURCE/name,DEST/name)
    for i in (3,4,6,7):
        path=SOURCE/ZERO if i==6 else source(i)
        rig(i,path)
    generate()


def pose(i,h):
    m=model(i)
    z=np.load(SOURCE/f'pose{i:02}.npz')
    skin=physics(m,h,z)
    world=world_with_grip(h,m,skin[:,np.argsort(m.order)],vertex(m))
    nose=z['nose']
    values=np.load(SOURCE/'temperature.npy')/36 if i==6 else None
    TITLES[i-1]=(TITLES[i-1][0],NAMES[i-1])
    return m,skin,world,nose,z['base'],z['fear'],values


def preview(i,h):
    m,skin,world,nose,base,fear,values=pose(i,h)
    return m,skin,world,nose,base,fear


def main():
    ids=[int(x) for x in sys.argv[1:] if x.isdigit()] or list(range(1,13))
    if '--setup' in sys.argv:
        setup()
    if '--check' in sys.argv:
        for i in ids:
            h=load_trace()[i-1]
            m,skin,w,n,base,fear=preview(i,h)
            # Preliminary numerical pass before spending time rendering.
            from geometry import components
            from contact import intersects
            from qa import pair_checks
            from tree_v3 import clearance
            v=m.deform(skin,n)
            cs=components(m)
            joins={1:[(1,0),(10,0),(11,0)],2:[(1,0)],3:[(1,0),(2,0),(3,0),(4,1),(5,2)],
                   4:[(4,0),(7,0)],8:[(1,3)],9:[(1,0)],12:[(1,0)]}
            collisions=pair_checks(m,cs,v)
            touch=[]
            for a,b in joins.get(i,[]):
                touch.append((a,b,sum(int(intersects(q,m.f[cs[a]],m.f[cs[b]])) for q in v)))
            old=np.load(SOURCE/f'pose{i:02}.npz')
            diff=m.deform(skin,n)-m.deform(old['skin'],n)
            distances=np.linalg.norm(diff,axis=-1)*1e3
            print(i,'travel',distances.max().round(1),'joined',touch,'cross',
                  {k:len(v['crossings']) for k,v in collisions.items()},flush=True)
    if '--proof' in sys.argv or '--render' in sys.argv:
        studio=V3Studio()
        studio.soft_motion=pose
        for i in ids:
            render(studio,i,False,'--proof' in sys.argv)
    if '--audit' in sys.argv:
        for i in ids:
            audit(i,load_trace()[i-1])
    if '--pack' in sys.argv:
        bank()
        assemble()
    if '--details' in sys.argv:
        from reaction_close import main as reactions
        from grip_v3 import main as grips
        reactions()
        grips()
    if '--report' in sys.argv:
        report()


if __name__=='__main__':
    main()
