import bpy,numpy as np
s=bpy.context.scene
print('scene',bpy.app.version,s.frame_start,s.frame_end,s.render.fps,s.unit_settings.scale_length,bpy.context.preferences.filepaths.use_scripts_auto_execute)
s.frame_set(100)
for o in s.objects:
 print(o.name,o.type,o.parent.name if o.parent else '',np.round(o.matrix_world.translation,4),np.round(o.dimensions,4),[m.name for m in o.data.materials] if o.type=='MESH' else '')
for mat in bpy.data.materials:
 if not mat.users:continue
 print(mat.name,[(n.type,[(v.name,v.links[0].from_node.name) for v in n.inputs if v.links]) for n in mat.node_tree.nodes] if mat.node_tree else 'simple')
print('images',[(im.name,im.packed_file is not None,im.size[:]) for im in bpy.data.images])
for t in [1,18,22,37,49,62,96,100]:
 s.frame_set(t)
 print(t,[(o.name,np.round(o.matrix_world.translation,4).tolist(),np.round(o.matrix_world.to_euler(),3).tolist(),np.round(o.matrix_world.to_scale(),4).tolist()) for o in s.objects if o.name in ('Basket_Root','SM_GiftBasket_02_Lid')])
