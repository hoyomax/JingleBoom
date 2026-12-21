"""Procedural polar eye surface, eyelid palette and PBR response."""
import numpy as np,bpy,math
def rgb(code):
    return np.array(bytes.fromhex(code).hex() and list(bytes.fromhex(code)),np.float32)/255
def linear(a):return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def mix(a,b,m):
    w=np.array(m,dtype='f')[...,None]
    return a*(1-w)+b*w
def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)
def globe(style,r,ex,ey,aspect,N=512):
    v=(np.arange(N,dtype='f')+.5)/N
    x,y=np.meshgrid((v-.5)*2.115,(v-.5)*2.115)
    # Soft pearl whites, cool peripheral bounce and a warm lower reflected lobe.
    edge=smooth(.33,1.09,np.hypot(x,y))
    col=mix(rgb('fff7ea'),rgb('bfd1e0'),edge*.61)
    col=mix(col,rgb('927681'),.25*smooth(.1,1,y))
    u=(x-ex)/r;v=(y-ey)*aspect/r;d=np.hypot(u,v);a=np.arctan2(v,u)
    weave=np.sin(65*a+3*d)*.045+np.sin(97*a-2*d)*.025+np.cos(37*a+d)*.065
    if style=='spiral':
        # A red liquorice spiral with a dark centre, following the convex surface.
        k=d*2.38-a/(2*np.pi)
        stripe=smooth(.42,.58,np.cos(k*math.tau)*.5+.5)
        iris=mix(rgb('fff3d3'),rgb('ac1530'),stripe)
        iris=mix(iris,rgb('5b1024'),smooth(.13,.075,d))
        iris=mix(iris,rgb('7c1e36'),smooth(.90,.97,d))
    else:
        dark,light={'ice':('102442','4ec2d2'),'toffee':('481f29','e38d39'),'honey':('432334','ffab46')}[style]
        k=np.clip(.39-v*.52+weave+.15*np.cos(15*d),.04,1)
        iris=mix(rgb(dark),rgb(light),k)
        iris=mix(iris,rgb('1e1326'),smooth(.82,1,d))
        iris=mix(iris,rgb('100f20'),smooth(.675,.635,d))
        iris=mix(iris,rgb('476595'),.26*np.exp(-((v-.34)**2*14+u*u*2))*smooth(.68,.59,d))
        iris=mix(iris,rgb('fff1be'),.55*np.exp(-((d-.765)**2*1150+(a+1.6)**2*6)))
    col=mix(col,iris,smooth(1.02,.979,d))
    for dx,dy,sz in [(-.32,.38,.216),(.225,.17,.081)]:
        if style=='spiral':sz*=.76
        col=mix(col,rgb('ffffff'),smooth(sz+.021,sz-.02,np.hypot(u-dx,v-dy)))
    return col
def eye_material(styles,folder):
    n=sum(len(v[-1]) for v in styles);sz=512
    # Each 512px eye owns a square plus 128px for the lid, contour and inner edge.
    tex=np.ones((640*(n//2),1024,4),'f');orm=np.ones_like(tex);orm[:,:,2]=0
    coords=[]
    for idx,(code,lid,line,sty,r,high,low,eyes) in enumerate(styles):
        for side,(_,_,_,rw,rh,_,_,_,ex,ey) in enumerate(eyes):
            sy=idx*640;sx=side*512
            tex[sy:sy+512,sx:sx+512,:3]=linear(globe(sty,r,ex,ey,rh/rw))
            orm[sy:sy+512,sx:sx+512,1]=.205
            t=(np.arange(128,dtype='f')+.5)/128
            l=mix(rgb(line),rgb(lid),smooth(.15,.385,t))
            l=mix(l,rgb('ffedcc'),.19*np.exp(-90*(t-.39)**2))
            l=mix(l,rgb(line),.55*smooth(.51,.99,t))
            tex[sy+512:sy+640,sx:sx+512,:3]=linear(l[:,None,:])
            orm[sy+512:sy+640,sx:sx+512,1]=.29 if code in [1,5,7,9,10] else .53
            if code in [1,7]:orm[sy+512:sy+640,sx:sx+512,2]=.58
            coords.append((sx,sy,len(tex)))
    mat=bpy.data.materials.new('MAT_PorcelainEyes');mat.use_nodes=True
    nt=mat.node_tree;p=nt.nodes.get('Principled BSDF')
    p.inputs['Coat Weight'].default_value=.16;p.inputs['Coat Roughness'].default_value=.17
    p.inputs['Specular IOR Level'].default_value=.31
    p.inputs['IOR'].default_value=1.42
    for name,arr in [('Iris',tex),('EyeORM',orm)]:
        # Compute the shader textures in linear light and store portable 8-bit PNGs.
        path=folder/(name+'.png');im=bpy.data.images.new(name,width=arr.shape[1],height=arr.shape[0],float_buffer=True,alpha=False)
        if name=='EyeORM':im.colorspace_settings.name='Non-Color'
        im.pixels.foreach_set(arr.ravel());im.file_format='PNG';im.filepath_raw=str(path);im.save()
        baked=bpy.data.images.load(str(path),check_existing=False)
        if name=='EyeORM':baked.colorspace_settings.name='Non-Color'
        baked.pack();bpy.data.images.remove(im)
        n=nt.nodes.new('ShaderNodeTexImage');n.image=baked;n.location=(-680,250 if name=='Iris' else -120)
        if name=='Iris':nt.links.new(n.outputs['Color'],p.inputs['Base Color'])
        else:
            split=nt.nodes.new('ShaderNodeSeparateColor');split.location=(-360,-100);nt.links.new(n.outputs['Color'],split.inputs[0])
            nt.links.new(split.outputs[1],p.inputs['Roughness']);nt.links.new(split.outputs[2],p.inputs['Metallic'])
    return mat,coords
def finish(ob,i):
    # Retain each original packed atlas/UV. Use separate responses for snow, velvet,
    # glazed sugar, foil, cookie and lacquer. Do not varnish the entire model.
    for slot,mat in enumerate(ob.data.materials):
        tree=mat.node_tree;p=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        def setv(name,val):
            s=p.inputs[name]
            if not s.is_linked:s.default_value=val
        normal=next((n for n in tree.nodes if n.type=='NORMAL_MAP'),None)
        strength=[0,.64,.49,.68,.65,.48,.62,.62,.62,.48,.44,.86,.68][i]
        if normal:normal.inputs['Strength'].default_value=strength
        if slot==1:
            if i in [5,6]:
                setv('Roughness',.095 if i==5 else .12);setv('IOR',1.47 if i==5 else 1.31)
                setv('Coat Weight',.58);setv('Coat Roughness',.08)
                setv('Transmission Weight',.36 if i==5 else .5)
            continue
        response={1:(.04,.23,.08),2:(.09,.35,.09),3:(.02,.37,.18),4:(.05,.39,.04),5:(.27,.2,.045),6:(.04,.28,.17),7:(.11,.21,.145),8:(.12,.22,.09),9:(.47,.135,0),10:(.51,.125,0),11:(0,.32,.23),12:(.06,.26,.12)}
        coat,rough,sheen=response[i]
        setv('Coat Weight',coat);setv('Coat Roughness',rough);setv('Sheen Weight',sheen)
        setv('Sheen Roughness',.65);setv('Specular IOR Level',.37 if i in (2,3,4,6,11,12) else .46)
        setv('Subsurface Scale',.00082 if i in (2,4,12) else .00046)
        if i in [1,3]:setv('Emission Strength',1.48 if i==1 else 1.07)
        if i in [9,10]:setv('Subsurface Weight',.016 if i==9 else 0)

