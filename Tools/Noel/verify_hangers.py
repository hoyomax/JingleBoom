"""Run in Blender after HangerTrace.java. Test shipping mesh triangles on both sides."""
import bpy, os, math, sys
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
from collections import Counter
from pathlib import Path
from contextlib import redirect_stdout
bpy.ops.wm.read_factory_settings(use_empty=True)
with open(os.devnull,'w') as f,redirect_stdout(f):
    bpy.ops.import_scene.gltf(filepath=os.path.abspath('app/src/main/assets/noel/Noel_Rig.glb'))
objects=bpy.data.objects
def tree(o,m):
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],
                               [tuple(p.vertices) for p in o.data.polygons],all_triangles=True)
def rot(a):
    return Matrix.Rotation(a,4,'X')
def tr(o):
    return Matrix.Translation(o.location)
counters=Counter()
fixed={name:tree(objects[name], Matrix.Identity(4)) for name in ('NoelHolly','Batch_CTRL_Drum_18')}
hull=tree(objects['Batch_CTRL_Hover'],Matrix.Identity(4))
# Additional 270-channel recordings can be checked with -- path/to/trace.txt
extras=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
trace=Path(extras.pop(0) if extras else Path(os.environ['TEMP'],'NoelSway.txt')).read_text().splitlines()
assert len(trace)==100
for path in extras:
    extra=Path(path).read_text().splitlines()
    assert extra
    trace.extend(extra)
samples=0
for frame,row in enumerate(trace):
    a,*values=map(float,row.split())
    assert len(values)==270
    for side in 'LR':
        docs=[]
        for k in range(18):
            key=side+('F' if k<9 else 'B')+str(k%9)
            hook,cord,bow,bell=[objects.get('Noel'+label+'_'+key) for label in ('Tie','Cord','Bow','Bell')]
            idx=k+(18 if side=='R' else 0)
            top,end,knot,chime=values[4*idx:4*idx+4]
            t=tr(hook)@rot(top-a)@Matrix.Rotation(-values[198+idx],4,'Y')
            c=t@tr(cord)@rot(end-top)
            b=c@tr(bow)@rot(knot-end)@Matrix.Rotation(values[234+idx],4,'Z')
            parts=[('tie',hook,t),('cord',cord,c),('bow',bow,b)]
            if bell:parts.append(('bell',bell,b@tr(bell)@rot(chime-knot)))
            this={}
            for name,part,m in parts:
                geom=tree(part,m)
                this[name]=geom
                for label,solid in fixed.items():
                    if name=='tie' and label=='NoelHolly':continue
                    if geom.overlap(solid):counters[label,name]+=1
                if name in ('bow','bell') and geom.overlap(this['tie']):counters['tie',name]+=1
                if hull.overlap(tree(part,rot(a)@m)):counters['shell',name]+=1
            for j in range(3):
                blade=objects['NoelLeaf_'+key+'_'+str(j)]
                m=tr(blade)@rot(values[144+k*3+j])
                geom=tree(blade,m)
                if geom.overlap(fixed['Batch_CTRL_Drum_18']):counters['drum','leaf']+=1
                if hull.overlap(tree(blade,rot(a)@m)):counters['shell','leaf']+=1
                for name in ('tie','cord','bow','bell'):
                    if name in this and geom.overlap(this[name]):counters[name,'leaf']+=1
                this['leaf'+str(j)]=geom
            docs.append(this)
            samples+=1
        for i in range(18):
            j=(i+1)%9+i//9*9
            if i%9==8:j=(1-i//9)*9+8
            if i==17:i,j=0,9
            for part,mesh in docs[i].items():
                for tag,other in docs[j].items():
                    if mesh.overlap(other):counters['neighbor',part,tag]+=1
print('Hanger poses',samples,'triangle intersections',dict(counters))
assert samples==36*len(trace) and not counters
