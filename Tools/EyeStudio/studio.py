from mathutils import Vector
from survey import *
from measure import basis
from expressions import DESIGN,CUES
from sculpt import axes
def setup(sc,samples=6):
    sc.render.engine='CYCLES'
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    sc.cycles.device='GPU' if any(d.use for d in prefs.devices) else 'CPU'
    sc.cycles.samples=samples;sc.cycles.use_denoising=True
    sc.cycles.use_adaptive_sampling=True;sc.cycles.max_bounces=4;sc.cycles.transparent_max_bounces=8
    sc.cycles.sample_clamp_indirect=2;sc.render.use_persistent_data=True
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.color_depth='8';sc.render.film_transparent=False
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=0
    world=bpy.data.worlds.new('Studio • Winter dusk');sc.world=world;world.use_nodes=True
    nt=world.node_tree;n=nt.nodes;lk=nt.links.new
    w=n.get('Background');w.inputs[0].default_value=(.39,.47,.6,1);w.inputs[1].default_value=.55
    bg=n.new('ShaderNodeBackground');bg.inputs[0].default_value=(.025,.05,.08,1)
    mix=n.new('ShaderNodeMixShader');ray=n.new('ShaderNodeLightPath')
    lk(ray.outputs['Is Camera Ray'],mix.inputs[0]);lk(w.outputs[0],mix.inputs[1]);lk(bg.outputs[0],mix.inputs[2]);lk(mix.outputs[0],n.get('World Output').inputs[0])
    coll=bpy.data.collections.new('Studio');sc.collection.children.link(coll)
    def panel(name,loc,w,h,power,color):
        d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='RECTANGLE';d.size=w;d.size_y=h;d.color=color
        o=bpy.data.objects.new(name,d);coll.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,.16))-o.location).to_track_quat('-Z','Y').to_euler()
    panel('Key',(-.42,-.54,.65),.45,.32,9.4,(1,.82,.67))
    panel('Fill',(.42,-.52,.31),.32,.5,4.6,(.65,.82,1))
    panel('Rim',(.2,.36,.66),.42,.24,13,(1,.84,.62))
    panel('Edge',(-.5,.19,.28),.16,.5,5,(.46,.78,1))
    d=bpy.data.cameras.new('Studio camera');d.type='ORTHO';d.clip_start=.01
    cam=bpy.data.objects.new('Studio camera',d);coll.objects.link(cam);sc.camera=cam
def compose(sc,ob,i,mode='hero',angle=0):
    cam=sc.camera
    if mode=='hero' or i==12:
        pts=np.array([v.co for v in ob.data.vertices])
        center=Vector((pts.max(0)+pts.min(0))*.5);width=max(np.ptp(pts,axis=0))*1.175
        a=math.radians({3:-12,4:-14,6:-16,9:-12,10:-12}.get(i,0)+angle)
        f=Vector((math.sin(a),-math.cos(a),.11)).normalized()
    else:
        code=19 if mode=='worm' else i
        g=[s for s in DESIGN[i] if s[0]==code]
        p=[axes(code,t)[0] for z in g for t in z[-1]]
        center=sum(p,Vector())*.001/len(p)
        width={1:83,2:103,3:158,4:151,5:40,6:121,7:131,8:120,9:136,10:167,11:53,19:39}[code]*.001
        c,h,v,f,w=basis(code)
        a=math.radians(angle+{11:29,19:-16}.get(code,0))
        f=(f*math.cos(a)+h*math.sin(a))
    cam.data.ortho_scale=width
    cam.location=center+f*.82;cam.rotation_euler=(-f).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
def render(sc,p,w,h=None):
    sc.render.resolution_x=w;sc.render.resolution_y=h or w
    sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)

