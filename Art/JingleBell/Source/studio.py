print('POLYS',sum(counts.values()),counts,flush=True)
def item(name,dt,pos):
    o=B.objects.new(name,dt);stage.objects.link(o);o.location=S*V(pos);return o
def aim(ob,target):
    ob.rotation_euler=(V(target)*S-ob.location).to_track_quat('-Z','Y').to_euler()
def panel(name,p,w,h,power,col,t=(0,0,0)):
    d=B.lights.new(name,'AREA');d.energy=power;d.color=col;d.shape='RECTANGLE';d.size=w*S;d.size_y=h*S
    o=item(name,d,p);aim(o,t);return o
panel('01  •  Softbox',(-3,-4.5,6.8),6,4.8,6.4,(1,.893,.81))
panel('02  •  Porcelain bounce',(4,-5,2),4,6,3.1,(1,.94,.854))
panel('03  •  Silver strip',(1,3,5.2),8,1.8,9.6,(.84,.926,1))
panel('04  •  Fill',(-5,2,1.9),3,4,2.8,(1,.79,.65))
panel('05  •  Lower card',(-3,-3,-4),6,2,1.21,(.94,.86,.81))
cam=item('CAM   /   Catalogue',B.cameras.new('Product lens'),(-9.14,-13.13,5.58));s.camera=cam;cam.data.lens=74;cam.data.clip_start=.01;aim(cam,(-.11,0,-.021))
world=s.world=B.worlds.new('Warm grey studio');world.use_nodes=True
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs[0].default_value=(.55,.6,.67,1);bg.inputs[1].default_value=.38
s.render.engine='CYCLES'
pr=bpy.context.preferences.addons['cycles'].preferences
try:
    pr.compute_device_type='OPTIX';pr.get_devices()
    for d in pr.devices:d.use=d.type=='OPTIX'
    s.cycles.device='GPU' if any(d.use for d in pr.devices) else 'CPU'
except Exception as e:print(e)
s.cycles.max_bounces=6;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=3;s.cycles.samples=18;s.cycles.use_denoising=True
s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.06
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.render.film_transparent=True
s.use_nodes=True
ng=B.node_groups.new('Warm paper  /  Product','CompositorNodeTree')
s.compositing_node_group=ng
ng.interface.new_socket(name="Image",in_out="OUTPUT",socket_type='NodeSocketColor')
rl=ng.nodes.new("CompositorNodeRLayers");rl.location=(-340,0)
over=ng.nodes.new('CompositorNodeAlphaOver');over.location=(-75,0)
print("alpha",[(i.name,i.type) for i in over.inputs])
over.inputs[0].default_value=(1.43,1.428,1.39,1)
ng.links.new(rl.outputs['Image'],over.inputs[1])
end=ng.nodes.new('NodeGroupOutput');end.location=(170,0)
ng.links.new(over.outputs[0],end.inputs[0])
def render(f,file,w=1200,h=900,n=12):
    s.frame_set(f);s.render.resolution_x=w;s.render.resolution_y=h;s.cycles.samples=n
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.render.filepath=str(OUT/file)
    bpy.ops.render.render(write_still=True)
if 'preview' in args:
    if not hinge.animation_data:ball.hide_render=True;hinge.rotation_euler.x=radians(-143);pin.rotation_euler.y=.767
    render(66,'Check/preview.png')
