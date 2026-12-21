"""11 v6. Rebuild only the charcoal and the folded outer cuff."""
import sys,math
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from sock_studio import *
from mathutils import Vector
from collections import defaultdict
from math import atan2
src=ROOT/'knit_v5/11_sock/11_sock.blend';out=ROOT/'knit_v6/11_sock'
draft='draft' in sys.argv
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
sc=bpy.context.scene;sc.frame_set(1);o=next(o for o in sc.objects if o.type=='MESH');me=o.data
def woven(name,tex,rough,strength):
    mat=material(name,(1,1,1),rough,metal=.15 if 'Graphite' in tex else 0,coat=.05 if 'Graphite' in tex else 0,tex=out/f'T_{tex}.png')
    nodes=mat.node_tree.nodes
    p=nodes.get('Principled BSDF')
    p.inputs['Specular IOR Level'].default_value=.34 if 'Graphite' in tex else .25
    sampler=nodes.new('ShaderNodeTexImage');sampler.location=(-570,-120)
    sampler.image=bpy.data.images.load(str(out/f'T_{tex}_N.png'));sampler.image.colorspace_settings.name='Non-Color';sampler.image.pack()
    normal=nodes.new('ShaderNodeNormalMap');normal.location=(-233,-135)
    normal.inputs['Strength'].default_value=strength
    mat.node_tree.links.new(sampler.outputs[0],normal.inputs['Color'])
    mat.node_tree.links.new(normal.outputs[0],p.inputs['Normal'])
    if 'Boucle' in tex:
        p.inputs['Sheen Weight'].default_value=.15;p.inputs['Sheen Roughness'].default_value=.75
        p.inputs['Subsurface Scale'].default_value=.00036;p.inputs['Subsurface Weight'].default_value=.025
    return mat
stone=me.materials.find('MAT_Anthracite');felt=me.materials.find('MAT_Shearling')
for ix,tex,r,amp in [(stone,'Graphite',.51,.58),(felt,'Boucle',.875,1.0)]:
    label=me.materials[ix].name;me.materials[ix].name=label+'_original'
    me.materials[ix]=woven(label,tex,r,amp)
wisps=material('MAT_CurlyTips',(1,1,1),.94,coat=0,tex=out/'T_Wisp.png')
nodes=wisps.node_tree.nodes
img=next(n for n in nodes if n.type=='TEX_IMAGE')
mask=nodes.new('ShaderNodeMath');mask.operation='GREATER_THAN';mask.inputs[1].default_value=.395;mask.location=(-230,440)
wisps.node_tree.links.new(img.outputs['Alpha'],mask.inputs[0]);wisps.node_tree.links.new(mask.outputs[0],nodes['Principled BSDF'].inputs['Alpha'])
wisps.use_backface_culling=False;me.materials.append(wisps);tip=len(me.materials)-1
bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table();bm.normal_update()
uv=bm.loops.layers.uv.active;skin=bm.verts.layers.deform.verify();keys=list(bm.verts.layers.shape.values())
def mm(v):return v.co*1000
def vert(p,weights):
    v=bm.verts.new(Vector(p)*.001)
    for layer in keys:v[layer]=v.co
    for i,w in weights.items():v[skin][i]=w
    return v
def face(row,slot,coords):
    f=bm.faces.new(row);f.material_index=slot;f.smooth=True
    for l,q in zip(f.loops,coords):l[uv].uv=q
    return f
def weight(v):return dict(v[skin].items())
def coal():
    old=[f for f in bm.faces if f.material_index==stone]
    verts=sorted({v for f in old for v in f.verts},key=lambda v:v.index)
    tri=[[verts.index(v) for v in f.verts] for f in old]
    xyz=np.array([mm(v) for v in verts],dtype=float)
    centre=(xyz.min(0)+xyz.max(0))*.5;dimensions=np.ptp(xyz,axis=0)
    w=weight(verts[0]);assert all(weight(v)==w for v in verts)
    bmesh.ops.delete(bm,geom=verts,context='VERTS')
    # Two restrained Loop passes. Keep the major planes and the asymmetry
    # of the original polyhedron but give the junctions real curvature.
    for soften in [.79,.84]:
        neighbours=defaultdict(set);across=defaultdict(list)
        for vs in tri:
            for i,a in enumerate(vs):
                b,c=vs[i-1],vs[i-2]
                neighbours[a].update([b,c])
                across[tuple(sorted((a,b)))].append(c)
        new=[]
        for i,p in enumerate(xyz):
            adj=list(neighbours[i]);k=len(adj);wgt=.5625 if k==3 else .375
            new.append(p+soften*wgt*(xyz[adj].mean(0)-p))
        edges={}
        for (a,b),other in across.items():
            assert len(other)==2
            q=(xyz[a]+xyz[b])*.5
            edges[a,b]=edges[b,a]=len(new)
            new.append(q+.25*soften*(xyz[other].mean(0)-q))
        faces=[]
        for i,j,k in tri:
            a,b,c=edges[i,j],edges[j,k],edges[k,i]
            faces.extend([(i,a,c),(j,b,a),(k,c,b),(a,b,c)])
        xyz=np.array(new);tri=faces
    xyz=(xyz-(xyz.min(0)+xyz.max(0))*.5)*(dimensions/np.ptp(xyz,axis=0))+centre
    normal=Vector((.384,-.917,.104)).normalized();right=Vector((0,0,1)).cross(normal).normalized();up=normal.cross(right).normalized()
    # Extend the return under the welt to shield the scanned lip.
    for k,p in enumerate(xyz):
        d=Vector(p)-Vector(centre)
        radial=d.dot(right);height=d.dot(up)
        near_welt=math.exp(-((radial+22)/8)**2-((height+4)/7)**2)
        xyz[k]+=np.array(right)*(.038*radial-.91*near_welt)+np.array(up)*(.045*height+.46)
    vv=[vert(p,w) for p in xyz];fs=[]
    for tri_ in tri:
        coords=[((mm(vv[k])-Vector(centre)).dot(right)/55+.5,(mm(vv[k])-Vector(centre)).dot(up)/55+.5) for k in tri_]
        fs.append(face([vv[j] for j in tri_],stone,coords))
    bmesh.ops.recalc_face_normals(bm,faces=fs)
    assert all(e.is_manifold and e.is_contiguous for f in fs for e in f.edges)
    return len(vv),len(fs)
coalv,coalf=coal()
def rim():
    # Refit the two narrow crimson bindings around the charcoal.
    # Keep end stitches, fit weights and paths from the four original plies.
    id=me.materials.find('MAT_ClaretKnit')
    old=sorted({v for f in bm.faces if f.material_index==id and f.calc_center_median().z<.18 for v in f.verts},key=lambda v:v.index)
    assert len(old)==264,len(old)
    def sample(i,j):
        group=old[i*66+j*6:i*66+j*6+6]
        return sum([mm(v) for v in group],Vector())/6,weight(group[0])
    cords=[[sample(i,j) for j in range(11)] for i in range(4)]
    assert all((cords[i][j][0]-cords[i+1][j][0]).length<3 for i in (0,2) for j in range(11))
    bmesh.ops.delete(bm,geom=old,context='VERTS')
    n=Vector((.384,-.917,.104)).normalized()
    for side in (0,2):
        data=cords[side]
        knots=[p.lerp(cords[side+1][j][0],.5) for j,(p,w) in enumerate(data)]
        along=[knots[0]];ws=[data[0][1]]
        for j in range(10):
            p1,p2=knots[j:j+2];d1=(p2-knots[max(0,j-1)])*.5;d2=(knots[min(10,j+2)]-p1)*.5
            for t in (1/3,2/3,1.):
                a=(1-t)**2*(p1*(1+2*t)+d1*t)+t*t*(p2*(3-2*t)-d2*(1-t))
                along.append(a)
                w0=data[j][1];w1=data[j+1][1]
                w={k:w0.get(k,0)*(1-t)+w1.get(k,0)*t for k in w0.keys()|w1.keys()}
                w=dict(sorted(w.items(),key=lambda a:-a[1])[:4])
                ws.append({k:v/sum(w.values()) for k,v in w.items() if v>0})
        rows=[];fs=[];length=0;count=8
        for j,p in enumerate(along):
            t=(along[min(j+1,30)]-along[max(j-1,0)]).normalized()
            u=t.cross(n).normalized();d=u.cross(t).normalized()
            if j:length+=(p-along[j-1]).length
            scale=min(1,.53+min(j,30-j)*.145)
            ring=[]
            for k in range(count):
                a=tau*k/count
                r=scale*(1+.051*sin(a*2+length*.57))
                pos=p+u*(2.54*r*cos(a))+d*(1.81*r*sin(a)-.19)
                ring.append(vert(pos,ws[j]))
            rows.append((ring,length/13))
        for (row,y),(row2,y2) in zip(rows,rows[1:]):
            for j in range(count):
                k=(j+1)%count
                fs.append(face([row[j],row[k],row2[k],row2[j]],id,[(j/count,y),((j+1)/count,y),((j+1)/count,y2),(j/count,y2)]))
        for row,y in [rows[0],rows[-1]]:
            fs.append(face(row,id,[(j/count,y) for j in range(count)]))
        bmesh.ops.recalc_face_normals(bm,faces=fs)
        assert all(e.is_contiguous and e.is_manifold for f in fs for e in f.edges)
rim()

def radius(p):return math.hypot(p.x+34,p.y/.977)
def angle(p):return atan2(p.x+34,-p.y/.977)%tau
def cuff():
    # The inner lining and the existing 88 point boundary remain untouched.
    remove={f for f in bm.faces if f.material_index==felt or
        (f.material_index==0 and f.calc_center_median().z<.074 and min(radius(mm(v)) for v in f.verts)>77)}
    old=sorted({v for f in remove for v in f.verts},key=lambda v:v.index)
    coords=np.array([mm(v) for v in old]);weights=[weight(v) for v in old]
    def interpolate(p):
        dist=np.sum((coords-np.array(p))**2,axis=1);ws=defaultdict(float)
        for i in np.argpartition(dist,6)[:6]:
            for k,v in weights[i].items():ws[k]+=v/(dist[i]+5)
        ws=dict(sorted(ws.items(),key=lambda a:-a[1])[:4]);return {k:v/sum(ws.values()) for k,v in ws.items()}
    seam={e for f in remove for e in f.edges if any(g not in remove for g in e.link_faces)}
    loops=[]
    while seam:
        a,b=seam.pop().verts;row=[a,b]
        while a!=b:
            e,=[e for e in b.link_edges if e in seam]
            seam.remove(e);b=e.other_vert(b)
            if b!=a:row.append(b)
        angles=np.unwrap([angle(mm(v)) for v in row])
        if angles[-1]<angles[0]:row.reverse()
        k=min(range(len(row)),key=lambda j:angle(mm(row[j])))
        loops.append(row[k:]+row[:k])
    assert len(loops)==2
    inside,neck=sorted(loops,key=lambda row:sum(mm(v).z for v in row)/len(row))
    assert len(neck)==88
    bmesh.ops.delete(bm,geom=list(remove),context='FACES')
    def theta(row):
        r=np.unwrap([angle(mm(v)) for v in row]);return np.r_[r,r[0]+tau]
    rings=[(neck,theta(neck),.0)]
    # Fold the pile over the upper and lower lips, with low frequency
    # variation across the width and smaller cushions along the silhouette.
    count=104
    levels=[(96.8,82.5),(103.3,81.6),(108.2,78.4),(111.7,73.9),(113.7,67.4),(113.9,60.3),
            (113.2,51.4),(112.8,41.7),(113.4,32.7),(113.85,25.1),(112.8,18.3),(109.7,11.8),
            (104.6,6.93),(98.7,4.21),(91.4,4.82),(85.9,8.63)]
    for j,(r,h) in enumerate(levels):
        row=[];aa=[]
        for i in range(count):
            a=tau*(i+.12+.12*sin(j*1.62+i*1.57))/count
            phase=1.22*j
            dr=1.26*sin(14*a+.24*phase)+.69*cos(27*a-.53*phase)+.83*sin(36*a+.62*phase)+.57*cos(43*a+.77*phase)
            z=h+.83*cos(16*a+.3*phase)+.71*sin(29*a+.6*phase)+.58*cos(37*a-.73*phase)
            dr*=.72
            p=Vector((-34+(r+dr)*sin(a),-.977*(r+dr)*cos(a),h+.72*(z-h)))
            row.append(vert(p,interpolate(p)));aa.append(a)
        rings.append((row,np.r_[aa,aa[0]+tau],[7,14,20,26,32,40,49,59,68,77,84,91,98,105,112,119][j]))
    rings.append((inside,theta(inside),130))
    fs=[]
    for k,((a,sa,va),(b,sb,vb)) in enumerate(zip(rings,rings[1:])):
        m=len(a);n=len(b);i=j=0
        while i<m or j<n:
            A=sa[i+1] if i<m else 999;B=sb[j+1] if j<n else 999
            q=[a[i%m]];co=[(sa[i]*5/tau,1-va/139)]
            if A<=B+.018:i+=1;q.append(a[i%m]);co.append((sa[i]*5/tau,1-va/139))
            if B<=A+.018:
                q.append(b[(j+1)%n]);co.append((sb[j+1]*5/tau,1-vb/139));q.append(b[j%n]);co.append((sb[j]*5/tau,1-vb/139));j+=1
            else:q.append(b[j%n]);co.append((sb[j]*5/tau,1-vb/139))
            fs.append(face(q,felt,co))
    bmesh.ops.recalc_face_normals(bm,faces=fs)
    if any(not e.is_contiguous for e in fs[0].edges):bmesh.ops.reverse_faces(bm,faces=fs)
    assert all(e.is_manifold and e.is_contiguous for f in fs for e in f.edges)
    bm.normal_update()
    # Flocked edge strips inherit the adjacent ring weights. No camera-facing
    # cards or drivers. Root intersections stay below the woven surface.
    rng=np.random.default_rng(202612)
    tipcount=0
    # Random surface samples avoid regularly stacked rows. The loop ends
    # lie close along the face and stand up slightly towards the silhouette.
    for j in range(1,15):
        edge=j in (1,2,3,11,12,13,14)
        for i,v in enumerate(rings[j][0]):
            if not edge and rng.random()>.46:continue
            t=rng.random()
            v2=rings[j+1][0][i]
            a=angle(mm(v));s=Vector((cos(a),sin(a),0))
            no=v.normal.lerp(v2.normal,t).normalized()
            right=(s-no*s.dot(no)).normalized();up=no.cross(right)
            twist=rng.uniform(-1.36,1.36) if not edge else rng.uniform(-.51,.51)
            axis=right*cos(twist)+up*sin(twist);Y=no.cross(axis)
            h=rng.uniform(3.3,5.35) if edge else rng.uniform(1.95,3.4)
            if j in (3,11,12):h*=.74
            width=rng.uniform(1.95,3.8)
            org=mm(v).lerp(mm(v2),t)+no*(-1.52 if edge else -1.12)+right*rng.uniform(-1.25,1.25)
            lean=Y*(rng.uniform(2.1,4.7) if edge else rng.uniform(4.6,6.5))*rng.choice([-1.,1.])+axis*rng.uniform(-.88,.88)
            row=[];w=interpolate(org)
            for x,z in [(-1,0),(1,0),(1,1),(-1,1)]:
                p=org+axis*(width*x)+no*(h*z)+lean*z
                row.append(vert(p,w))
            b=int(rng.integers(0,4));u0=(b+.012)/4;u1=(b+.988)/4
            face(row,tip,[(u0,.008),(u1,.008),(u1,.992),(u0,.992)])
            tipcount+=1
    return len(inside),tipcount
inside,tipcount=cuff()
bm.normal_update();bm.verts.index_update();bm.to_mesh(me);bm.free();me.update()
P=out/'review' if draft else out
sc.cycles.samples=6 if draft else 15;sc.cycles.transparent_max_bounces=24
def shots(sc,folder,draft):
    for name,ctr,fwd,width,w,h in [('coal',(20,-70,127),(.394,-.95,.12),75,930,820),
                                  ('brim',(-34,0,42),(0,-1,-.035),249,1400,608),
                                  ('cuff',(-53,-98,47),(-.16,-1,-.08),113,950,820)]:
        if 'rimcheck' in sys.argv and name!='coal':continue
        camera(sc,ctr,fwd,width)
        if 'rimcheck' in sys.argv:render(sc,folder/'rimcheck.png',930,820);return
        render(sc,folder/(name+'.png'),int(w*.74) if draft else w,int(h*.74) if draft else h)
    compose(sc,o,11);render(sc,folder/'hero.png',860 if draft else 1360)
compose(sc,o,11)
if not draft:
    report=export(sc,o,src,out)
    report.update(charcoal_vertices=coalv,charcoal_triangles=coalf,upper_seam=88,inside_seam=inside,tip_count=tipcount)
    save(sc,o,out)
shots(sc,P,draft)
if not draft:
    sc.cycles.samples=9
    for name,ctr,fw,w in [('rear',(-19,0,141),(.49,.86,.17),380),('lining',(-30,0,57),(-.12,-.7,-1.23),282)]:
        camera(sc,ctr,fw,w);render(sc,out/(name+'.png'),880)
    report['roundtrip']=readback(out)
    doc(out/'validation.json',report)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    sc=bpy.context.scene;o=next(o for o in sc.objects if o.type=='MESH')
    sc.frame_set(1);sc.cycles.samples=10
    shots(sc,out/'review',False)
    print('OK V6')
