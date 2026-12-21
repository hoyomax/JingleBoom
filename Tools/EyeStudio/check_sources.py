"""Blender-side acceptance checks for saved assets and their animation data."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from delivery import DEST,validate
from expressions import CUES
results=[]
for f in sorted(DEST.glob('??_*/*.blend')):
    i=int(f.name[:2])
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    mesh=next(o for o in sc.objects if o.type=='MESH')
    assert len(mesh.find_armature().data.bones)==12
    assert all(n.image.packed_file for m in mesh.data.materials for n in m.node_tree.nodes if n.type=='TEX_IMAGE')
    stats=validate(f.with_suffix('.glb'),i)
    if i<12:
        k=mesh.data.shape_keys
        assert len(k.animation_data.nla_tracks)==1
        for g,cues in enumerate(CUES[i]):
            sc.frame_set(cues[0])
            assert k.key_blocks[3*(g+1)].value>.99
            sc.frame_set(1)
            assert all(abs(z.value)<.0001 for z in k.key_blocks[1:])
            sc.frame_set(120)
            assert all(abs(z.value)<.0001 for z in k.key_blocks[1:])
    stats['blender_readback']=True
    results.append(stats)
    print('PASS',f.name,flush=True)
assert len(results)==12
(DEST/'manifest.json').write_text(json.dumps(results,indent=2))

