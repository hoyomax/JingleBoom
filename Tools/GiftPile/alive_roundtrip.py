import bpy
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from alive import *
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps=30
r=bpy.ops.import_scene.gltf(filepath=str(AL/'BasketRelease.glb'),import_shading='NORMALS',merge_vertices=False)
assert 'FINISHED' in r
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
print([(o.name,len(o.data.shape_keys.key_blocks) if o.data.shape_keys else 0) for o in objects])
assert len(objects)==21 and len([o for o in objects if o.data.shape_keys])==19
d=np.load(AL/'export.npz');bw=np.load(AL/'bow.npz')['weights']
errors=[]
for j in [0,15,17,18,20,24,27,29,33,39,42,58,70,95]:
    bpy.context.scene.frame_set(j)
    for o in objects:
        if o.data.shape_keys:
            weights=[k.value for k in list(o.data.shape_keys.key_blocks)[1:]]
            t=bw[j] if o.name=='BakedBow' else d['weights'][j,int(o.name.split('_')[-1])]
            errors.append(np.max(np.abs(t-weights)))
print('max weight error',max(errors))
(AL/'roundtrip.json').write_text(json.dumps(dict(objects=len(objects),max_error=float(max(errors)),samples=len(errors))))

