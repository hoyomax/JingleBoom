"""Versioned rigid appendages sharing the existing skinned mesh."""
import sys,math,struct,hashlib
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from probe import *
from audit import parse,array,check
V3=ROOT/'thermo_v3'
def doc(p,v):
    tmp=p.with_suffix('.pending');tmp.write_text(json.dumps(v,indent=2,ensure_ascii=False),encoding='utf-8');tmp.replace(p)
def gltf(p):
    return [round(float(v)*.001,9) for v in (p[0],p[2],-p[1])]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def replace_images(mat,folder,prefix):
    for node in mat.node_tree.nodes:
        if node.type!='TEX_IMAGE':continue
        path=folder/(node.image.name.split('.png')[0].replace('T_',prefix,1)+'.png')
        assert path.exists(),path
        tex=bpy.data.images.load(str(path),check_existing=False);tex.colorspace_settings.name=node.image.colorspace_settings.name
        tex.pack();node.image=tex
def material(name,color,rough=.3,metal=0,alpha=1,coat=.1,lit=0,tex=None):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    nt=mat.node_tree;p=nt.nodes.get('Principled BSDF')
    for k,v in [('Base Color',(*color,1)),('Roughness',rough),('Coat Roughness',.12),('Coat Weight',coat),('Metallic',metal),('IOR',1.36 if alpha<1 else 1.46),('Alpha',alpha),('Specular IOR Level',.40)]:
        p.inputs[k].default_value=v
    if lit:
        p.inputs['Emission Color'].default_value=(*color,1);p.inputs['Emission Strength'].default_value=lit
    if tex:
        t=nt.nodes.new('ShaderNodeTexImage');t.location=(-480,310)
        t.image=bpy.data.images.load(str(tex),check_existing=False);t.image.pack()
        nt.links.new(t.outputs[0],p.inputs['Base Color'])
    if alpha<1:mat.use_backface_culling=True
    return mat
def export(sc,o,p,folder):
    name=p.stem;sc.frame_set(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.object.select_all(action='DESELECT')
    for ob in sc.objects:
        if ob.type in ('MESH','ARMATURE'):ob.select_set(True)
    bpy.context.view_layer.objects.active=o
    temp=folder/'pending.glb'
    bpy.ops.export_scene.gltf(filepath=str(temp),export_format='GLB',use_selection=True,
        export_animations=True,export_animation_mode='NLA_TRACKS',export_frame_range=True,export_force_sampling=True,export_anim_single_armature=False,
        export_morph=True,export_morph_normal=True,export_skins=True,export_image_format='AUTO',export_yup=True)
    meta,blob=parse(temp);baseline,_=parse(p.with_suffix('.glb'))
    for mat in meta['materials']:
        original=next((x for x in baseline['materials'] if x['name']==mat['name']),None)
        if original and 'KHR_materials_sheen' in original.get('extensions',{}):
            mat['extensions']['KHR_materials_sheen']=original['extensions']['KHR_materials_sheen']
        if mat['name'] in ['MAT_Stockinette','MAT_Shearling'] and 'KHR_materials_sheen' in mat.get('extensions',{}):
            mat['extensions']['KHR_materials_sheen']=baseline['materials'][0]['extensions']['KHR_materials_sheen']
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
    return report
def save(sc,o,folder):
    sc.frame_set(1);sc.render.resolution_x=sc.render.resolution_y=1024
    bpy.context.preferences.filepaths.save_version=0
    f=folder/(folder.name+'.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(f),compress=True)
    return f
def readback(folder):
    f=folder/(folder.name+'.blend');bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    ob=next(x for x in bpy.context.scene.objects if x.type=='MESH' and x.find_armature())
    assert ob.find_armature() and len(ob.find_armature().data.bones)==12
    assert len(ob.data.shape_keys.key_blocks)==4
    assert all(tex.image.packed_file for mat in ob.data.materials for tex in mat.node_tree.nodes if tex.type=='TEX_IMAGE')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(f.with_suffix('.glb')),merge_vertices=False)
    imported=[x for x in bpy.context.scene.objects if x.type=='MESH' and x.find_armature()]
    assert len(imported)==1 and len(imported[0].find_armature().data.bones)==12
    assert len(imported[0].data.shape_keys.key_blocks)==4
    return True
def camera(sc,center,fwd,width):
    co=Vector(center)*.001;fwd=Vector(fwd).normalized()
    sc.camera.location=co+fwd*.88
    sc.camera.rotation_euler=(-fwd).to_track_quat('-Z','Y').to_euler()
    sc.camera.data.ortho_scale=width*.001
    bpy.context.view_layer.update()
