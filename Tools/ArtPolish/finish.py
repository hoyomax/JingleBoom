import sys,subprocess,os,shutil
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from shape import *
def bake(o,i,folder):
    me=o.data;me.calc_loop_triangles();ts=[t for t in me.loop_triangles if not t.material_index]
    pos=np.asarray([v.co for v in me.vertices],'f')*1000
    xyz=here(i,pos).astype('f') if i!=12 else pos
    tri=np.asarray([t.vertices for t in ts])
    uv=np.asarray([v.uv for v in me.uv_layers.active.data],'f')[np.asarray([t.loops for t in ts])]
    uv[:,:,1]=1-uv[:,:,1]
    np.savez(QA/f'{i}.npz',uv=uv,xyz=xyz[tri],pos=pos[tri],ids=np.load(QA/f'islands{i}.npy')[tri[:,0]])
    if 'dump' in sys.argv:return
    py=Path(os.environ['USERPROFILE'])/'.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
    subprocess.run([str(py),'-B',str(T/'pigment.py'),str(i)],check=True)
    for node in me.materials[0].node_tree.nodes:
        if node.type=='TEX_IMAGE':
            file=QA/(node.image.name)
            if not file.is_file():continue
            tex=bpy.data.images.load(str(file),check_existing=False)
            tex.colorspace_settings.name=node.image.colorspace_settings.name;tex.pack();node.image=tex
def deliver(sc,ob,i,p,folder):
    sc.frame_set(1);compose(sc,ob,i)
    sc.render.resolution_x=sc.render.resolution_y=1050
    bpy.context.preferences.filepaths.save_version=0
    tmp=QA/p.stem;tmp.mkdir(exist_ok=True)
    blend=tmp/p.name;asset=blend.with_suffix('.glb')
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in sc.objects:
        if o.type in ('ARMATURE','MESH'):o.select_set(True)
    bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.gltf(filepath=str(asset),export_format='GLB',use_selection=True,
        export_animations=i!=12,export_animation_mode='NLA_TRACKS',export_frame_range=True,export_force_sampling=True,export_anim_single_armature=False,
        export_morph=True,export_morph_normal=True,export_skins=True,export_image_format='AUTO',export_yup=True)
    tone(asset,i);report=validate(asset,i)
    if i==2:
        indices=json.loads((p.parent/'mouth_loops.json').read_text())
        (folder/'mouth_loops.json').write_text(json.dumps([[v-400 if v>3323 else v for v in loop] for loop in indices]))
    for file in ['record.json','Iris.png','EyeORM.png']:
        if (p.parent/file).exists():shutil.copy2(p.parent/file,folder/file)
    blend.replace(folder/p.name);asset.replace(folder/asset.name)
    print('RELEASE',report,flush=True)
def preview(sc,ob,i,p,folder,draft):
    sc.cycles.samples=5 if draft else 14
    for mode,angle in [('face',0),('hero',0),('side',34)]:
        if i==12 and mode=='face':continue
        compose(sc,ob,i,'hero' if mode=='hero' else 'face',angle)
        if mode=='side' and i!=12:sc.camera.data.ortho_scale*=1.36
        render(sc,folder/(mode+'.png'),568 if draft else (1050 if mode=='hero' else 840))
    if i==9:
        compose(sc,ob,i,'worm');render(sc,folder/'worm.png',840)
    if i!=12 and not draft:
        compose(sc,ob,i,'face')
        sc.frame_set(CUES[i][0][0]);render(sc,folder/'blink.png',640)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:];draft='draft' in args
    for i in [int(x) for x in args if x.isdigit()]:
        sc,ob,p=read(i,'readback' in args)
        folder=(QA if draft else OUT)/p.stem;folder.mkdir(exist_ok=True)
        print('START',p.stem,flush=True)
        if 'readback' not in args:
            prepare(ob,i)
            if 'clay' not in args:bake(ob,i,folder)
            else:ob.data.materials[0]=bpy.data.materials.new('Clay')
            if not draft:deliver(sc,ob,i,p,folder)
        if 'skip' not in args:preview(sc,ob,i,p,folder,draft)
        print('DONE',p.stem,flush=True)
