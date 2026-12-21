"""Repair an entire stocking, preserving approved toe, expressions and bind matrices."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from sock_studio import *
from mathutils import Vector
from math import sqrt
sc,o=load_sock();me=o.data
P=out/'review' if 'draft' in sys.argv else out
for n in me.materials[0].node_tree.nodes:
    if n.type=='TEX_IMAGE':
        mapped=out/(n.image.name.split('.png')[0].replace('T_Loops','T_Full')+'.png')
        tex=bpy.data.images.load(str(mapped),check_existing=False)
        tex.colorspace_settings.name=n.image.colorspace_settings.name;tex.pack();n.image=tex
# Packed maps in v4 have a Loops prefix.
def slot(name,tex,rough,metal=0,coat=0):
    mat=material(name,(1,1,1),rough,metal=metal,coat=coat,tex=out/('T_'+tex+'.png'))
    me.materials.append(mat)
    return len(me.materials)-1
mint=slot('MAT_Peppermint','Mint',.196,0,.42)
ruby=slot('MAT_ClaretKnit','Crimson',.78)
flax=slot('MAT_HoneyFlax','Flax',.79)
patch=slot('MAT_Canvas','Patchwork',.87)
rock=slot('MAT_Anthracite','Cinder',.38,.18,.03)
darn=slot('MAT_Stockinette','Darn',.79)
fleece=slot('MAT_Shearling','Sherpa',.93)
for idx in [darn,fleece]:
    mat=me.materials[idx];p=mat.node_tree.nodes.get('Principled BSDF');p0=me.materials[0].node_tree.nodes.get('Principled BSDF')
    normal=mat.node_tree.nodes.new('ShaderNodeNormalMap');normal.location=(-270,-260)
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.location=(-585,-265)
    tex.image=bpy.data.images.load(str(out/('T_Darn_N.png' if idx==darn else 'T_Sherpa_N.png')))
    tex.image.colorspace_settings.name='Non-Color';tex.image.pack()
    normal.inputs['Strength'].default_value=.73 if idx==darn else .91
    mat.node_tree.links.new(tex.outputs[0],normal.inputs['Color']);mat.node_tree.links.new(normal.outputs[0],p.inputs['Normal'])
    for key in ('Sheen Weight','Sheen Roughness','Sheen Tint','Subsurface Weight','Subsurface Scale','Specular IOR Level','Coat Weight','Coat Roughness'):
        p.inputs[key].default_value=p0.inputs[key].default_value
bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
uv=bm.loops.layers.uv.active;skin=bm.verts.layers.deform.verify();keys=list(bm.verts.layers.shape.values())
def mm(v):return v.co*1000
def put(v,p):
    v.co=Vector(p)*.001
    for key in keys:v[key]=v.co
base={v for f in bm.faces if f.material_index==0 for v in f.verts}
initial={v:mm(v) for v in base}
old=[206,405,210,213,390,389,516,309,261,180,311,289,186,359,288,209,436,368,343,350,573,435,432,256]
cut=[bm.verts[i] for i in old];base.difference_update(cut)
bmesh.ops.delete(bm,geom=cut,context='VERTS')
loose=[e for e in bm.edges if e.is_wire]
if loose:bmesh.ops.delete(bm,geom=loose,context='EDGES')
boundary=[e for e in bm.edges if e.is_boundary and e.verts[0] in base]
print('EXCISE',len(cut),len(loose),len(boundary))
assert len(boundary)==6
for f in bmesh.ops.holes_fill(bm,edges=boundary,sides=8)['faces']:
    f.material_index=ruby;f.smooth=True
    for l in f.loops:l[uv].uv=(l.vert.co.x*42,l.vert.co.y*42)
bm.normal_update()
U=Vector((.46,-.888,0)).normalized();V=Vector((0,0,1));F=U.cross(V)*-1;F=Vector((-.888,-.46,0)).normalized()
C=Vector((-27,0,136))
pins=[Vector(p) for p in [(-65,86,115),(-10,-56,246),(-64,-54,211),(21,-54,161),(25,-73,93)]]
for center,rad in zip(pins,[9.2,6.4,8.3,6.4,9.5]):
    cluster=[v for v in base if (mm(v)-center).length<rad]
    bmesh.ops.pointmerge(bm,verts=cluster,merge_co=center*.001)
    base={v for v in base if v.is_valid}
    anchor=min(base,key=lambda v:(mm(v)-center).length);put(anchor,center)
    normal=Vector((center.x*.002,-1,.5 if center.z>190 else .23))
    if center.y>0:normal.y=1
    right=Vector((1,0,0));up=normal.cross(right).normalized()
    for f in anchor.link_faces:
        f.material_index=darn;f.smooth=True
        for l in f.loops:l[uv].uv=(mm(l.vert).dot(right)/54,mm(l.vert).dot(up)/54)
print('AFTER CLOSURE',len([e for e in bm.edges if not e.is_manifold]),flush=True)
# Preserve natural textile ridges but relax deep scans around the old patch
# and knots before stitching. Do not change any vertex of the face.
smooth={}
for v in base:
    p=mm(v);x,y,z=p
    t=p-C;s,h,d=t.dot(U),t.dot(V),t.dot(F)
    if -76<s<58 and -36<h<65 and d>65:smooth[v]=.395
    if min((p-pin).length for pin in pins)<10:smooth[v]=.375
    if z<73:smooth[v]=.155 if z>9 else .10
    if x>66:continue
    if any(e.calc_face_angle(0)>2.45 for e in v.link_edges) and not (x>0 and 91<z<165):smooth[v]=.365
# Push the scanned dark stone fully under the new angular gemstone, keeping the
# red knitted welt at the edges. Reproject the adjacent transition to knit.
for v in base:
    p=mm(v)
    if p.y> -40:continue
    nn=Vector((.384,-.917,.104)).normalized();axis=V.cross(nn).normalized();vup=nn.cross(axis)
    d=p-Vector((20.7,-72.6,126.8));x=d.dot(axis);z=d.dot(vup)
    q=math.hypot(x/25.5,z/26.3)
    if q<1.12:put(v,p-nn*(max(0,d.dot(nn)+5.5)*min(1,(1.12-q)*4.5)))
for j in range(3):
    dest={}
    for v,k in smooth.items():
        near=[e.other_vert(v) for e in v.link_edges]
        p=mm(v)
        if not near:continue
        d=sum((mm(t) for t in near),Vector())/len(near)-p
        dest[v]=p+d*min(k,1.08/max(.00001,d.length))
    for v,p in dest.items():put(v,p)
bm.normal_update()
surface=BVHTree.FromBMesh(bm)
refs=[v for v in base if v.is_valid];pts=np.asarray([mm(v) for v in refs])
refweights=[dict(v[skin].items()) for v in refs]
def weights(p):
    d=np.sum((pts-p)**2,axis=1)
    ws={}
    for i in np.argpartition(d,5)[:5]:
        for g,w in refweights[i].items():ws[g]=ws.get(g,0)+w/(d[i]+13)
    ws=dict(sorted(ws.items(),key=lambda x:-x[1])[:4])
    return {k:v/sum(ws.values()) for k,v in ws.items()}
def vert(p,ws=None):
    v=bm.verts.new(Vector(p)*.001)
    for key in keys:v[key]=v.co
    for g,w in (ws or weights(np.array(p))).items():v[skin][g]=w
    return v
def face(row,idx,coords=None,smooth=True):
    f=bm.faces.new(row);f.material_index=idx;f.smooth=smooth
    for j,l in enumerate(f.loops):l[uv].uv=coords[j] if coords else (.5,.5)
    return f
from sock_retopo import remove_pleats
remove_pleats(globals())
surface=BVHTree.FromBMesh(bm)
def close(fs):
    bmesh.ops.recalc_face_normals(bm,faces=fs)
    assert all(e.is_manifold and e.is_contiguous for f in fs for e in f.edges)
def sweep(axis,slot,r,n=6,pitch=10,const=None,ref=(0,1,0)):
    # Parallel transport keeps the peppermint spiral continuous at the hook.
    pts=[Vector(p) for p in axis];ws=const
    radius=r if isinstance(r,list) else [r]*len(pts)
    prev=Vector(ref);length=0;rows=[];fs=[]
    for i,p in enumerate(pts):
        a=pts[max(0,i-1)];b=pts[min(len(pts)-1,i+1)]
        tg=(b-a).normalized()
        if abs(prev.dot(tg))>.997:prev=tg.orthogonal().normalized()
        side=tg.cross(prev).normalized();perp=side.cross(tg).normalized();prev=perp
        length+=(p-a).length
        ring=[];w=ws or weights(np.array(p))
        for j in range(n):
            t=tau*j/n
            ring.append(vert(p+radius[i]*(sin(t)*side+cos(t)*perp),w))
        rows.append((ring,length/pitch))
    for (a,s),(b,t) in zip(rows,rows[1:]):
        for j in range(n):
            k=(j+1)%n
            fs.append(face([a[j],a[k],b[k],b[j]],slot,[(j/n,s),((j+1)/n,s),((j+1)/n,t),(j/n,t)]))
    for ring,t in [rows[0],rows[-1]]:
        fs.append(face(ring,slot,[(j/n,t) for j in range(n)]))
    close(fs)
def cane():
    base=Vector((-40.85,-51.4,219.4));up=Vector((-.055,-.105,1)).normalized()
    side=Vector((-.97,-.245,0));side=(side-up*side.dot(up)).normalized()
    mid=base+up*49;radius=8.98;R=22.1
    path=[base,base+up*21,mid];radii=[radius]*3
    for i in range(1,25):
        a=i*pi/24;path.append(mid+R*((1-cos(a))*side+sin(a)*up));radii.append(radius)
    cap=path[-1]-up*15;path.append(cap);radii.append(radius)
    for j in range(1,7):
        a=pi*.495*j/6;path.append(cap-radius*sin(a)*up);radii.append(radius*cos(a))
    sweep(path,mint,radii,n=20,pitch=32.6,const=weights(np.array(base+up*7)))
cane()
if 'quick' not in sys.argv:
    from sock_details import tailor
    tailor(globals())
# Normalize any weights combined during the weld before the GLB exporter.
reduced=0
for v in bm.verts:
    if len(v[skin])>4:
        values=sorted(v[skin].items(),key=lambda x:-x[1])
        total=sum(v for g,v in values[:4])
        for g,w in values[4:]:del v[skin][g]
        for g,w in values[:4]:v[skin][g]=w/total
        reduced+=1
print('NORMALIZED',reduced,flush=True)
bm.normal_update();bm.verts.index_update();bm.to_mesh(me);bm.free();me.update()
from sock_studio import closeshots
draft='draft' in sys.argv;sc.cycles.samples=5 if draft else 13
compose(sc,o,11)
if not draft:
    report=export(sc,o,src,out)
    save(sc,o,out)
render(sc,P/('draft.png' if draft else 'hero.png'),860 if draft else 1500)
closeshots(sc,o,P,660 if draft else 980,'new_' if draft else '')
if not draft:
    views(sc,o,out,970)
    compose(sc,o,11,'face');sc.camera.data.ortho_scale=.072;render(sc,out/'face.png',860)
    sc.frame_set(CUES[11][0][0]);render(sc,out/'blink.png',740)
    report['roundtrip']=readback(out)
    doc(out/'validation.json',report);print('OK FULL')
