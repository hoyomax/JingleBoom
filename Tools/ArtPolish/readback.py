"""Read the delivered blend files and round-trip GLBs in isolated Blender."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from probe import *
def rig(sc):
    arm=next(o for o in sc.objects if o.type=='ARMATURE')
    assert len(arm.data.bones)==12
    return {b.name:(b.parent.name if b.parent else None) for b in arm.data.bones}
def pinned(o):
    me=o.data
    indices=set(it for p in me.polygons if me.materials[p.material_index].name in ['MAT_PorcelainEyes','MAT_Mouth_Snow','MAT_Mouth_Velvet'] for it in p.vertices)
    return sorted(tuple(v.co)+tuple(y for key in me.shape_keys.key_blocks for y in key.data[v.index].co) for v in me.vertices if v.index in indices)
def validate_readback(i):
    sc,src,p=read(i)
    base=rig(sc);points=pinned(src)
    keys=[] if not src.data.shape_keys else list(src.data.shape_keys.key_blocks.keys())
    mx=[tuple(row) for row in src.matrix_world]
    sc,o,f=read(i,True);me=o.data
    assert rig(sc)==base and pinned(o)==points
    assert mx==[tuple(row) for row in o.matrix_world]
    assert not keys or keys==list(me.shape_keys.key_blocks.keys())
    assert all(tex.image and tex.image.packed_file for mat in me.materials for tex in mat.node_tree.nodes if tex.type=='TEX_IMAGE')
    assert all(any(w.weight>0 for w in v.groups) for v in me.vertices)
    report=dict(blender_readback=True,packed=True,protected_vertices=len(points),all_keys_match=True,basis_transform_unchanged=True)
    if i==2:
        # V1 saved its JSON before the old 400 eye vertices were removed.
        # Derive the corrected sidecar from the original, checking every edge.
        before=json.loads((p.parent/'mouth_loops.json').read_text())
        rings=[[k-400 if k>3323 else k for k in ring] for ring in before]
        assert len(rings)==7 and all(len(rr)==40 for rr in rings)
        ed={tuple(sorted(e.vertices)) for e in me.edges}
        assert all(tuple(sorted((a,b))) in ed for ring in rings for a,b in zip(ring,ring[1:]+ring[:1]))
        assert len({k for rr in rings for k in rr})==280
        assert all(tuple(sorted((a,b))) in ed for lo,hi in zip(rings,rings[1:]) for a,b in zip(lo,hi))
        assert all(me.vertices[k].co.y<-.04 and me.vertices[k].co.z>.24 for ring in rings for k in ring)
        (f.parent/'mouth_loops.json').write_text(json.dumps(rings))
        report.update(snowman_mouth_rings=7,points_per_ring=40)
    if i==3:
        bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
        mats=[m.name for m in me.materials]
        idx=mats.index('MAT_RubyNose');nose=set(v.index for f in bm.faces if f.material_index==idx for v in f.verts)
        assert len([g for g in parts(me) if set(g)==nose])==1
        assert all(e.is_contiguous for k in nose for e in bm.verts[k].link_edges)
        assert all(v[lay]==v.co for lay in bm.verts.layers.shape.values() for v in bm.verts if v.index in nose)
        report['independent_nose_island']=True;bm.free()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(f.with_suffix('.glb')),merge_vertices=False)
    assert rig(bpy.context.scene)==base
    print('GLB objects',[(ob.name,ob.type,[m.type for m in ob.modifiers]) for ob in bpy.context.scene.objects])
    imported=[ob for ob in bpy.context.scene.objects if ob.type=='MESH' and ob.find_armature() is not None]
    assert len(imported)==1 and imported[0].find_armature() is not None
    re=imported[0].data
    assert not keys or list(re.shape_keys.key_blocks.keys())[1:]==keys[1:]
    report.update(glb_roundtrip=True)
    return report
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    for i in [int(k) for k in args if k.isdigit()] or range(1,13):
        r=validate_readback(i);print('VERIFIED',i,r,flush=True)
        (QA/f'check_{i:02d}.json').write_text(json.dumps(r,indent=2))
