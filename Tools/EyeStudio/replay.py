"""Render the exported meshes after glTF import. Exact repeats of held poses share a render."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from survey import *
from studio import setup,compose,render
from expressions import CUES
args=sys.argv[sys.argv.index('--')+1:]
for i in [int(z) for z in args if z.isdigit()] or range(1,13):
    p=next(DEST.glob(f'{i:02d}_*/*.glb'))
    scratch=WORK/(p.stem+'_frames');scratch.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.render.fps=30
    bpy.ops.import_scene.gltf(filepath=str(p))
    ob=next(o for o in sc.objects if o.type=='MESH')
    rig=next(o for o in sc.objects if o.type=='ARMATURE')
    assert len(rig.data.bones)==12
    keys=ob.data.shape_keys
    if i==12:
        assert not keys
        print('RIG ONLY',i);continue
    print('READBACK',i,[k.name for k in keys.key_blocks],flush=True)
    setup(sc,6)
    sc.cycles.use_animated_seed=False;sc.cycles.seed=13
    sc.frame_start=1;sc.frame_end=120
    for mode in (['face','worm'] if i==9 else ['face']):
        compose(sc,ob,i,mode)
        sc.camera.data.ortho_scale*=1.04 if i not in (7,11) else 1.07
        memo={};sequence=[];levels=[]
        for f in range(1,121):
            sc.frame_set(f)
            sig=tuple(round(o.value,4) for o in list(keys.key_blocks)[1:])
            closure=[round(sum(sig[g*3+k]*(k+1)/3 for k in range(3)),4) for g in range(len(CUES[i]))]
            assert max(closure)<=1.001
            levels.append(closure)
            if i==9:sig=sig[:3] if mode=='face' else sig[3:]
            if sig not in memo:
                name=mode+'_%03d.png'%f
                memo[sig]=name
                render(sc,scratch/name,720,480)
            sequence.append(memo[sig])
        assert levels[0]==levels[-1] and all(max(q)==1 for q in zip(*levels)),levels
        (scratch/(mode+'.json')).write_text(json.dumps({'sequence':sequence,'values':levels}))
        print('REPLAY',i,mode,len(memo),flush=True)
    sc.frame_set(CUES[i][0][0]-2)
    compose(sc,ob,i,'face',35 if i not in (11,9) else -32)
    render(sc,p.parent/'side.png',560)
    print('DONE',i,flush=True)

