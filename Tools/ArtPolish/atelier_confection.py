"""Individual raised icing, sweets, enamel teeth, and fitted metal collars."""
from mathutils.bvhtree import BVHTree
def glaze():
    frosting=me.materials.find('MAT_VanillaGlaze')
    tree=BVHTree.FromBMesh(bm)
    def project(a,z):
        no=Vector((sin(a),-cos(a),0))
        src=no*156+Vector((0,0,z))
        p=tree.ray_cast(src*.001,-no,.089)[0]
        if p is None:return Vector((no.x*109,no.y*109,z))
        return p*1000
    # Smooth only the centreline undulations, preserving height above the cookie.
    n=196
    axis=[]
    for j in range(n):
        a=j*tau/n
        z=18.75+6.15*cos((a+.35)*14-.58)
        axis.append(project(a,z))
    for k in range(2):axis=[p*.64+(axis[j-1]+axis[(j+1)%n])*.18 for j,p in enumerate(axis)]
    rows=[];fs=[]
    for j,p in enumerate(axis):
        no=Vector((p.x,p.y,0)).normalized()
        side=Vector((0,0,1));w=nearest(p,0)
        rr=3.27+.26*sin(j*.48)
        rows.append([vert(p+no*(.74+rr*cos(tau*t/8))+side*(rr*sin(tau*t/8)),w) for t in range(8)])
    for j,a in enumerate(rows):
        b=rows[j-1]
        for t in range(8):fs.append(face([b[t-1],b[t],a[t],a[t-1]],frosting))
    finish(fs)
    peppermint=addmat(material('MAT_CinnamonSugar',(.83,.052,.056),.31,coat=.19))
    spruce=addmat(material('MAT_PistachioSugar',(.067,.42,.125),.34,coat=.17))
    for j in range(25):
        a=tau*j/25-.33
        z=30.2+2*sin(j*4.57)
        p=project(a,z);no=Vector((sin(a),-cos(a),0))
        right=Vector((cos(a),sin(a),0))
        direction=(right+Vector((0,0,.58*cos(j*1.9)))).normalized()
        w=nearest(p,0)
        tube([p+no*.8+direction*s for s in (-4.2,-3.5,3.5,4.2)],[1.1,1.54,1.54,1.1],6,[spruce,peppermint,frosting][j%3],lambda p:w)
def fondant():
    mint=addmat(material('MAT_SpunMint',(1,1,1),.213,coat=.35,tex=ROOT/'knit_v5/11_sock/T_Mint.png'))
    # Seam-free solid stripe phase. Every point, including the backs of the
    # bends, is evaluated in the same local coordinate system.
    for f in bm.faces:
        if f.material_index:continue
        if group.get(f.verts[0])!=0:continue
        f.material_index=mint
        for l in f.loops:
            x,y,z=mm(l.vert)
            u=x/48.8+y/103+.108*sin(y*.048+z*.021)
            v=-z/71.5+.12*cos(.042*z+.017*y)
            l[uv].uv=(u,v)
def enamel():
    m=addmat(material('MAT_SugarIvory',(.98,.844,.674),.337,coat=.078))
    ctr,side,up,n,w=basis(9)
    def power(x):return math.copysign(abs(x)**.55,x)
    for row in [-1,1]:
        for j in range(4):
            x=(j-1.5)*12.18
            height=(-37.3+.0038*x*x) if row>0 else (-57.68+.0023*x*x)
            depth=(-2.98 if row>0 else -7.85)-.006*x*x
            c=ctr+side*x+up*height+n*depth
            ws=nearest(c,0);rings=[];fs=[]
            for t in np.linspace(-1.54,1.54,8):
                ring=[]
                for k in range(12):
                    a=tau*k/12
                    p=c+side*(6.14*power(cos(a)*cos(t)))+up*(5.63*power(sin(t)))+n*(4.65*power(sin(a)*cos(t)))
                    ring.append(vert(p,ws))
                rings.append(ring)
            for a,b in zip(rings,rings[1:]):
                for k in range(12):fs.append(face([a[k-1],a[k],b[k],b[k-1]],m))
            for a in [rings[0],rings[-1]]:fs.append(face(a,m))
            finish(fs)
def fit_back():
    # Relax local scan dimples against the adjacent curved fabric. Do not
    # touch sockets, antler bases, ears, hem or any attachment island.
    patch={}
    for v in bm.verts:
        if group.get(v)!=0:continue
        p=mm(v)
        if p.y<28 or p.z<25 or p.z>146:continue
        influence=0.
        for c,r in [((79,40,115),21),((90,59,53),21),((84,47,88),16),((16,86,132),18),((-54,106,48),18)]:
            t=max(0,min(1,1.69-(p-Vector(c)).length/r*1.66))
            influence=max(influence,t*t*(3-2*t))
        if influence:patch[v]=influence
    for _ in range(10):
        changes={}
        for v,k in patch.items():
            neigh=[e.other_vert(v) for e in v.link_edges]
            centre=sum((mm(t) for t in neigh),Vector())/len(neigh)
            changes[v]=bounded((centre-mm(v))*(k*.67),1.48)
        for v,dc in changes.items():shift(v,dc)
    # An inward pucker can have a second, inward surface. Remove just the
    # tiny overturned pocket and rebuild its perimeter in the outer tangent
    # plane. A mesh with multiple borders is left intact for local refitting.
    for c,normal,radius in [((92.2,55.2,56.4),(.89,.48,.05),7.5),((86.6,50,83.7),(.9,.29,.33),6.9),
                            ((19.,84.,132.),(.22,.89,.33),8.3),((77.,40.1,116.),(.88,.32,.3),6.8)]:
        q=Vector(c);axis=Vector(normal).normalized()
        local=[v for v in bm.verts if group.get(v)==0 and (mm(v)-q).length<radius]
        if not local:continue
        rs=set(local)
        change={f for v in local for f in v.link_faces}
        edges={e for f in change for e in f.edges if any(w not in change for w in e.link_faces)}
        if len(edges)<3:continue
        border={v for e in edges for v in e.verts}
        if any(len(edges.intersection(v.link_edges))!=2 for v in border):continue
        order=[min(border,key=lambda v:v.index)]
        while edges:
            e=next((e for e in order[-1].link_edges if e in edges),None)
            if not e:break
            other=e.other_vert(order[-1]);edges.remove(e);order.append(other)
        if edges or order[0]!=order[-1]:continue
        order.pop()
        ctr=sum((mm(v) for v in order),Vector())/len(order)+axis*.24
        area=[(mm(order[j-1])-ctr).cross(mm(v)-ctr).dot(axis) for j,v in enumerate(order)]
        print('DIMPLE',tuple(q),len(local),len(order),np.round(area,2))
        if not (min(area)>0 or max(area)<0):continue
        bmesh.ops.delete(bm,geom=local,context='VERTS')
        if min(area)<0:order.reverse()
        center=vert(ctr,nearest(ctr,0));group[center]=0
        # Extend the surrounding cloth UVs using clean adjacent wool swatches.
        u0,v0=({92:(.1275,.075),87:(.122,.062),19:(.140,.162)})[round(q.x)]
        side=Vector((0,0,1)).cross(axis).normalized();vertical=axis.cross(side)
        def coord(v):
            delta=mm(v)-ctr
            return (u0+.00017*delta.dot(side),v0+.00017*delta.dot(vertical))
        for j,v in enumerate(order):
            ring=[order[j-1],v,center];tri=face(ring,0,[coord(u) for u in ring])
            tri.normal_update()
            if tri.normal.dot(axis)<0:tri.normal_flip()
    bm.normal_update()
def caps():
    fit_back()
    gold=metal()
    for gid in [2835,2895,3512,3572]:
        co=lookup[gid][0];c=Vector((co.min(0)+co.max(0))*.5)
        r=np.mean(np.linalg.norm(co-np.array(c),axis=1))
        for v in bm.verts:
            if group.get(v)!=gid:continue
            target=c+(mm(v)-c).normalized()*r
            shift(v,target-mm(v))
        w=nearest(c,gid);up=Vector((0,.105,1)).normalized()
        tube([c+up*(r+d) for d in [-2.4,-1.15,-.62,.5,1.2,2.18,2.62]],[4.1,4.35,4.82,4.68,4.07,3.95,2.13],12,gold,lambda p:w)
def tailor(scope):
    globals().update(scope)
    if i==3:caps()
    if i==4:glaze()
    if i==5:fondant()
    if i==9:enamel()
