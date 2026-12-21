"""Indexed shared glTF ornaments in millimetres. The suspension axes point down at rest."""
from math import pi, sin, cos
import numpy as np


class Surface:
    def __init__(self):
        self.v, self.c, self.tris = [], [], []

    def vertex(self, xyz, colour):
        self.v.append(xyz)
        self.c.append(colour)
        return len(self.v)-1

    def join(self, a, b, loop=True, flip=False):
        for i in range(0 if loop else 1, len(a)):
            for tri in ((a[i-1],a[i],b[i]), (a[i-1],b[i],b[i-1])):
                self.tris.append(tri[::-1] if flip else tri)

    def lathe(self, profile, segments=10, scale=(1,1,1), offset=(0,0,0)):
        # Traverse the profile from crown to lip, then back up the cavity.
        prev = None
        for y,r,colour in profile:
            row = []
            for j in range(segments):
                u = j*2*pi/segments
                xyz = (offset[0]+r*cos(u)*scale[0],offset[1]+y*scale[1],offset[2]+r*sin(u)*scale[2])
                row.append(self.vertex(xyz,colour))
            if prev:self.join(prev,row)
            prev = row

    def mesh(self,rig,label,metal,rough,emission):
        pos = np.array(self.v)*.001
        ids = np.array(self.tris)
        a,b,c = pos[ids].transpose(1,0,2)
        normals = np.cross(b-a,c-a)
        size = np.linalg.norm(normals,axis=1)
        assert size.min()>1e-10
        vnorm = np.zeros_like(pos)
        for corner in ids.T:
            np.add.at(vnorm,corner,normals/size[:,None])
        vnorm /= np.linalg.norm(vnorm,axis=1)[:,None]
        if hasattr(self,"override"):
            for i,n in enumerate(self.override):
                if n is not None:vnorm[i]=n
        attr=dict(POSITION=rig.acc(pos,True),NORMAL=rig.acc(vnorm),COLOR_0=rig.acc(np.array(self.c)))
        materials = rig.doc["materials"]
        materials.append(dict(name=label,doubleSided=True,emissiveFactor=emission,
            pbrMetallicRoughness=dict(metallicFactor=metal,roughnessFactor=rough)))
        p = dict(attributes=attr,indices=rig.acc(ids.ravel()),material=len(materials)-1)
        rig.doc["meshes"].append(dict(name=label,primitives=[p]))
        return len(rig.doc["meshes"])-1


def build(rig):
    red, shade, pink = (.74,.012,.026),(.24,.004,.009),(1,.115,.068)
    brass, gold, edge, dark = (.51,.19,.017),(.98,.48,.052),(1,.79,.295),(.19,.046,.006)
    bow = Surface()
    # A continuous bias-cut band returns through the knot on each side.
    # A pinched neck, broad folded rim and open underside keep the silhouette
    # hollow. All values are millimetres in the hanger's rest pose.
    crimson=(.52,.009,.026);darkred=(.163,.002,.010);ruby=(.71,.025,.052)
    thread=(.875,.20,.108);rose=(.85,.052,.058)
    woven=[]
    for side in (-1,1):
        prev=None
        for j in range(15):
            a=2*pi*j/14
            d=.5-.5*cos(a)
            arch=sin(a)
            cx=4.4+28.5*d-3.05*arch
            cy=1+13.3*d+6.45*arch+1.2*side*d
            cz=-1+10.85*arch*d**.27-1.9*d
            row=[]
            for u in (-1,-.92,-.52,-.06,.52,.92,1):
                woven.append((j/4,(u+1)/2))
                width=3.75+6.6*d**.54
                pleat=(1-d)**1.30*sin(2.8*pi*u+.37)*2.4
                sweep=u*width
                roll=.49+.79*cos(a)+.26*arch
                # The return and outward run exchange bright and shaded faces.
                front=.5+.5*arch
                tone=np.array(darkred)*(1-front)+np.array(ruby)*front
                tone*=.84+.17*cos(3*pi*u-1.8*d)
                if abs(u)==1:tone=thread
                elif abs(u)>.9:tone=(.39,.009,.017)
                row.append(bow.vertex((side*(cx-.39*sweep*cos(roll)+.65*pleat),
                    cy+.90*sweep*cos(roll)+.62*pleat+.73*(1-u*u)*d,
                    cz+sweep*sin(roll)+pleat+1.4*(1-u*u)*arch),tone))
            if prev:bow.join(prev,row,False,side<0)
            prev=row
        # Raglan folds transition into bias-cut tails with a notched tip.
        prev=None
        for j in range(9):
            t=j/8
            row=[]
            for u in (-1,-.9,-.34,0,.90,1):
                woven.append((2*t,(u+1)/2))
                w=3.2+5.35*t**.62
                ripple=sin(t*5.6+.59*side)
                col=thread if abs(u)==1 else (darkred if abs(u)>.8 else crimson if u==0 else ruby)
                row.append(bow.vertex((side*(4.3+25*t+4.8*sin(t*pi)+w*u),
                    -1.5-37.5*t+(.32*t*u*w)+ (8.8*(1-abs(u)) if j==8 else 0),
                    -3.1+4.1*ripple+u*w*(.61*ripple+.2)+1.3*sin(4.6*u+t)),col))
            if prev:bow.join(prev,row,False,side>0)
            prev=row
    # Wrapped centre, with two gathers at the edges of the satin.
    bow.lathe([(6,.8,darkred),(5.6,5.8,crimson),(3.9,6.74,ruby),
               (.6,6.18,crimson),(-3.7,6.9,ruby),(-5.6,5.3,crimson),
               (-6.4,.4,darkred)],6,(1,1,1.24))
    woven.extend((j/6,i/6) for i in range(7) for j in range(6))
    # A single physical bell shell with a stepped shoulder, gold belt, rolled
    # rim, shaded inside and a separate suspended striker within the cavity.
    bell = Surface()
    bell.lathe([(0,2,brass),(-9,2,gold),(-10,5,edge),(-13,6,brass),
        (-14,10,gold),(-17,15,edge),(-22,18,gold),(-32,19,brass),
        (-36,21,gold),(-39,24,edge),(-41,26,brass),(-43,27,edge),
        (-45,26,gold),(-45,23,brass),(-42,21,dark),(-35,17,brass),
        (-23,14,dark),(-18,1,dark)],10)
    bell.lathe([(-17,1.7,dark),(-40,1.7,brass),(-41,5,edge),(-46,7,gold),
                (-51,5,brass),(-53,.6,dark)],8)
    # Both sections are real braided tubes. Relative pitch is driven at each
    # joint, preserving length exactly and keeping the knot clear of the rim.
    def cord(x,y,label,bend):
        cord=Surface()
        length=np.hypot(x,y)
        previous=None
        for j in range(3):
            row=[]
            for i in range(4):
                u=i*pi/2+j*.59
                r=1.78 if i%2==0 else 1.53
                row.append(cord.vertex((x*j/2+bend*(j/2)*(1-j/2)+r*cos(u)*y/length,y*j/2-r*cos(u)*x/length,
                                        r*sin(u)),edge if i%2==0 else brass))
            if previous:cord.join(previous,row)
            previous=row
        return cord.mesh(rig,label,.36,.32,[.023,.01,.001])
    branches = (cord(0,-30,'TwistTop',0),cord(0,-26,'TwistEnd',0))
    silk=bow.mesh(rig,'CrimsonSilk',.0,.435,[.017,.0008,.0012])
    # Mobile fallback uses the folds and coloured seams baked at each vertex.
    # Sheen-capable viewers also receive the broad silk grazing highlight.
    mat=rig.doc['materials'][-1]
    from io import BytesIO
    from PIL import Image
    assert len(woven)==len(bow.v)
    rig.doc['meshes'][silk]['primitives'][0]['attributes']['TEXCOORD_0']=rig.acc(np.array(woven))
    # Satin weave with long warp floats over a sparse weft. The two hems
    # carry a fine reflective selvedge. This map tiles down the ribbon.
    v,u=np.mgrid[0:256,0:256]/256
    warp=np.sin(2*pi*(61*v+.085*np.sin(2*pi*u*19)))
    weft=np.sin(2*pi*(27*u+v))
    hem=np.minimum(v,1-v)
    shimmer=.875+.074*warp+.029*weft+.033*np.cos(2*pi*(4*v+u))
    shimmer*=1-.50*np.exp(-((hem-.046)/.012)**2)
    shimmer+=.14*np.exp(-((hem-.023)/.009)**2)
    rgb=np.clip(shimmer[...,None]*[255,245,250],0,255).astype('uint8')
    buf=BytesIO()
    Image.fromarray(rgb).save(buf,format='PNG')
    rig.doc['images'].append(dict(name='SilkWarp',mimeType='image/png',bufferView=rig.write(buf.getvalue())))
    rig.doc['textures'].append(dict(source=len(rig.doc['images'])-1))
    mat['pbrMetallicRoughness']['baseColorTexture']=dict(index=len(rig.doc['textures'])-1)
    mat['extensions']={'KHR_materials_sheen':dict(sheenColorFactor=[.49,.064,.057],sheenRoughnessFactor=.378)}
    if 'KHR_materials_sheen' not in rig.doc.setdefault('extensionsUsed',[]):
        rig.doc['extensionsUsed'].append('KHR_materials_sheen')
    return (silk,
            bell.mesh(rig,'ChimingGold',.73,.21,[.047,.015,.001]),branches)


def holly(rig):
    # One shared blade per fan position. The pivot is inside the rosette,
    # not on the drum axis. The three blades flex independently in the app.
    from PIL import Image
    from io import BytesIO
    v,u=np.mgrid[0:512,0:256]/np.array([511,255])[:,None,None]
    x=u*2-1
    r=abs(x)
    # A fine serrated border and paired branching ribs in blade coordinates.
    rib=np.exp(-(x/(.035-.019*v))**2)
    fine=np.zeros_like(v)
    for i,t in enumerate([.08,.24,.385,.54,.685,.79]):
        arc=v-t-(.12+.04*(i%2))*r-.036*r**3-.014*x
        fine+=np.exp(-(arc/(.007-.004*r))**2)*(1-.6*r)
        twig=arc-.04*np.sin(6*r)-.018
        fine+=.41*np.exp(-(twig/.0028)**2)*np.sin(pi*r)**2
    rim=np.exp(-((r-.985)/.017)**2)
    grain=np.random.default_rng(44).normal(0,.015,u.shape)
    field=.38+.31*(1-r)+.19*v+.05*np.cos(13*v+4*x)+grain
    rgb=field[...,None]*[33,139,79]
    rgb+=np.exp(-((r-.79)/.22)**2)[...,None]*[21,17,-4]
    rgb+=(rib+.44*fine+.51*rim)[...,None]*[154,90,19]
    rgb+=np.exp(-(x/.11)**2)[...,None]*[25,16,1]
    buf=BytesIO()
    Image.fromarray(np.clip(rgb,0,255).astype('uint8')).save(buf,format='PNG')
    rig.doc['images'].append(dict(name='HollyVeins',mimeType='image/png',bufferView=rig.write(buf.getvalue())))
    rig.doc['textures'].append(dict(source=len(rig.doc['images'])-1))
    blades=[]
    for k,(angle,height) in enumerate([(-.88,56),(.025,63),(.86,58)]):
        ca,sa=cos(angle),sin(angle)
        part=Surface()
        tex=[]
        prev=None
        for t,w in ((0,.5),(.22,10),(.29,13.4),(.372,10.1),(.48,14.6),(.586,9.25),
                    (.70,12.7),(.783,7.13),(.84,8.45),(.925,3.84),(1,.11)):
            row=[]
            for u in (-1,0,1):
                f=t+.022*u*sin(pi*t)*(k-1)
                px=u*w+2.1*sin(5*t+k)*t
                py=f*height
                z=2.7*t+sin(pi*t)*(3.1+3.65*(1-abs(u)))+u*1.65*sin(7*f+k)+2.1*t**5
                tone=.63+.37*min(1,t*2)+.055*u
                row.append(part.vertex((ca*px+sa*py,ca*py-sa*px,z),(.89*tone,.93*tone,.84*tone)))
                tex.append((.5+.495*u,.006+.986*t))
            if prev:part.join(prev,row,False)
            prev=row
        idx=part.mesh(rig,'HollyBlade'+str(k),.035,.39,[.0006,.006,.001])
        if k==0:
            material=len(rig.doc['materials'])-1
            rig.doc['materials'][-1]['pbrMetallicRoughness']['baseColorTexture']=dict(index=len(rig.doc['textures'])-1)
        else:rig.doc['materials'].pop()
        prim=rig.doc['meshes'][idx]['primitives'][0]
        prim['material']=material
        prim['attributes']['TEXCOORD_0']=rig.acc(np.array(tex))
        blades.append(idx)
    batch=Surface()
    normals=[]
    count=0
    for n in rig.orig["nodes"]:
        if not n["name"].startswith("CTRL_Berry_"):continue
        x,y,z=n["translation"]
        pitch=np.arctan2(-y,z)
        c,s=cos(pitch),sin(pitch)
        for j,mesh in enumerate(blades):
            rig.node(dict(name='NoelLeaf_'+n['name'][-3:]+'_'+str(j),mesh=mesh,
                      translation=[x,y-.004*s,z+.004*c],rotation=[sin(.5*pitch),0,0,cos(.5*pitch)]),rig.drum)
        part=Surface()
        local=[]
        for idx,(bx,by,bz) in enumerate([(-9.85,5.4,16.1),(10,4.3,16.6),(.2,-12.6,18.4)]):
            # More edges on the silhouette than at the poles. Analytic
            # normals prevent triangulation seams on the small glossy fruit.
            prev=None
            for row_id,num in enumerate((1,6,12,12,12,6,1)):
                row=[]
                phi=(0,.48,1.02,1.56,2.12,2.69,pi)[row_id]
                for j in range(num):
                    a=2*pi*j/num+.20*idx
                    dx,dy,dz=cos(a)*sin(phi),sin(a)*sin(phi),cos(phi)
                    h=.46+.22*dy+.17*dz-.09*dx
                    h*=1-.065*idx
                    row.append(part.vertex((bx+dx*10.2,by+dy*10.08,bz+dz*9.96),
                                         (h,.002+.023*h**2,.008+.021*h**2)))
                    local.append((dx,dy,dz))
                if prev:
                    m=len(prev)
                    i=j=0
                    while i<m or j<num:
                        if (j+1)*m<=(i+1)*num:
                            if num>1:part.tris.append((prev[i%m],row[j%num],row[(j+1)%num]))
                            j+=1
                        else:
                            if m>1:part.tris.append((prev[i%m],row[j%num],prev[(i+1)%m]))
                            i+=1
                prev=row
        gold=(1,.56,.114)
        part.lathe([(3.9,1.45,(.3,.07,.002)),(.1,3.72,gold),(-4,1.5,(.72,.30,.057))],
                   6,offset=(0,-20,25))
        first=len(batch.v)
        for (a,b,d),col in zip(part.v,part.c):
            batch.vertex((1000*x+a,1000*y+b*c-d*s,1000*z+b*s+d*c),col)
        normals.extend((a,b*c-d*s,b*s+d*c) for a,b,d in local)
        normals.extend([None]*(len(part.v)-len(local)))
        batch.tris.extend(tuple(i+first for i in tri) for tri in part.tris)
        count+=1
    assert count==36
    batch.override=normals
    return batch.mesh(rig,'HollyAndBerries',.063,.245,[.014,.0001,.0006])


def station(rig, node, anchor):
    key=node["name"][-3:]
    sign = 1 if key[0]=='R' else -1
    _,y,z=anchor
    phi=np.arctan2(z,y)
    y,z=.60350*cos(phi)-.020*sin(phi),.60350*sin(phi)+.020*cos(phi)
    bow,bell,(top,end)=rig.trim
    # At rest, hang from the fruit. The two cord lengths are fixed. The
    # upper stations are supported by the cylindrical collision surface.
    az=np.arctan2(z,y)
    a=az-np.sign(az)*min(1.92,abs(az))
    b=az-np.sign(az)*min(1.84,abs(az))
    c=az-np.sign(az)*min(1.55,abs(az))
    def pitch(t):
        return [sin(t*.5),0,0,cos(t*.5)]
    hook=rig.node(dict(name='NoelTie_'+key,mesh=top,translation=[sign*.13806,y,z],rotation=pitch(a)),rig.drum)
    line=rig.node(dict(name='NoelCord_'+key,mesh=end,translation=[0,-.030,0],rotation=pitch(b-a)),hook)
    parent=rig.node(dict(name='NoelBow_'+key,mesh=bow,translation=[0,-.032,0],rotation=pitch(c-b)),line)
    if any(rig.orig["nodes"][i]["name"].startswith("CTRL_Bell_") for i in node["children"]):
        rig.node(dict(name='NoelBell_'+key,mesh=bell,translation=[0,-.006,0]),parent)
