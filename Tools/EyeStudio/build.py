import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from survey import *
from expressions import DESIGN,CUES
from sculpt import make
from studio import setup,compose,render
from delivery import tone,validate
args=sys.argv[sys.argv.index('--')+1:]
preview='draft' in args
for i in [int(z) for z in args if z.isdigit()] or range(1,13):
    f,ob=load(i);sc=bpy.context.scene
    folder=(WORK if preview else DEST)/f.parent.name;folder.mkdir(parents=True,exist_ok=True)
    print('START',i,flush=True)
    stats=make(ob,i,folder)
    setup(sc,4 if preview else 12)
    compose(sc,ob,i)
    if not preview:
        sc.frame_set(1)
        sc.render.resolution_x=sc.render.resolution_y=1024
        bpy.context.preferences.filepaths.save_version=0
        name=f.parent.name
        bpy.ops.wm.save_as_mainfile(filepath=str(folder/(name+'.blend')),compress=True)
        bpy.ops.object.select_all(action='DESELECT')
        for o in sc.objects:
            if o.type in ('ARMATURE','MESH'):o.select_set(True)
        bpy.context.view_layer.objects.active=ob
        bpy.ops.export_scene.gltf(filepath=str(folder/(name+'.glb')),export_format='GLB',use_selection=True,
            export_animations=i!=12,export_animation_mode='NLA_TRACKS',export_frame_range=True,export_force_sampling=True,export_anim_single_armature=False,
            export_morph=True,export_morph_normal=True,export_skins=True,export_image_format='AUTO',export_yup=True)
        tone(folder/(name+'.glb'),i)
        validate(folder/(name+'.glb'),i)
        (folder/'record.json').write_text(json.dumps(stats,indent=2))
        render(sc,folder/'hero.png',1050)
    if i!=12:
        compose(sc,ob,i,'face')
        render(sc,folder/'face.png',480 if preview else 840)
        sc.frame_set(CUES[i][0][0])
        render(sc,folder/'blink.png',480 if preview else 840)
        if preview:
            sc.frame_set(CUES[i][0][0]-2)
            compose(sc,ob,i,'face',35)
            render(sc,folder/'three.png',480)
        if i==9:
            sc.frame_set(1);compose(sc,ob,i,'worm');render(sc,folder/'worm.png',480 if preview else 840)
    print('DONE',i,flush=True)

