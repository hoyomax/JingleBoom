from pathlib import Path
import sys
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from atelier_survey import *
shots={
1:((0,-70,32),(0,-1,.11),235),
2:((-18,-98,57),(-.48,-1,.14),188),
3:((-125,-8,222),(-.28,-1,.07),207),
4:((-135,-25,119),(-.16,-1,.105),151),
5:((-16,-111,64),(-.13,-1,.12),171),
6:((-25,-104,36),(-.32,-1,.065),187),
7:((0,-100,76),(.25,-1,.12),178),
8:((-21,0,243),(.30,-1,.32),278),
9:((-35,-27,241),(-.34,-1,.13),147),
10:((0,0,214),(-.2,-1,.22),166),
12:((0,-15,245),(-.22,-1,.15),302)}
def view(sc,ob,i,which):
    if which=='detail':camera(sc,*shots[i])
    elif which=='rear':compose(sc,ob,i,'hero',151)
    elif which=='face' and i==12:camera(sc,(0,-70,94),(.58,-1,.13),248)
    elif which=='face' and i==5:camera(sc,(101,0,160),(0,-1,.135),106)
    elif which=='face' and i==1:camera(sc,(80,-6,288),(0,-1,.095),143)
    elif which=='face' and i==9:camera(sc,(-29,-88,96),(-.28,-1,.1),161)
    elif which=='face' and i==10:camera(sc,(-30,-89,109),(-.29,-1,.11),213)
    else:
        compose(sc,ob,i,which)
        if which=='face':sc.camera.data.ortho_scale*=1.28
    sc.cycles.transparent_max_bounces=28
def shoot(sc,o,i,folder,old=False,fast=False):
    folder.mkdir(exist_ok=True,parents=True)
    for which in (['hero','face','detail'] if old or fast else ['hero','face','detail','rear']):
        view(sc,o,i,which)
        sc.cycles.samples=5 if old or fast else 11
        w=640 if fast else (1080 if which=='hero' else 832)
        render(sc,folder/(which+'.png'),w)
    print('SHOT',i,flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[sys.argv.index('--')+1:]):
        sc,o,p=open7(i)
        me=o.data;me.calc_loop_triangles();ts=[t for t in me.loop_triangles if not t.material_index]
        pos=np.asarray([v.co for v in me.vertices],'f')*1000
        xyz=here(i,pos).astype('f') if i!=12 else pos
        tri=np.asarray([t.vertices for t in ts]); uv=np.asarray([v.uv for v in me.uv_layers.active.data],'f')[np.asarray([t.loops for t in ts])]
        uv[:,:,1]=1-uv[:,:,1]
        np.savez(Q/f'geo{i}.npz',uv=uv,xyz=xyz[tri],pos=pos[tri],ids=np.load(Q/f'groups{i}.npy')[tri[:,0]])
        if 'dump' not in sys.argv:shoot(sc,o,i,OUT7/p.stem/'before',True)
