"""Parametric wool loops, cylindrical tangent frame and two-shell brilliant cut."""
from math import sin,cos,pi
import io
import numpy as np
from PIL import Image
from ornaments import Surface


def yarn_maps():
    # Each leg of a stitch is a twisted tube with independent depth and
    # occlusion. Wrap both columns across the longitudinal UV seam.
    size=768
    v,u=np.mgrid[:size,:size].astype(np.float32)
    u=(u+.5)*20/size
    v=(v+.5)*24/size
    row=np.floor(v)
    u+=.019*np.sin(v*2.7+np.sin(u*2*pi*.25))
    v+=.022*np.sin(u*pi*1.6+np.sin(v*1.91))
    x=u%1-.5
    y=v%1
    height=np.zeros_like(x)-2
    intensity=np.zeros_like(x)
    course=row.copy()
    rng=np.random.default_rng(129)
    # V-shaped stockinette, small links disappear under the stitch above.
    for dy in (-1,0,1):
        for sign in (-1,1):
            t=(y+dy+.12)/1.24
            h=np.clip(t,0.,1.)
            centre=.025+.45*h+.016*np.sin(2*pi*h)
            a=(sign*x-centre)/(.158+.027*np.sin(pi*h))
            d=a*a+((t-h)/.145)**2
            curve=np.sqrt(np.maximum(0,1-d))
            twist=2*pi*(3.25*h+.56*a+.051*np.sin(u*5))
            strands=.055*np.sin(twist)+.019*np.sin(2*twist)+.014*np.cos(twist*6)
            z=.63*curve+.29*np.sin(pi*h)+strands-np.minimum(1,d)*.21
            z-=np.maximum(0,d-1)
            win=z>height
            course=np.where(win,np.floor(v)-dy,course)
            intensity=np.where(win,.38+.45*curve+.20*np.sin(pi*h)+strands,intensity)
            height=np.maximum(z,height)
    # Ivory chevrons and a fine old-gold thread at each turned cuff.
    cuff=np.minimum(course,23-course)
    iv=(cuff==1)|((cuff==2)&(np.floor(u)%2==0))
    highlight=(cuff==3)&(np.floor(u)%2==1)
    # Small eight-point holiday stars, knitted one stitch at a time.
    col=np.floor(u).astype(int)%10
    pat=np.array([[int(c) for c in line] for line in (
        "0000100000","0100100100","0011111000","0010101000","1111011110",
        "0010101000","0011111000","0100100100","0000100000")])
    r=course.astype(int)-8
    star=(r>=0)&(r<9)&(pat[r.clip(0,8),col]>0)
    iv=iv|star
    highlight=highlight|((r==4)&(col==4))
    colour=np.where(iv[...,None],(232,215,170),(24,100,64))
    colour=np.where(highlight[...,None],(176,124,42),colour)
    fleck=rng.normal(0,.038,height.shape)
    rgb=colour*np.clip(intensity+fleck,.23,1.13)[...,None]
    # GLB tangent V increases with local +Z. Scale slopes to the wool relief.
    height+=fleck*.24
    du=np.roll(height,-1,1)-np.roll(height,1,1)
    dv=np.roll(height,-1,0)-np.roll(height,1,0)
    normal=np.stack((-2.7*du,-2.7*dv,np.ones_like(du)),axis=-1)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    for tex in (rgb,127.5*(1+normal)):
        buf=io.BytesIO()
        Image.fromarray(np.clip(tex,0,255).astype('uint8')).save(buf,format="PNG")
        yield buf.getvalue()


def wool_material(rig):
    doc=rig.doc
    start=len(doc.setdefault("textures",[]))
    images=doc.setdefault("images",[])
    for i,png in enumerate(yarn_maps()):
        images.append(dict(name=("JadeWool","YarnRelief")[i],mimeType="image/png",bufferView=rig.write(png)))
        doc["textures"].append(dict(source=len(images)-1))
    mat=dict(name="MAT_PineWool",pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.83,
        baseColorTexture=dict(index=start)),normalTexture=dict(index=start+1,scale=.96))
    doc["materials"].append(mat)
    return len(doc["materials"])-1

def knit(rig,attach):
    doc=rig.doc
    wool=wool_material(rig)
    pos=[];nor=[];uv=[];tangents=[];indices=[]
    sides=40
    for i in range(25):
        v=i/24
        r=15.6+.78*sin(pi*v)+.3*cos(4*pi*v)
        for j in range(sides+1):
            u=j/sides
            x=cos(u*2*pi);y=sin(u*2*pi)
            pos.append((60+x*r,-55+y*r,105+106*v))
            nor.append((x,y,0))
            tangents.append((-y,x,0,1))
            uv.append((u,v))
            if i>0 and j>0:
                k=len(pos)-1
                indices.extend((k-sides-2,k-sides-1,k,k,k-1,k-sides-2))
    attrs=dict(POSITION=rig.acc(np.array(pos)*.001,True),NORMAL=rig.acc(np.array(nor)),
               TANGENT=rig.acc(np.array(tangents)),TEXCOORD_0=rig.acc(np.array(uv)))
    prim=dict(attributes=attrs,indices=rig.acc(np.array(indices)),material=wool)
    doc["meshes"].append(dict(name="WoolWrap",primitives=[prim]))
    attach("WoolWrap",len(doc["meshes"])-1)


def jewel(rig,attach):
    # The two staggered crowns give genuine parallax. Hard split normals keep
    # adjacent kite facets distinct, including on mobile renderers without refraction.
    doc=rig.doc
    doc["extensionsUsed"]=["KHR_materials_clearcoat"]
    for outer in (False,True):
        gem=Surface()
        def ring(z,r,phase):
            return [(60+r*cos((i+phase)*pi/8),-55+r*sin((i+phase)*pi/8),z) for i in range(16)]
        if outer:
            girdle=ring(222.8,15.8,0)
            star=ring(230,12,.5)
            table=ring(233.9,7,0)
            palette=[(.78,.001,.007),(.37,.001,.012),(1,.055,.108),(.18,.0002,.003)]
        else:
            girdle=ring(221.8,14.9,.5)
            star=ring(227,11.9,0)
            table=ring(230,5.6,.5)
            palette=[(.024,.0002,.002),(.77,.0004,.018),(.18,.0001,.010),(1,.041,.085),(.073,.0001,.006)]
        def facet(a,b,c,k):
            tint=palette[k%len(palette)]
            gem.tris.append(tuple(gem.vertex(p,tint) for p in (a,b,c)))
        for i in range(16):
            j=(i+1)%16
            facet(girdle[i],girdle[j],star[i],i)
            facet(girdle[j],star[j],star[i],i+3)
            facet(star[i],star[j],table[j],i+1)
            facet(star[i],table[j],table[i],i+2)
            facet(table[i],table[j],(60,-55,233.9 if outer else 225),0 if outer else 3*i)
        name="RubyCrown" if outer else "RubyPavilion"
        index=gem.mesh(rig,name,.07 if outer else .43,.046 if outer else .145,
                       [.019,.0001,.0004] if outer else [.033,.0001,.003])
        mat=doc["materials"][-1]
        mat["doubleSided"]=False
        if outer:
            mat["alphaMode"]="BLEND"
            mat["pbrMetallicRoughness"]["baseColorFactor"]=[1,1,1,.32]
            mat["extensions"]={"KHR_materials_clearcoat":{"clearcoatFactor":1,"clearcoatRoughnessFactor":.042}}
        attach(name,index)
