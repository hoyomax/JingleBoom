"""Conservative edits in millimetres, in the original skinned mesh space."""
from probe import *
from mathutils import Vector
def prepare(ob,i):
    me=ob.data
    bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table();bm.normal_update()
    shapes=list(bm.verts.layers.shape.values())
    frozen=set(v for f in bm.faces if f.material_index for v in f.verts)
    if i==2:frozen.update(v for v in bm.verts if 2924<=v.index<3021)
    islands={j:min(g) for g in parts(me) for j in g}
    c,m=local_axes(i) if i!=12 else (np.zeros(3),np.eye(3))
    def get(v):return (np.array(v.co)*1000-c)@m.T
    def setpos(v,p):v.co=Vector((p@m+c)*.001)
    def neighbours(v):return [e.other_vert(v) for e in v.link_edges]
    def mean(v):
        ns=neighbours(v)
        return sum((w.co for w in ns),Vector())/len(ns)
    def laplace(dict_,iters):
        for j in range(iters):
            pts=[(v,v.co.lerp(mean(v),weight)) for v,weight in dict_.items()]
            for v,co in pts:v.co=co
    # Smooth only tightly folded triangles. Pin the lower edge, socket skirts, rig and
    # transparent shells. Individual accessories retain their fit and hard outlines.
    upper=[0,2070,2924,1070,2952,3500,1852,2871,2774,2884,2782,2696,2950][i]
    free=[v for v in bm.verts if v not in frozen and v.index<upper and v.co.z>.006 and len(v.link_edges)>2 and v.is_manifold and len(v.link_faces)>2]
    def fold(v):
        return max((e.calc_face_angle(0) for e in v.link_edges),default=0)
    old=len(bm.verts)
    groups={v:islands[v.index] for v in bm.verts}
    sharp={v:fold(v) for v in free}
    def rate(v,t):
        if i==8 and 1128<=v.index<2184:return 0.
        if i==2 and v.index>=1680 and v.co.y<-.045 and v.co.z<.294:return 0.
        if i==6 and v.co.z>.137:return .05
        if i==7 and v.index>=1692:return .125
        if i==10 and v.co.z>.195:return .06
        if i==3:
            x,z,d=get(v)
            if x>9 and d>14 and z<-52:return .05
            return .48
        return .39 if i in (4,8,11) else .24
    for j in range(4):
        strengths={v:rate(v,s)*min(1,(s-1.87)*1.4) for v,s in sharp.items() if s>1.87}
        laplace(strengths,1)
        bm.normal_update();sharp={v:fold(v) for v in strengths}
    # Small fairing passes over the eye neighbourhood. Never transform the eye meshes.
    free_set=set(free)
    for v in free:
        x,z,d=get(v)
        a=0
        if i==3:
            if -85<d and abs(x+6)<20 and z>37:a=.42
            if abs(x+5)<66 and d>-27 and abs(z-32)<14:a=.24
            if abs(x+5)<59 and d>4 and -63<z<-26:a=.13
            if d>50 and -72<z<-18:
                s=math.hypot((x+5)/35,(z+45)/30)
                target=61.8-2.2*s*s
                d=d+(min(d,target)-d)*min(1,max(0,(1.34-s)*3.7))
                setpos(v,np.array([x,z,d]))
        elif i==4:
            if abs(x)<47 and d>-21 and -24<z<37:a=.27
            if abs(x)<38 and d>-21 and -65<z<=-24:a=.21
        elif i==8:
            if v.index<1128 and abs(x-4)<44 and -42<z<-8 and 0<d<19:a=.25
        elif i==11:
            if abs(x)<28 and abs(z)<22 and d>-4:a=.29
        elif i!=12:
            for code,*_,specs in DESIGN[i]:
                for spec in specs:
                    center,right,up,toward=axes(code,spec)
                    q=v.co*1000-center
                    if -1.05<q.dot(toward)/spec[5]<1.25 and (q.dot(right)/spec[3])**2+(q.dot(up)/spec[4])**2<2.65:
                        a=.13 if i not in (2,7) else .055
        v.tag=False
        if a:v.tag=True
        sharp[v]=a
    laplace({v:sharp[v] for v in free if v.tag},2)
    # Fair the longitudinal seam and both muzzle transitions without moving sockets.
    if i==3:
        for j in range(9):
            bm.normal_update()
            hot={v:.64 for v in free if fold(v)>1.58 and (get(v)[1]>36 or -65<get(v)[1]<-21) and rate(v,1)>.1}
            laplace(hot,1)
    # Folded triangles from the original decimation can retain a whole back-facing
    # flap even after relaxation. Collapse internal flap edges only where a valid
    # triangular link is preserved. Never collapse across a material/mesh boundary.
    if i in (3,11,4,8):
        for j in range(16):
            bm.normal_update()
            keep=set();weld={}
            for e in bm.edges:
                if not e.is_manifold or e.calc_face_angle(0)<(1.25 if i==3 else 1.7):continue
                a,b=e.verts
                if a not in free_set or b not in free_set:continue
                x,z,d=get(a)
                if i==3 and (abs(x)>98 or z<-97 or (z<-54 and x>5 and d>15)):continue
                if i==11 and (abs(x)>34 or abs(z)>27 or d< -15):continue
                if i==4 and (abs(x)>63 or z<-70 or d< -32):continue
                if i==8 and (groups[a]!=0 or z<-112):continue
                candidates=[]
                for f in e.link_faces:
                    for h in f.edges:
                        v,w=h.verts
                        if v not in free_set or w not in free_set or v in keep or w in keep:continue
                        if not v.is_manifold or not w.is_manifold:continue
                        if len(set(neighbours(v))&set(neighbours(w)))!=2:continue
                        if len(v.link_edges)+len(w.link_edges)<=6:continue
                        if any(f.material_index for pt in (v,w) for f in pt.link_faces):continue
                        if h.calc_length()*1000>(13 if i==3 else 8.2 if i==4 else 9.5 if i==8 else 5.8):continue
                        candidates.append(h)
                if not candidates:continue
                v,w=min(candidates,key=lambda h:h.calc_length()).verts
                if len(v.link_edges)>len(w.link_edges):v,w=w,v
                w.co=w.co.lerp(v.co,.38)
                weld[v]=w;keep.update(neighbours(v)+neighbours(w))
            if not weld:break
            bmesh.ops.weld_verts(bm,targetmap=weld)
            free=[v for v in free if v.is_valid]
            bm.normal_update()
            laplace({v:.24 for v in weld.values() if v.is_valid and v.is_manifold and len(v.link_edges)>2},1)
    if i in (3,11,8):
        repair_island=1690 if i==8 else 0
        # Collapse stacked, near-coincident triangles in non-disk folds.
        for step in range(3):
            bm.normal_update()
            core=set()
            for v in free:
                if groups[v]!=repair_island or fold(v)<1.3:continue
                x,z,d=get(v)
                if i==3 and (abs(x)>99 or z< -82 or (z< -54 and x>5 and d>15)):continue
                if i==11 and (abs(x)>29 or abs(z)>23 or d< -8):continue
                if i==8 and abs(x)>89:continue
                core.add(v)
            ns=core|{n for v in core for n in neighbours(v) if n in free_set}
            bmesh.ops.remove_doubles(bm,verts=list(ns),dist={3:.0052,11:.00255,8:.0061}[i])
            free=[v for v in free if v.is_valid]
            bm.normal_update()
            bad=[e for e in bm.edges if not e.link_faces and not any(v in frozen for v in e.verts)]
            if bad:bmesh.ops.delete(bm,geom=bad,context='EDGES')
            free=[v for v in free if v.is_valid]
        for j in range(30):
            trash=set(f for v in free if groups[v]==repair_island for f in v.link_faces if any(len(e.link_faces)==1 for e in f.edges))
            if not trash:
                trash=set(f for v in free if groups[v]==repair_island for f in v.link_faces if all(len(e.link_faces)>2 for e in f.edges))
            if not trash:
                multi=[e for e in bm.edges if len(e.link_faces)>2 and groups[e.verts[0]]==repair_island and not any(v in frozen for v in e.verts)]
                if not multi:break
                v,w=min(multi,key=lambda e:e.calc_length()).verts
                w.co=w.co.lerp(v.co,.5);bmesh.ops.weld_verts(bm,targetmap={v:w})
                free=[v for v in free if v.is_valid]
                continue
            bmesh.ops.delete(bm,geom=list(trash),context='FACES')
            free=[v for v in free if v.is_valid]
        all_faces=list(set(f for v in free if groups[v]==repair_island for f in v.link_faces))
        bmesh.ops.recalc_face_normals(bm,faces=all_faces)
    if i in (3,11,8):
        from collections import Counter
        bm.normal_update()
        edges=set(e for v in free if groups[v]==repair_island for e in v.link_edges)
        print('BAD',i,Counter((len(e.link_faces),e.is_contiguous) for e in edges))
        for e in edges:
            if not e.is_contiguous:print('edge',len(e.link_faces),get(e.verts[0]).round(1),get(e.verts[1]).round(1),flush=True)
    if i==5:
        def candybrow(v):
            x,z,d=get(v)
            return groups[v]==2698 and d>-18 and ((-13<x<-5 and 14<z<19.5) or (-.8<x<7 and 17.7<z<23))
        laplace({v:.49 for v in free if candybrow(v)},4)
    if i==8:
        centre=Vector((-.256,-.145,.956)).normalized()
        def lid(v):return groups[v]==1690 and v.co.dot(centre)>.259
        laplace({v:.45 for v in free if lid(v) and abs(v.co.x+.02)<.081 and abs(v.co.y)<.071},3)
        for v in free:
            if lid(v) and v.co.dot(centre)>.262:v.co+=centre*((.2690-v.co.dot(centre))*.82)
        laplace({v:.25 for v in free if groups[v]==0 and v.co.x<-.066 and v.co.z>.024 and fold(v)>1.25},2)
        def frontfold(v):
            x,z,d=get(v)
            return groups[v]==0 and 9<x<34 and -64<z<-37 and d>19
        laplace({v:.46 for v in free if frontfold(v)},3)
    if i==3:
        laplace({v:.33 for v in free if groups[v]==0 and get(v)[1]>61 and abs(get(v)[0]+6)<38},2)
    if i==11:
        laplace({v:.26 for v in free if -8<get(v)[2] and abs(get(v)[0])<26 and abs(get(v)[1])<20},2)
        for v in free:
            x,z,d=get(v)
            if abs(x)>26 or abs(z)>20 or d<-9:continue
            r=math.hypot((x-.25)/19.4,(z-.095*x)/10.45)
            if r<1.22:setpos(v,np.array([x,z,min(d,-3.75+max(0,r-.76)**2*78)]))
    bm.normal_update()
    for v in free:
        for layer in shapes:v[layer]=v.co
    # New pieces share the existing armature and morph target table, with all new
    # vertices static in every shape key. Put clean quad loops around the moving nose.
    uv=bm.loops.layers.uv.active;skin=bm.verts.layers.deform.verify()
    def material(name,col,rough,coat=0,spec=.32,metal=0):
        mat=bpy.data.materials.new(name);mat.use_nodes=True
        p=mat.node_tree.nodes.get('Principled BSDF')
        for key,val in [('Base Color',(*col,1)),('Roughness',rough),('Coat Weight',coat),('Coat Roughness',.145),('Specular IOR Level',spec),('Metallic',metal)]:
            p.inputs[key].default_value=val
        me.materials.append(mat)
        return len(me.materials)-1
    def blend(p):
        carrier={1:1268,5:2698}.get(i,0)
        near=sorted((v for v in free if groups[v]==carrier),key=lambda v:(v.co-p).length_squared)[:6]
        ws={}
        for v in near:
            for k,w in v[skin].items():ws[k]=ws.get(k,0)+w/((p-v.co).length_squared+.00004)
        ws=dict(sorted(ws.items(),key=lambda b:-b[1])[:4])
        return {k:w/sum(ws.values()) for k,w in ws.items()}
    def vert(p,ws):
        v=bm.verts.new(Vector((np.asarray(p)@m+c)*.001))
        for layer in shapes:v[layer]=v.co
        for k,w in ws.items():v[skin][k]=w
        return v
    def surface(vs,slot):
        f=bm.faces.new(vs);f.material_index=slot;f.smooth=True
        for l in f.loops:
            x,z,d=get(l.vert)
            l[uv].uv=(.5+x/214,.5+z/212)
        return f
    from mathutils.bvhtree import BVHTree
    shell=BVHTree.FromBMesh(bm)
    def fit(path):
        line=[]
        for x,z,d,r in path:
            p=Vector((np.array([x,z,36])@m+c)*.001)
            hit=shell.ray_cast(p,Vector(-m[2]),.065)[0]
            if hit:
                depth=((np.array(hit)*1000-c)@m.T)[2]
                if abs(depth-d)<16:d=depth+.13*r
            line.append((x,z,d,r))
        return line
    def sweep(path,slot,n=10,closed=False):
        # Circular piping around a sculpted centre line with hemispherical end caps.
        rows=[];faces=[]
        for j,(x,z,d,r) in enumerate(path):
            a=path[(j-1)%len(path) if closed else max(0,j-1)]
            b=path[(j+1)%len(path) if closed else min(j+1,len(path)-1)]
            p=np.array([x,z,d]);w=blend(Vector((p@m+c)*.001))
            tangent=Vector(np.subtract(b[:3],a[:3])).normalized()
            side=tangent.cross(Vector((0,0,1))).normalized()
            front=side.cross(tangent).normalized()
            rings=[(0,1)]
            if not closed and j==0:rings=[(-.97,.22),(-.72,.69)]+rings
            if not closed and j==len(path)-1:rings.extend([(.72,.69),(.97,.22)])
            for offset,rad in rings:
                rows.append([vert(p+np.array(tangent)*(offset*r)+np.array(side*math.cos(t*math.tau/n)+front*math.sin(t*math.tau/n))*r*rad,w) for t in range(n)])
        if closed:rows.append(rows[0])
        else:
            faces.append(surface(rows[0],slot));faces.append(surface(rows[-1][::-1],slot))
        for a,b in zip(rows,rows[1:]):
            for k in range(n):
                faces.append(surface((a[k-1],b[k-1],b[k],a[k]),slot))
        bmesh.ops.recalc_face_normals(bm,faces=faces)
    if i==1:
        cocoa=material('MAT_StarBrow',(.084,.029,.017),.54)
        for sx,sy,ex,ey in [(-8.7,24.6,4.4,28),(17.5,22.1,26.4,13.8)]:
            path=[(sx+t*(ex-sx),sy+t*(ey-sy)-1.1*math.sin(t*math.pi),-14,1.72+.45*math.sin(t*math.pi)) for t in np.linspace(0,1,7)]
            sweep([(x,z,d+.55,r+.17) for x,z,d,r in fit(path)],cocoa,8)
    if i==5:
        syrup=material('MAT_PeppermintBrow',(.29,.015,.025),.32,.12)
        for sx,sy,ex,ey,ds,de in [(-12.25,15.6,-6.95,17.85,-12.65,-9.66),(.28,21.08,6.44,19.24,-8.73,-12.42)]:
            path=[(sx+t*(ex-sx),sy+t*(ey-sy)+.59*math.sin(t*math.pi),ds+t*(de-ds)+1.02*math.sin(t*math.pi),1.13+.25*math.sin(t*math.pi)) for t in np.linspace(0,1,7)]
            sweep(path,syrup,8)
    if i==3:
        ruby=material('MAT_RubyNose',(.86,.014,.023),.245,.42,.39)
        center=np.array([-5.0,-45.8,68.8])
        ws=blend(Vector((center@m+c)*.001))
        rings=[];n=24
        for j in range(15):
            a=math.pi*(j/14-.5)
            rings.append([vert(center+np.array([25.1*math.cos(a)*math.cos(t*math.tau/n),22.8*math.sin(a),23.65*math.cos(a)*math.sin(t*math.tau/n)]),ws) for t in range(1 if j in (0,14) else n)])
        fs=[]
        for a,b in zip(rings,rings[1:]):
            for k in range(n):fs.append(surface(list(dict.fromkeys([a[k%len(a)],a[(k+1)%len(a)],b[(k+1)%len(b)],b[k%len(b)]])),ruby))
        bmesh.ops.recalc_face_normals(bm,faces=fs)
        print('Ruby',len(fs),[(ob.vertex_groups[k].name,w) for k,w in ws.items()])
        velvet=material('MAT_CocoaVelvet',(.091,.038,.023),.73,0,.24)
        for side in (-1,1):
            path=[]
            for t in np.linspace(0,1,11):
                path.append((-5+side*(22+36*t),35-10*t+2.4*math.sin(t*math.pi),10.8-12.2*t*t+(1.3 if side<0 else 0),5.65-2.95*t*t))
            sweep(fit(path),velvet,10)
    if i==4:
        icing=material('MAT_VanillaGlaze',(.975,.884,.74),.49,.07,.32)
        for side in (-1,1):
            path=[]
            for t in np.linspace(0,1,8):
                path.append((side*(16.4+20.2*t),30.6-8.3*t-1.4*math.sin(t*math.pi),-5.4-3.8*t*t+(1.2 if side<0 else 0),3.58-.73*t))
            sweep(fit(path),icing,10)
        half=[(0,-28,4.4),(7,-27.1,4.15),(14.8,-26,4.2),(19.4,-26.9,3.45),(23,-29.9,2.8),(27,-36.4,2.3),(29.1,-43.4,2.3),(29.5,-51,2.7),(28.4,-56,3.4),(25,-58.8,4.35),(20,-59.3,4.85),(13,-57.8,5.6),(5,-54.7,6.0),(0,-53.7,6.25)]
        path=[(x,z,d,3.35) for x,z,d in half]+[(-x,z,d+.8,3.35) for x,z,d in half[-2:0:-1]]
        p=np.array(path)
        path=np.stack([.75*p+.25*np.roll(p,-1,0),.25*p+.75*np.roll(p,-1,0)],axis=1).reshape(-1,4).tolist()
        sweep(path,icing,7,True)
    if i==11:
        thread=material('MAT_CranberryThread',(.48,.037,.048),.76,0,.24)
        for t0,t1 in [(.35,1.16),(1.48,2.31),(2.63,3.5),(3.95,4.72),(5.2,5.88)]:
            path=[]
            for a in np.linspace(t0,t1,8):
                w=(a-t0)/(t1-t0)
                x=20.45*math.cos(a)+.25;z=11.82*math.sin(a)+.095*x
                path.append((x,z,7,.82))
            path=fit(path)
            for k,(x,z,d,r) in enumerate(path):
                if k in (0,7):path[k]=(x,z,d-1.28,r*.89)
                elif k in (1,6):path[k]=(x,z,d+.25,r)
                else:path[k]=(x,z,d+.64,r)
            sweep(path,thread,6)
    bm.normal_update();bm.verts.index_update()
    np.save(QA/f'islands{i}.npy',np.array([groups.get(v,-1) for v in bm.verts]))
    bm.to_mesh(me);bm.free();me.update()
    assert not me.shape_keys or all((v.co-me.shape_keys.key_blocks[0].data[v.index].co).length<1e-6 for v in me.vertices)
    print('Polished',i,old,'->',len(me.vertices),flush=True)
