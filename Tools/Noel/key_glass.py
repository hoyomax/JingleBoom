"""Rounded optical key stack. Profiles in mm; +Z faces the player."""
import io
import numpy as np
from math import pi,cos,sin
from PIL import Image, ImageDraw

# The same centreline and pitch are used by NoelOptics in the player.
HALF, BEND, COUNT = 66., 13.5, 36
RUN = HALF-BEND
PITCH = (2*RUN+BEND*pi/2)/(COUNT//4)
SEAT = 35.77
LABEL = 36.45
PIVOT = [0, -.0625, .0446]
INNER = 52.05
FACE = 55.334


def diode(j):
    side,cell=divmod(j,COUNT//4)
    arc=(cell+.5)*PITCH-BEND*pi/4
    turn=min(pi/2,max(0,arc-2*RUN)/BEND)
    if arc<0:turn=arc/BEND
    x=np.clip(arc,0,2*RUN)-RUN+BEND*sin(turn)
    y=RUN+BEND*cos(turn)
    c,s=cos(side*pi/2),sin(side*pi/2)
    a=side*pi/2+turn
    return np.array([x*c+y*s,y*c-x*s]),np.array([cos(a),-sin(a)]),np.array([sin(a),cos(a)])


def lens_mask(path):
    # Smooth, compact support. Both RGB and alpha are zero well before UV=0/1
    # so filtering either a wrapped or clamped additive sampler cannot reveal a tile.
    y,x=np.mgrid[-63.5:64,-63.5:64]/64
    r=np.hypot(x,y)
    shoulder=np.clip((.955-r)/.49,0,1)
    v=(.72*np.exp(-2.65*r*r)+.28*np.exp(-9*(x**4+y**4)))*shoulder**2*(3-2*shoulder)
    die=np.clip((1.18-((x/.429)**6+(y/.366)**6)**(1/6))/.38,0,1)
    die=die*die*(3-2*die)
    rgb=np.stack([v*.27,v*.27,v*.27],axis=2)
    rgb+=die[:,:,None]*(1-rgb)
    rgba=np.dstack([np.sqrt(rgb),np.clip(v*3.4,0,1)])
    Image.fromarray(np.rint(255*rgba).astype('u1')).save(path)


def sand_mask(path):
    # A fleck of gold leaf with a tight specular core and a much dimmer amber skirt.
    y,x=np.mgrid[-63.5:64,-63.5:64]/64
    r=x*x+y*y
    a=x+.24*y
    v=np.clip(.22*np.exp(-5.8*r)+1.64*np.exp(-21*a*a-13*y*y)
              +.43*np.exp(-360*a*a-6*y*y)+.42*np.exp(-5*x*x-310*y*y),0,1)
    v*=np.clip((.85-r)/.31,0,1)
    rgb=np.stack([v,v**1.34,v**1.8],axis=2)
    Image.fromarray(np.rint(255*np.dstack([np.sqrt(rgb),np.clip(v*4,0,1)])).astype('u1')).save(path)


def flex_maps(rig):
    # One repeating flexible-circuit cell. The conductor, solder pads and
    # low-value ballast stay dark enough to read between the raised emitters.
    w,h=256,160
    y,x=np.mgrid[0:h,0:w]
    dx,dy=abs(x+.5-w/2),abs(y+.5-h/2)
    def texture(name,base,hot):
        beam=np.exp(-((dx/86)**2+(dy/58)**2))
        rgb=(np.array(base)+(np.array(hot)-base)*beam[:,:,None])
        img=Image.fromarray(rgb.astype('u1'))
        draw=ImageDraw.Draw(img)
        lit=name.endswith("Light")
        for a in (0,146):
            draw.rectangle((0,a,255,a+13),fill='#f39711' if lit else '#ffcc63')
            draw.line((0,a+7,255,a+7),fill='#fff19c' if lit else '#fff7c0',width=3)
        for a in (28,129):
            draw.line((0,a,255,a),fill='#be6608' if lit else '#a44b10',width=3)
        for a in (58,174):
            draw.rounded_rectangle((a,48,a+23,111),5,fill='#ffe558' if lit else '#ffe1ab')
            draw.line((a+10,50,a+10,110),fill='#ffa812' if lit else '#ad621a',width=3)
        for a in (-17,239):
            draw.rounded_rectangle((a,66,a+33,94),4,fill='#9a4e09' if lit else '#ffdc87')
            draw.rectangle((a+7,66,a+26,94),fill='#3c1704' if lit else '#592907')
            draw.line((a+12,75,a+21,75),fill='#894109' if lit else '#ce9a53',width=3)
        draw.rounded_rectangle((68,29,187,130),13,fill='#ffae1a' if lit else '#ad560f')
        draw.rounded_rectangle((71,32,184,127),11,fill='#ffec89' if lit else '#fff5ce')
        if lit:img=img.convert("L").convert("RGB")
        else:
            # The metallic contacts keep their copper finish under tinted silicone.
            img=Image.blend(img,img.convert("L").convert("RGB"),.69)
        binary=io.BytesIO()
        img.save(binary,format='PNG')
        doc=rig.doc
        doc["images"].append(dict(name=name,mimeType="image/png",bufferView=rig.write(binary.getvalue())))
        doc["textures"].append(dict(source=len(doc["images"])-1,sampler=0))
        return {"index":len(doc["textures"])-1}
    return texture("NoelFlexCopper",[134,123,117],[241,230,220]),texture("NoelFlexLight",[177,177,177],[255,255,255])


def glass_maps():
    # A single metric UV projection crosses the crown, bevel and skirt.
    # The transition is diffuse and uneven, with a polished 84 mm viewing area.
    rng=np.random.default_rng(122109)
    size=1024
    k=168/size
    def patch(n):
        data=rng.random((n,n)).astype("f")
        return np.asarray(Image.fromarray(data).resize((size,size),Image.Resampling.BICUBIC)).clip(0,1)
    def smooth(a):
        t=np.clip(a,0,1)
        return t*t*(3-2*t)
    y,x=np.mgrid[0:size,0:size].astype('f')
    x=(x+.5-size*.5)*k
    y=(y+.5-size*.5)*k
    dx=np.abs(x)-54.85
    dy=np.abs(y)-54.85
    d=np.hypot(np.maximum(dx,0),np.maximum(dy,0))+np.minimum(np.maximum(dx,dy),0)-13.1
    cloudy=.43*patch(12)+.31*patch(33)+.18*patch(61)+.08*patch(118)
    fleck=.54*patch(214)+.46*rng.random((size,size))
    worn=d+9*(cloudy-.5)+1.5*(fleck-.5)
    fade=smooth((worn+24)/26)
    rim=np.exp(-((worn-2.8)/5.3)**2)
    step=.8*np.exp(-((worn-10)/2.1)**2)
    scratch=Image.new("L",(2*size,2*size))
    pen=ImageDraw.Draw(scratch)
    for _ in range(4700):
        side=int(rng.integers(4))
        lateral=rng.uniform(-78,78)
        offset=rng.normal(63.8,7.9)
        x0,y0=[(lateral,offset),(-offset,lateral),(lateral,-offset),(offset,lateral)][side]
        theta=side*pi/2+rng.normal(0,.49 if rng.random()<.78 else 1.37)
        length=min(19.,rng.exponential(2.35)+.18)
        curvature=rng.normal(0,.05)*length
        intensity=rng.uniform(64,239)
        width=2 if rng.random()<.22 else 1
        def xy(t):
            run=length*t
            bend=curvature*(1-4*(t-.5)**2)
            return (size+2*(x0+run*cos(theta)+bend*sin(theta))/k,
                    size+2*(y0+run*sin(theta)-bend*cos(theta))/k)
        for j in range(5):
            pen.line([xy(j/5),xy((j+1)/5)],fill=int(intensity*sin(pi*(j+.5)/5)),width=width)
    scratch=np.asarray(scratch.resize((size,size),Image.Resampling.LANCZOS))/255.
    exposure=fade*(.44+.48*rim+.28*step)
    grain=smooth((fleck-.65)*4.8)
    scuff=np.clip(exposure*((.18+.65*cloudy)*grain+.62*scratch)+fade*scratch,0,1)
    polish=.45*rim+.24*step
    veil=fade*(.037+.065*cloudy+.026*fleck)+.071*polish
    alpha=np.clip(.004+veil+.225*scuff,.004,.32)
    # The inside wall samples the clean centre. A separate roughness channel keeps
    # the fine brushed haze in reflections without painting grey over the decal.
    lum=np.clip(.79+.15*fade+.07*scuff,0,1)
    base=np.stack([lum,.911+.06*fade,.985-.08*scuff,alpha/.32],axis=2)
    rough=.038+fade*(.033+.098*cloudy+.024*fleck)+.39*scuff
    orm=np.stack([np.ones_like(d),rough,np.full_like(d,.048)],axis=2)
    return png(base),png(orm)


def png(data):
    binary=io.BytesIO()
    Image.fromarray(np.rint(255*np.clip(data,0,1)).astype("u1")).save(binary,format="PNG")
    return binary.getvalue()


def crystal(rig):
    base,rough=glass_maps()
    doc=rig.doc
    for label,data in (("NoelCrystalRim",base),("NoelCrystalScuff",rough)):
        doc["images"].append(dict(name=label,mimeType="image/png",bufferView=rig.write(data)))
        doc["textures"].append(dict(source=len(doc["images"])-1,sampler=1))
    for slot in (21,22):
        m=doc["materials"][rig.mats[slot]]
        m["pbrMetallicRoughness"]=dict(baseColorTexture={"index":len(doc["textures"])-2},
            metallicRoughnessTexture={"index":len(doc["textures"])-1},
            baseColorFactor=[1,1,1,.32],roughnessFactor=1,metallicFactor=1)
        m["extensions"]["KHR_materials_clearcoat"].update(clearcoatFactor=.55,clearcoatRoughnessFactor=.048)


def strip(rig):
    doc=rig.doc
    def primitive(name,p,n,uv,ids,**mat):
        doc["materials"].append(dict(name=name,**mat))
        attr=dict(POSITION=rig.acc(np.array(p)*.001,True),NORMAL=rig.acc(np.array(n)))
        if uv:attr["TEXCOORD_0"]=rig.acc(np.array(uv))
        return dict(attributes=attr,indices=rig.acc(np.array(ids)),material=len(doc["materials"])-1)
    p=[];n=[];uv=[];ids=[]
    # Cross-section of a silicone encapsulated flex board with rolled shoulders.
    # Use arc length for UVs so the white squares never slide on the rounded bends.
    for j in range(21):
        q,t=divmod(j,5)
        a=q*pi/2+t*pi/8
        mid=(np.array([cos(q*pi/2)-sin(q*pi/2),cos(q*pi/2)+sin(q*pi/2)])*RUN)
        # Counter-clockwise, starting at the right edge of the top-right bend.
        normal=np.array([cos(a),sin(a)])
        u=(q*9+(t-2)*BEND*pi/8/PITCH)
        for k,(off,z,tilt,v) in enumerate([(-4.7,SEAT,-1.47,0),(-4.25,39,-.32,.035),
                                             (4.25,39,.32,.965),(4.7,SEAT,1.47,1)]):
            p.append([*(mid+(BEND+off)*normal),z])
            n.append([*(sin(tilt)*normal),cos(tilt)])
            uv.append([u,v])
            b=len(p)-1
            if j and k:ids.extend([b-5,b-4,b,b,b-1,b-5])
    copper,light=flex_maps(rig)
    def coat(strength):
        return {"KHR_materials_emissive_strength":{"emissiveStrength":strength},
                "KHR_materials_clearcoat":{"clearcoatFactor":1,"clearcoatRoughnessFactor":.082}}
    board=primitive("NoelAmberFlex",p,n,uv,ids,emissiveTexture=light,emissiveFactor=[.92,.86,.13],
        pbrMetallicRoughness=dict(baseColorTexture=copper,metallicFactor=.33,roughnessFactor=.24),
        extensions=coat(.96))
    p=[];n=[];ids=[]
    for j in range(COUNT):
        mid,tangent,normal=diode(j)
        b=len(p)
        for k,(x,y) in enumerate([(-1,-1),(1,-1),(1,1),(-1,1)]):
            p.append([*(mid+x*2.67*tangent+y*2.26*normal),38.99])
            v=np.array([*(.42*(x*tangent+y*normal)),1])
            n.append(v/np.linalg.norm(v))
            ids.extend([b+k,b+(k+1)%4,b+4])
        p.append([*mid,40.02]);n.append([0,0,1])
    dies=primitive("NoelWarmSMD",p,n,None,ids,emissiveFactor=[1,.52,.085],
        pbrMetallicRoughness=dict(baseColorFactor=[.47,.24,.037,1],metallicFactor=.01,roughnessFactor=.18),
        extensions=coat(1.02))
    rig.led_templates=doc["materials"][-2:]
    del doc["materials"][-2:]
    return [board,dies]


# Controller order, not projectile ID. Shared geometry and UVs, one colour recipe
# per item. The moving white-hot die in NoelLights adds on top of these colours.
PALETTE = [
    ("Snowman",   "91E7FF"), ("Pine",       "22EF89"), ("Reindeer", "FFAD38"),
    ("Clock",     "25D5EA"), ("Beret",      "F3385D"), ("Gingerbread","FF792D"),
    ("Peppermint","FF3147"), ("Ice",        "589DFF"), ("Surprise", "FF3353"),
    ("Apple",     "FF4022"), ("Bauble",     "E61537"), ("Stocking", "C91A28"),
    ("Chimney",   "D54E31"), ("Snowball",   "D9EBFF"), ("Pig",      "FFDB3A"),
    ("Coal",      "AC364D"), ("Cookie",     "FF9057"), ("Roast",    "FF6519")
]


def add_strip(rig,parent,i):
    from copy import deepcopy
    name,hexval=PALETTE[i]
    assert rig.nodes[parent]["name"]=="CTRL_Press_%02d_%s"%(i+1,name)
    hue=(np.array(list(bytes.fromhex(hexval)))/255)**2.2
    # Duplicate only the material references. Every controller points at the
    # same index and vertex buffers, including all 648 raised SMD windows.
    doc=rig.doc
    prims=deepcopy(rig.strip)
    # Several presents are red. Keep the emitters true to the fabric, and
    # sample the flex from its trim: candy, ribbon, brass, pine, chimney, coal.
    accents={"Beret":"FF5484","Peppermint":"FFEADA","Surprise":"FF9742",
             "Bauble":"FFBC29","Stocking":"199762","Chimney":"B34120","Coal":"55435F"}
    flex=(np.array(list(bytes.fromhex(accents.get(name,hexval))))/255)**2.2
    for j,prim in enumerate(prims):
        material=deepcopy(rig.led_templates[j])
        material["name"]+="_"+name
        pbr=material["pbrMetallicRoughness"]
        tint=hue if j else flex
        pbr["baseColorFactor"]=[*(.044+tint*(.41 if j else .56)),1]
        material["emissiveFactor"]=(.008+.992*tint).tolist()
        prim["material"]=len(doc["materials"])
        doc["materials"].append(material)
    mesh=len(doc["meshes"])
    doc["meshes"].append(dict(name="NoelFlex_"+name,primitives=prims))
    a=(i-2)*pi/18
    rig.node(dict(name="NoelLED_%02d"%(i+1),mesh=mesh,rotation=[sin(a),0,0,cos(a)]),parent)


def syrup_albedo():
    """Optical depth through amber syrup, indexed by section rather than liquid height."""
    h,w=256,512
    y,x=np.mgrid[0:h,0:w]
    x=(x+.5)/w*2-1
    y=(y+.5)/h*14
    # A warm, darker foot, a translucent heart, a convex lip with a bright
    # caustic below it and a thin chestnut line under the reflected light.
    swatch=np.array([
        [116,39,4],[181,62,5],[246,127,4],[255,166,12],[235,110,5],
        [240,111,4],[255,161,6],[255,209,54],[180,54,2],[254,147,8],
        [255,229,124],[249,153,10],[208,92,1],[113,42,3],[116,39,4]
    ])/255
    rgb=np.stack([np.interp(y,np.arange(15),q) for q in swatch.T],axis=2)
    light=np.exp(-((abs(x)-.965)/.024)**2)
    film=np.sin(x*6+.4*y)+.43*np.sin(x*18-y*.84)
    rgb*=1+.045*film[:,:,None]
    rgb+=(np.array([1,.85,.25])-rgb)*(.76*light[:,:,None])
    # Fresnel-like edge and a second softer return inside the wetted wall.
    bank=np.exp(-((abs(x)-.912)/.055)**2)
    rgb*=1-.34*bank[:,:,None]
    lip=.46*np.exp(-((y-6.5)/.21)**2) +.58*np.exp(-((y-2.47)/.22)**2)
    rgb+=(np.array([1,.92,.56])-rgb)*lip[:,:,None]
    return png(rgb)


def air_map():
    # Reflective crescent, dark underside and two pinpoints around a clear core.
    y,x=np.mgrid[-63.5:64,-63.5:64]/64
    r=np.hypot(x,y)
    top=np.clip(.5-.56*y-.29*x,0,1)
    arc=np.exp(-((r-.742)/.088)**2)*(.36+.60*top)
    dot=np.exp(-((x+.27)**2+(y+.46)**2)/.022)+.65*np.exp(-((x-.38)**2+(y-.42)**2)/.012)
    # A thin solid band at the left is reserved for the meniscus highlights.
    a=np.clip(arc+.99*dot,0,1)
    rgb=np.clip(.043+top**3+.90*dot,0,1)
    a[:,:3]=1
    rgb[:,:3]=1
    return png(np.stack([rgb,rgb,rgb,a],axis=2))


def jelly(rig):
    """Four position targets for a fixed base, shallow pool and two advancing waves.
    The tiny bubbles have independent centres. Their diameter is not a fraction
    of the fluid height once they have emerged from the first shallow pool.
    """
    doc=rig.doc
    doc["images"].append(dict(name="NoelSyrupAir",mimeType="image/png",bufferView=rig.write(air_map())))
    doc["textures"].append(dict(source=len(doc["images"])-1,sampler=1))
    glints=doc["materials"][rig.mats[18]]
    glints["alphaMode"]="BLEND"
    tex=dict(index=len(doc["textures"])-1)
    glints["emissiveTexture"]=tex
    glints["pbrMetallicRoughness"].update(baseColorTexture=tex,baseColorFactor=[1,.88,.61,1])
    count=24
    # More columns at the curved corners. Distances below are millimetres.
    ts=np.sin(np.linspace(-pi/2,pi/2,count+1))
    def cap(t):
        return 8-np.sqrt(max(0,64-max(0,62.5*abs(t)-54.5)**2))
    def crown(t,mode):
        full=124.0-cap(t)+1.56*abs(t)**8
        if mode in (1,2):return 16+1.56*abs(t)**8
        if mode>=3:
            u=t if mode==3 else -t
            full+=(4.3*sin(3.95*u+.32)+1.48*sin(7.55*u-1.27))*(1-t*t)
        return full
    def section(t,mode):
        b=cap(t)
        h=crown(t,mode)
        z=5.8-.65*t*t-.94*abs(t)**14
        q=b+min(3.,(h-b)*.32)
        # The rows up to the bottom fillet are stationary at every water level.
        return [(b+.66,-3.88,-.44,-.90),(b,-2.51,-1,0),
                (b+.3,z-2.83,-.89,.46),(b+1.35,z-.59,-.42,.91),
                (q,z-.09,-.05,1),(q+(h-q-4.2)*.39,z,0,1),
                (h-4.2,z+.08,.07,1),(h-2.48,z+.34,.23,.97),
                (h-1.34,z+.27,.53,.85),(h-.39,z-.56,.91,.42),
                (h,z-2.44,1,.03),(h-.32,-2.11,.97,-.24),
                (h-1.62,-3.88,.36,-.93),(b+2.4,-3.88,0,-1)]
    def generate(mode):
        vertices=[];normals=[];uv=[];rgba=[];ids=[]
        def vertex(t,y,z,n,st,col):
            # Dry -> shallow pool changes only the first 16 mm. The exterior
            # vertical sides and the whole bottom contact curve remain anchored.
            if mode==2:
                y=cap(t)+.002*(y-cap(t))
            vertices.append([62.5*t,y,z])
            normals.append(np.array(n)/np.linalg.norm(n))
            uv.append(st);rgba.append(col)
        for t in ts:
            rows=section(t,mode)
            m=len(rows)
            for j,(y,z,ny,nz) in enumerate(rows):
                nx=t*(.018+.48*abs(t)**15)
                a=[.66,.84,.99,.84,.84,.74,.82,.96,1,1,.92,.84,.33,.31][j]
                vertex(t,y,z,[nx,ny,nz],[.5+.499*t,j/m],[1,1,1,a])
        body_n=len(vertices)
        for i in range(count):
            for j in range(m):
                a=i*m+j;b=i*m+(j+1)%m
                ids.extend([a,a+m,b,b,a+m,b+m])
        for i in (0,count):
            for j in range(1,m-1):
                # Fan from the rear lip. The foot and the back include collinear
                # points, so a fan from vertex zero folds over at low fill.
                tri=[i*m+11,i*m+(11+j)%m,i*m+(12+j)%m]
                ids.extend(tri if not i else tri[::-1])
        body_i=len(ids)
        def band(lo,hi,steps,width,row,dy,alpha):
            for j,t in enumerate(np.linspace(lo,hi,steps+1)):
                y,z,_,_=section(t,mode)[row]
                f=max(0,sin(pi*j/steps))**.55
                w=width*(.08+.92*f)*(.82+.18*cos(19*t))
                a=len(vertices)-body_n
                for side in (-1,1):
                    vertex(t,y+dy+side*w,z+.31,[0,.18,.98],[.011,.58],[1,.92,.69,alpha*f])
                if j:ids.extend([a-2,a,a-1,a-1,a,a+1])
        band(-.98,-.67,8,.48,8,.36,.94)
        band(-.65,.39,19,.33,8,.36,.86)
        band(.48,.96,11,.54,8,.36,.94)
        band(-.91,-.29,14,.23,6,-.40,.54)
        band(.49,.86,12,.18,6,-.40,.62)
        band(-.92,.9,18,.33,3,.08,.69)
        for sign in (-1,1):
            for j in range(13):
                f=j/12
                t=sign*(.965-.014*sin(f*pi))
                z=section(t,mode)[4][1]+.54
                y=cap(t)+2.3+f*(crown(t,mode)-cap(t)-6.2)
                a=len(vertices)-body_n
                for q in (-1,1):
                    vertex(t+q*.0038*(.05+.95*sin(f*pi)),y,z,[.38*sign,0,.92],
                           [.011,.5],[1,.82,.45,.66*sin(pi*f)**.7])
                if j:ids.extend([a-2,a,a-1,a-1,a,a+1])
        # A few trapped bubbles rise with the advancing column at different rates.
        air=[(-.86,.87,1.95),(-.81,.82,.72),(-.74,.89,1.17),(-.64,.44,.84),
             (-.86,.18,1.31),(-.37,.26,1.01),(-.30,.73,.71),(.64,.79,1.87),
             (.73,.86,1.18),(.80,.82,.65),(.91,.33,1.48),(.89,.38,.65),
             (.42,.21,1.04),(.48,.15,.53),(.02,.37,.67),(.22,.90,.79),
             (-.88,.56,.85),(.66,.50,1.26),(-.71,.13,.52),(-.24,.95,1.05)]
        for t,ratio,radius in air:
            h=crown(t,mode)
            b=cap(t)
            mid=b+3.35+(h-b-7.4)*ratio
            z=6.35-.65*t*t-.94*abs(t)**14
            a=len(vertices)-body_n
            for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                vertex(t+dx*radius/62.5,mid+dy*radius,z,[0,0,1],
                       [.51+.466*dx,.5-.48*dy],[1,.92,.73,.79])
            ids.extend([a,a+1,a+2,a,a+2,a+3])
        return (np.array(vertices)*.001,np.array(normals),np.array(uv),np.array(rgba),
                np.array(ids),body_n,body_i)
    pos,n,uv,col,ids,bn,bi=generate(0)
    deltas=[generate(j)[0]-pos for j in range(1,5)]
    primitives=[]
    for material,vertices,indices in ((17,slice(0,bn),ids[:bi]),(18,slice(bn,None),ids[bi:])):
        attrs=dict(POSITION=rig.acc(pos[vertices],True),NORMAL=rig.acc(n[vertices]),
                   TEXCOORD_0=rig.acc(uv[vertices]),COLOR_0=rig.acc(col[vertices]))
        targets=[dict(POSITION=rig.acc(delta[vertices],True)) for delta in deltas]
        primitives.append(dict(attributes=attrs,indices=rig.acc(indices),material=rig.mats[material],
                               targets=targets))
    doc["meshes"].append(dict(name="HoneyLens",primitives=primitives,weights=[0,0,0,0],
        extras=dict(targetNames=["Pool","Dry","SurgeL","SurgeR"])))
    return len(doc["meshes"])-1


# Half-width, corner radius and depth (mm), longitudinal UV, normal tilt.
# Only change the cross-section near a crease. Long straight edges stay unsplit.
KEY_PROFILES={
    19:[(76.57,13,5.03,.02,-10),(81.05,17,29.62,.333,0)],
    3:[(81.05,17,29.62,.333,0),(79.6,15.8,33.72,.54,39),
       (76.20,13.2,SEAT,.74,88),(70.98,12.8,SEAT,.96,90)],
    20:[(70.98,12.8,SEAT,0,90)],
    # Return inside the cavity, flat mounting lip, sloping wall and the polished crown.
    21:[(67.45,12.8,INNER,0,202),(74.5,15.2,SEAT,.19,203),None,
        (79.9,16.8,SEAT,.22,0),(79.9,16.8,39.35,.32,43),
        (76.2,15.7,39.35,.46,63),(70.62,14.2,53.78,.86,43),(67.95,13.1,FACE,.96,88)],
    22:[(67.95,13.1,FACE,0,90)]
}
BED_PROFILES={
    26:[(95.02,19,525.40,.02,0),(93.90,18,549.30,.46,6)],
    3:[(93.9,18,549.30,.46,6),(93.20,17,550.63,.50,54),
       (91.48,16,551.16,.57,88),(81.6,13.2,551.67,.96,90)],
    27:[(81.6,13.2,551.67,0,90)]
}


def bevel(name,material):
    import re
    bed=name=="SM_Keybeds"
    if not bed and not re.match(r"SM_[0-9][0-9]_",name):return
    profile=(BED_PROFILES if bed else KEY_PROFILES).get(material)
    if not profile:return
    vertices=[];normals=[];uv=[];ids=[]
    cap=len(profile)==1
    corners=4 if bed else 5
    n=4*corners
    for index in (range(18) if bed else [int(name[3:5])-1]):
        a=(index-2)*pi/9
        c,s=cos(a),sin(a)
        base=len(vertices)
        for band,row in enumerate(profile):
            if row is None:continue
            width,r,z,u,tilt=row
            h=min(width,z*.176327-.7) if bed else width
            bank=tilt*pi/180
            for j in range(n if cap else n+1):
                corner=(j%n)//corners
                theta=(corner+(j%corners)/(corners-1))*pi/2
                nx,ny=cos(theta),sin(theta)
                x=(width-r)*(1 if corner in (0,3) else -1)+r*nx
                y=(h-r)*(1 if corner in (0,1) else -1)+r*ny
                vertices.append([x,y*c-z*s,y*s+z*c])
                normals.append([nx*cos(bank),ny*cos(bank)*c-sin(bank)*s,
                                ny*cos(bank)*s+sin(bank)*c])
                if cap:
                    uv.append([.5+x/168,.5-y/168] if material==22 else [.5+.5*x/width,.5-.5*y/h])
                else:
                    if material==21:
                        # The sidewall, bevel and polished face sample a continuous
                        # projection. Unfold only the vertical skirt, hidden at the seat.
                        dx=2.75 if band==3 else 0
                        uv.append([.5+(x+nx*dx)/168,.5-(y+ny*dx)/168] if band>=3 else [.5,.5])
                    else:uv.append([u,1-2*j/n])
                    if band and profile[band-1] is not None and j:
                        k=len(vertices)-1
                        ids.extend([k-n-2,k-n-1,k,k,k-1,k-n-2])
        if not bed and material==22:
            # Use the same optically clear coating on both faces. The cool
            # edge tint is confined to the bevel, never over the printed art.
            start=len(vertices)
            w,r,depth,_,_=KEY_PROFILES[21][0]
            for j in range(n):
                q,b=divmod(j,corners)
                a=(q+b/(corners-1))*pi/2
                x=(w-r)*(1 if q in (0,3) else -1)+r*cos(a)
                y=(w-r)*(1 if q<2 else -1)+r*sin(a)
                vertices.append([x,y*c-depth*s,y*s+depth*c])
                normals.append([0,s,-c])
                uv.append([.5,.5])
            for j in range(1,n-1):ids.extend([start,start+j+1,start+j])
        if cap:
            for j in range(1,n-1):ids.extend([base,base+j,base+j+1])
    return np.array(vertices)*.001,np.array(normals),np.array(uv),np.array(ids)
