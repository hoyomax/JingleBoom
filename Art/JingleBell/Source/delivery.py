from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
def corners(ob):return [ob.matrix_world @ V(x) for x in ob.bound_box]
def check():
    clear=[];mismatch=[];samples=[];springs=[];aperture=[]
    def build_bvh(objects):
        v=[];fac=[];names=[]
        for o in objects:
            mat=root.matrix_world.inverted()@o.matrix_world
            st=len(v);v.extend(mat@vert.co for vert in o.data.vertices)
            fac.extend([i+st for i in poly.vertices] for poly in o.data.polygons)
            names.extend([o.name]*len(o.data.polygons))
        return BVHTree.FromPolygons(v,fac),names
    for f in range(1,193):
        s.frame_set(f)
        mismatch.append(abs(slide.location.x+(.826*extend.value-.093)*S))
        dg=bpy.context.evaluated_depsgraph_get()
        sp=spring.evaluated_get(dg)
        ma=root.matrix_world.inverted()@sp.matrix_world
        springs.append([f,((ma @ sp.data.vertices[0].co).x+(ma@sp.data.vertices[2].co).x)*5,((ma @ sp.data.vertices[300].co).x+(ma@sp.data.vertices[302].co).x)*5-slide.location.x/S])
        if 59<=f<=144:
            bvh,names=build_bvh([o for o in allmesh if o!=ball])
            pt=ball.location
            cn,nm,idx,dist0=bvh.find_nearest(pt)
            clear.append([round((dist0-.0407)*1000,3),f,names[idx]])
            if f in [64,105,125,132,138]:
                # Sample the entire clear radius of the path, including the overlap between sleeves.
                checks=[]
                for i in range(331):
                    pos=V((.148-i*.002,0,0))
                    cn,nm,idx,dist0=bvh.find_nearest(pos)
                    checks.append([round((dist0-.0407)*1000,3),round(pos.x,4),names[idx]])
                aperture.append([f,min(checks)])
        if f in [1,29,57,72,105,125,132,138,141,165,192]:
            samples.append([f,round(1000*slide.location.x,2),round(1000*(button.location.y-piv[button].y*S),2),round(extend.value,3),round(degrees(hinge.rotation_euler.x),3),round(degrees(pin.rotation_euler.y),2),round(degrees(sway.rotation_euler.y),2)])
    result={'triangles':counts,'total':sum(counts.values()),'model_without_proxy':sum(counts.values())-counts['Parcel_placeholder'],'min_ball_clearance_mm_frame_mesh':min(clear),'axial_clearance_mm':aperture,'maximum_seat_error_mm':max(mismatch)*1000,'coil_ends':[[min(q[i] for q in springs),max(q[i] for q in springs)] for i in (1,2)],'keyframes_frame_slide_mm_button_mm_coil_hatch_deg_needle_deg_ring_deg':samples,'pendulum_angles_deg':[min(q[1] for q in trace),max(q[1] for q in trace)]}
    print('RESULT',result,flush=True)
    (OUT/'Check'/'validation.json').write_text(json.dumps(result,indent=2))
if 'check' in args:
    check()
    for f in (57,72,125,132,138):
        render(f,'Check/f%d.png'%f,1080,810,10)


s.render.use_persistent_data=True
def camera_move():
    for f,az,el,target,dist1 in [
        (1,37,14,(-.13,0,-1.33),20.28),
        (24,32,17,(-.205,0,-.21),17.91),
        (57,34.84,19.20,(-.155,0,-.004),17.23),
        (70,32.2,20.6,(-.12,0,.097),17.52),
        (88,24.4,21,(-.08,0,-.141),17.95),
        (107,20.5,14,(-.093,0,-.294),17.61),
        (116,22.5,12,(-.162,0,-.305),17.69),
        (126,28,13,(-.495,0,-.289),18.57),
        (139,35.6,16.2,(-1.21,0,-.224),20.72),
        (151,36,16.8,(-.76,0,-.187),19.31),
        (176,33,18.85,(-.19,0,-.236),17.64),
        (192,32.3,19,(-.164,0,-.226),17.48)]:
        az=radians(az);el=radians(el)
        cam.location=S*(V(target)+dist1*V((-sin(az)*cos(el),-cos(az)*cos(el),sin(el))))
        aim(cam,target)
        cam.keyframe_insert(data_path='location',frame=f);cam.keyframe_insert(data_path='rotation_euler',frame=f)
    cam.animation_data.action.name='AN_Studio_orbit'
    s.frame_set(57)
camera_move()
if 'movie' in args or 'sample' in args:
    s.render.resolution_x=1440;s.render.resolution_y=1080
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=12
    s.cycles.samples=12;s.cycles.adaptive_threshold=.085
    s.cycles.denoiser='OPTIX'
    s.cycles.use_denoising=True
    s.render.filepath=str(OUT/'Check'/'final_frames'/'Shot_')
    if 'sample' in args:
        for f in [1,10,57,115,132,138,139,142,173]:
            render(f,'Check/movie_%d.png'%f,960,720,8)
    else:
        s.render.use_overwrite=False
        bpy.ops.render.render(animation=True)

if 'bow' in args:
    render(57,'Check/look.png',1440,1080,28)
    s.frame_set(57);cam.animation_data_clear();cam.data.lens=202;aim(cam,(-2.306,0,1.026))
    render(57,'Check/ribbon.png',1120,820,24)


if 'save' in args:
    check()
    s.frame_set(57)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in [*allmesh,*controls.objects]:obj.select_set(True)
    bpy.context.view_layer.objects.active=root
    def glb():
        bpy.ops.export_scene.gltf(filepath=str(OUT/'HOYO-BooM.glb'),export_format='GLB',use_selection=True,
            export_yup=True,export_texcoords=True,export_materials='EXPORT',export_image_format='AUTO',
            export_normals=True,export_tangents=False,export_apply=False,export_animations=True,
            export_frame_range=True,export_frame_step=1,export_force_sampling=True,export_animation_mode='SCENE',
            export_anim_scene_split_object=False,export_morph=True,export_morph_normal=True,export_morph_tangent=False,
            export_cameras=False,export_lights=False,export_optimize_animation_size=True,export_extras=False)
    glb()
    s.frame_set(57)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=None
    for ctrlr in controls.objects:
        ctrlr.empty_display_size=.009
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.overlay.show_overlays=False
            sp.region_3d.view_distance=.93
            sp.region_3d.view_location=(0,0,0)
            sp.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
            sp.region_3d.view_perspective='PERSP'
            sp.lens=57
            sp.clip_start=.001;sp.clip_end=100
            sp.shading.type='MATERIAL'
            sp.shading.studio_light='studio.exr'
            sp.shading.studiolight_background_alpha=0
    s.render.filepath='//Render/HOYO_'
    s.render.resolution_x=1920;s.render.resolution_y=1440;s.cycles.samples=36
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    for im in B.images:
        if im.source=='FILE':
            im.pack()
            im.filepath='//Textures/'+Path(im.filepath).name
    B.texts.new('START_HERE').write("""HOYO-BooM   •   CHRISTMAS GIFT LAUNCHER
30 fps   /   1–192   /   saved at frame 57
Space plays the sequence. Numpad 0 toggles the product camera. Alt Z toggles X-ray.
Use the Outliner to select controls in 00 / Animation controls. Keyframes are in local space.
CTRL_Lift_and_kick    placement, pick-up and recoil
CTRL_Hatch            X rotation, 0 to -143 degrees
CTRL_Pressure         Y rotation
CTRL_Push_RED         local Y translation, 0.0132 m of travel
CTRL_Telescope        X translation (negative is out)
SM_Return_coils       Spring pitch shape key, keyed with CTRL_Telescope
CTRL_Knot, Bow, Tail  inertial motion
CTRL_Pendulum, Chime  coupled pendulum
SM_Parcel_placeholder spherical proxy in collection 07
Timeline markers indicate the main beats. All PBR images are packed.
""")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'HOYO-BooM.blend'),compress=True)


if 'art' in args:
    render(57,'HOYO-BooM.png',2160,1620,48)
    render(138,'Fire.png',1600,1200,30)
    s.frame_set(57);cam.animation_data_clear()
    cam.data.lens=206;aim(cam,(-2.212,0,1.045))
    render(57,'Bow.png',1500,1040,38)
    s.frame_set(134)
    # A genuine sectional view, calculated from the posed solids, without changing the source model.
    dg=bpy.context.evaluated_depsgraph_get()
    cutMat=mat('Section','DCAB64',.35,.35)
    for o in allmesh:
        if o==ball:continue
        mo=o.matrix_world.copy();obj=o.evaluated_get(dg)
        tmp=B.meshes.new_from_object(obj,depsgraph=dg)
        bm=bmesh.new();bm.from_mesh(tmp)
        bm.transform(root.matrix_world.inverted()@mo)
        edges=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.000001,plane_co=(0,-.00047,0),plane_no=(0,1,0),clear_inner=True)
        boundary=[e for e in edges['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if boundary:
            tmp.materials.append(cutMat)
            ret=bmesh.ops.holes_fill(bm,edges=boundary,sides=0)
            for f in ret['faces']:f.smooth=False;f.material_index=len(tmp.materials)-1
        bm.transform(mo.inverted()@root.matrix_world)
        bm.to_mesh(tmp);bm.free();o.data=tmp
    cam.data.type='ORTHO';cam.data.ortho_scale=.851
    cam.location=V((-.044,-2.1,.135));aim(cam,(-.33,0,-.164))
    render(134,'Cutaway.png',1872,945,28)

