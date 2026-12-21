"""Fitted wool for fur cuffs and round pendant exports."""
def dress(scope,ob):
    globals().update(scope)
    folder=ROOT/'knit_v6/11_sock'
    mat=material('MAT_Boucle',(1,1,1),.898,coat=0,tex=folder/'T_Boucle.png')
    nt=mat.node_tree;nodes=nt.nodes;p=nodes.get('Principled BSDF')
    p.inputs['Sheen Weight'].default_value=.18;p.inputs['Specular IOR Level'].default_value=.23
    tex=nodes.new('ShaderNodeTexImage');tex.location=(-630,-124);tex.image=bpy.data.images.load(str(folder/'T_Boucle_N.png'))
    tex.image.colorspace_settings.name='Non-Color';tex.image.pack()
    normal=nodes.new('ShaderNodeNormalMap');normal.location=(-283,-131)
    nt.links.new(tex.outputs[0],normal.inputs['Color']);nt.links.new(normal.outputs[0],p.inputs['Normal'])
    slot=addmat(mat)
    tips=material('MAT_CurlyTips',(1,1,1),.95,coat=0,tex=folder/'T_Wisp.png')
    nt=tips.node_tree;nodes=nt.nodes
    tex=next(n for n in nodes if n.type=='TEX_IMAGE')
    mask=nodes.new('ShaderNodeMath');mask.operation='GREATER_THAN';mask.inputs[1].default_value=.395;mask.location=(-224,405)
    nt.links.new(tex.outputs['Alpha'],mask.inputs[0]);nt.links.new(mask.outputs[0],nodes['Principled BSDF'].inputs['Alpha'])
    tips.use_backface_culling=False;tuft=addmat(tips)
    bm.normal_update();rng=np.random.default_rng(i+240)
    import math
    if i==12:
        img=next(n.image for n in me.materials[0].node_tree.nodes if n.type=='TEX_IMAGE' and 'BaseColor' in n.image.name)
        w,h=img.size
        raw=np.empty(w*h*4,'f');img.pixels.foreach_get(raw);raw=raw.reshape(h,w,4)
    def wool(f):
        if f.material_index or group[f.verts[0]]!=(1698 if i==12 else 0):return False
        c=f.calc_center_median()*1000
        x,y,z=c;r=math.hypot(x,y)
        if i==1:return z<49.8 and r>83
        if i==6:
            a,alt,d=here(6,np.array([c]))[0]
            if z>162:return True
            ellipse=math.hypot((a-2)/52.5,(alt+1)/25.7)
            return z<69 and r>87 and (ellipse>1.02 or d<-38)
        if z<220 or z>303:return False
        a,b=sum((l[uv].uv for l in f.loops),Vector((0,0)))/len(f.loops)
        return raw[int(b*h)%h,int(a*w)%w,2]>.347
    selected=[f for f in bm.faces if wool(f)]
    def project(v):
        x,y,z=mm(v)
        if i==12:
            s=1 if x>0 else -1
            X=x-s*(66+(z-258)*.37)+(7 if s>0 else 1.5)
            return math.atan2(X,-y-9)/tau*2,(z+x*.32*(-s))/115
        return math.atan2(x,-y)/tau*(2 if z>160 else 5),z/118
    rnd=[]
    for f in selected:
        f.material_index=slot;f.smooth=True
        coords=[project(l.vert) for l in f.loops]
        u=coords[0][0]
        for l,(a,b) in zip(f.loops,coords):
            reps=(2 if i==12 or mm(l.vert).z>160 else 5)
            l[uv].uv=(a+reps*round((u-a)/reps),b)
        rnd.append(f)
    if i==12:del raw
    weights=np.array([f.calc_area() for f in rnd])
    count={1:738,6:800,12:355}[i]
    for t in rng.choice(len(rnd),count,p=weights/weights.sum()):
        f=rnd[t];bar=rng.dirichlet(np.ones(len(f.verts)))
        org=sum((mm(v)*t for v,t in zip(f.verts,bar)),Vector())
        skinning=blend([(weight(v),t) for v,t in zip(f.verts,bar)])
        no=sum((v.normal*t for v,t in zip(f.verts,bar)),Vector()).normalized()
        rt=Vector((0,0,1)).cross(no).normalized()
        if rt.length<.8:rt=no.orthogonal().normalized()
        up=no.cross(rt);angle=rng.uniform(-1,1)
        axis=rt*cos(angle)+up*sin(angle);age=org.z>162
        length=rng.uniform(3.1,6.1) if abs(no.z)>.3 or age else rng.uniform(2.4,3.8)
        if i==6 and not age:
            x,h0,d=here(i,np.array([org]))[0]
            if d>-40 and math.hypot((x-2)/55.5,(h0+1)/27)<1.06:continue
        if i==6 and age:length+=2.3
        width=rng.uniform(2.2,4.25)
        base=org-no*1.3
        end=base+no*length+no.cross(axis)*rng.choice([-1.,1.])*rng.uniform(1.4,5.6)
        b=int(rng.integers(0,4));u=(b+.012)*.25;du=.244
        face([vert(pos+axis*width*s,skinning) for pos,s in [(base,-1),(base,1),(end,1),(end,-1)]],tuft,
             [(u,.01),(u+du,.01),(u+du,.99),(u,.99)])
    print('BOUCLE',i,len(selected),count,flush=True)
    if i==1:
        for prop in bpy.context.scene.objects:
            if not prop.name.startswith('ball') or prop.type!='MESH':continue
            body=bmesh.new();body.from_mesh(prop.data)
            ball=[f for f in body.faces if f.material_index==0]
            vs={v for f in ball for v in f.verts}
            pts=np.array([v.co for v in vs])
            center=Vector((pts.min(0)+pts.max(0))*.5)
            r=np.linalg.norm(pts-np.array(center),axis=1).mean()
            es=list({e for f in ball for e in f.edges})
            bmesh.ops.subdivide_edges(body,edges=es,cuts=1,use_grid_fill=True)
            for v in {v for f in body.faces if f.material_index==0 for v in f.verts}:
                v.co=center+(v.co-center).normalized()*r
            for f in body.faces:f.smooth=True
            body.normal_update();body.to_mesh(prop.data);body.free();prop.data.update()
