"""Asset handoff: keep source eyes, alpha semantics, pose and named attachment contracts."""
import json,shutil,struct
from atelier_survey import *
def publish(sc,o,i,p,folder):
    name=p.stem;sc.frame_set(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.object.select_all(action='DESELECT')
    for ob in sc.objects:
        if ob in (o,o.find_armature()):ob.select_set(True)
    bpy.context.view_layer.objects.active=o
    temp=folder/'pending.glb'
    bpy.ops.export_scene.gltf(filepath=str(temp),export_format='GLB',use_selection=True,
        export_animations=i!=12,export_animation_mode='NLA_TRACKS',export_frame_range=True,export_force_sampling=True,export_anim_single_armature=False,
        export_morph=True,export_morph_normal=True,export_skins=True,export_image_format='AUTO',export_yup=True)
    meta,blob=parse(temp);baseline,_=parse(p.with_suffix('.glb'))
    for mat in meta['materials']:
        original=next((x for x in baseline['materials'] if x['name']==mat['name']),None)
        if original and 'KHR_materials_sheen' in original.get('extensions',{}):
            mat['extensions']['KHR_materials_sheen']=original['extensions']['KHR_materials_sheen']
        if mat['name']=='MAT_Boucle' and 'KHR_materials_sheen' in mat.get('extensions',{}):
            mat['extensions']['KHR_materials_sheen']['sheenColorFactor']=[.17]*3
        if original:
            for key in ('alphaMode','alphaCutoff','doubleSided'):
                if key in original:mat[key]=original[key]
            if original.get('alphaMode')=='BLEND':
                mat['pbrMetallicRoughness']['baseColorFactor']=original['pbrMetallicRoughness'].get('baseColorFactor',[1.,1.,1.,1.])
        if mat.get('alphaMode')=='BLEND':mat['doubleSided']=False
    raw=json.dumps(meta,ensure_ascii=False,separators=(',',':')).encode();raw+=b' '*(-len(raw)%4)
    temp.write_bytes(struct.pack('<4sIII4s',b'glTF',2,20+len(raw)+len(blob),len(raw),b'JSON')+raw+blob)
    i=int(name[:2]);old=check(p.with_suffix('.glb'),i);new=check(temp,i)
    for k in ('targets','protected','animation','bones','bind','eye_maps'):assert old[k]==new[k],k
    assert len(meta['meshes'])==len(meta['skins'])==1
    target=folder/(name+'.glb');temp.replace(target)
    report=validate(target,i);report['glb_sha256']=sha(target)
    report['source']=str(p.relative_to(ROOT)).replace(chr(92),'/')
    report['eye_and_rig_match']=True
    print('EXPORTED',report,flush=True)
    for a in ('layout.json','thermo.json','mouth_loops.json'):
        if (p.parent/a).exists():shutil.copyfile(p.parent/a,folder/a)
    if i==1:
        for prop in sc.objects:
            if not (prop.type=='MESH' and prop!=o):continue
            bpy.ops.object.select_all(action='DESELECT');prop.select_set(True);bpy.context.view_layer.objects.active=prop
            loc=prop.location.copy();prop.location=(0,0,0)
            filename=folder/(prop.name+'.glb')
            bpy.ops.export_scene.gltf(filepath=str(filename),export_format='GLB',use_selection=True,export_animations=False,export_skins=False,export_morph=False,export_yup=True)
            prop.location=loc
        bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
    save(sc,o,folder)
    report.update(previous_triangles=old['tris'],source_sha256=sha(p.with_suffix('.glb')),blend_sha256=sha(folder/p.name))
    doc(folder/'validation.json',report)
    return report

def verify(i,p,folder,report):
    f=folder/p.with_suffix('.glb').name
    m,b=parse(f);m0,b0=parse(p.with_suffix('.glb'))
    def protected(m,b):
        d={}
        for t in m['meshes'][0]['primitives']:
            name=m['materials'][t['material']]['name']
            if not name.startswith(('MAT_Thermo','MAT_Ice','MAT_BrassHook','M_01_Tinsel','MAT_RubyNose')):continue
            a=t['attributes'];idx=array(m,b,t['indices']).ravel()
            corners=np.hstack([array(m,b,a[key]) for key in ['POSITION','JOINTS_0','WEIGHTS_0','TEXCOORD_0'] if key in a])[idx].round(7)
            corners[corners==0]=0
            d[name]=hashlib.sha256(b''.join(sorted(row.tobytes() for row in corners))).hexdigest()
        return d
    sig=protected(m,b)
    assert sig==protected(m0,b0),'attachment mismatch'
    report['unchanged_attachments']=list(sig)
    if i==1:
        layout=json.loads((folder/'layout.json').read_text())
        for a in layout['balls']:
            fm,fb=parse(folder/a['asset'])
            assert len(fm['meshes'])==1 and not fm.get('skins')
            assert not any(k in fm['nodes'][0] for k in ('translation','rotation','scale','matrix'))
        report.update(lights=len(layout['lights']),pendants=3)
    if i not in (7,9,12):assert readback(folder)
    else:
        bpy.ops.wm.open_mainfile(filepath=str(folder/p.name),load_ui=False,use_scripts=False)
        ob=next(x for x in bpy.context.scene.objects if x.type=='MESH' and x.find_armature())
        assert all(n.image.packed_file for mat in ob.data.materials for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=False)
        ob=next(x for x in bpy.context.scene.objects if x.type=='MESH')
        assert len(ob.find_armature().data.bones)==12
    report.update(roundtrip=True)
    doc(folder/'validation.json',report)
    print('VERIFIED',i,flush=True)
