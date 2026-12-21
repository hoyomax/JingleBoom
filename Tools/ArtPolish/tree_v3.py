"""Split actual props, preserving world-space positions and extracting the measured light path."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from v3_core import *
import bmesh,json
from math import cos,sin,tau
sc,o,src=read(1,True);out=V3/src.stem
me=o.data;bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
uv=bm.loops.layers.uv.active
pal=json.loads((out/'swatches.json').read_text())
def lin(s): return s/12.92 if s<=.04045 else ((s+.055)/1.055)**2.4
def metal(name,k):
    rgb=pal[str(k)]['BaseColor'];_,rough,metal=pal[str(k)]['ORM']
    return material(name,tuple(map(lin,rgb)),rough=rough,metal=metal,coat=.15)
xyz=np.array([v.co for v in me.vertices],dtype=float)*1000
def swatch(v):
    p=np.array(bm.verts[v].link_loops[0][uv].uv)
    i=min(pal,key=lambda k: np.linalg.norm(pal[k]['uv']-p))
    assert np.linalg.norm(pal[i]['uv']-p)<.0001
    return pal[i]
islands={min(c):sorted(c) for c in parts(me)}
def part(first,n):
    assert islands[first]==list(range(first,first+n))
    return xyz[first:first+n]
layout={'lights':[],'balls':[]}
wire=(part(2070,370)[:368].reshape((-1,4,3)).mean(1)+part(2440,370)[:368].reshape((-1,4,3)).mean(1))*.5
seq=[]
for i in range(15):
    first=2810+i*31
    socket=part(first,12).mean(0)
    ring=part(first+12,19)[6:12]
    center=ring.mean(0)
    radius=np.linalg.norm(ring-center,axis=1).mean()*.001
    k=int(np.argmin(np.linalg.norm(wire-socket,axis=1)))
    assert np.linalg.norm(wire[k]-socket)<1.35
    seq.append(k)
    layout['lights'].append(dict(xyz=gltf(center),color=swatch(first+12)['BaseColor'],radius=round(float(radius),8)))
assert seq==sorted(set(seq))
props=[];firsts=[3275,3347,3419]
for i,first in enumerate(firsts):
    body=part(first,52);cap=part(first+52,12);hook=part(first+64,8)
    center=body[:2].mean(0);pivot=hook[4:].mean(0)
    assert np.linalg.norm(hook[:4].mean(0)-cap[6:].mean(0))<.0001
    assert swatch(first)==pal[str(5+i)]
    idx=range(first,first+72)
    faces=[f for f in me.polygons if f.vertices[0] in idx]
    assert all(all(j in idx for j in f.vertices) for f in faces)
    # Retain every original face, including the suspension hook, centred on
    # the upper cross-section of that hook. No axis reorientation or scaling.
    geometry=[[j-first for j in f.vertices] for f in faces]
    name=f'ball{i+1:02d}'
    props.append((name,pivot,xyz[first:first+72].copy(),geometry,center))
    layout['balls'].append(dict(xyz=gltf(pivot),asset=name+'.glb',length=round(float(np.linalg.norm(center-pivot)*.001),9)))
doc(out/'layout.json',layout)
print('LAYOUT',layout,flush=True)
for n in me.materials[0].node_tree.nodes:
    if n.type!='TEX_IMAGE' or not ('BaseColor' in n.image.name or 'Emissive' in n.image.name):continue
    path=out/(n.image.name.split('.png')[0].replace('T_01','T_Low01')+'.png')
    img=bpy.data.images.load(str(path),check_existing=False)
    img.colorspace_settings.name=n.image.colorspace_settings.name;img.pack();n.image=img
# These were complete disconnected islands, so removing them cannot open a hole
# on the hat. The fixed half of each suspension wire goes into the main mesh.
bmesh.ops.delete(bm,geom=[bm.verts[k] for k in range(3275,3491)],context='VERTS')
skin=bm.verts.layers.deform.verify();keys=list(bm.verts.layers.shape.values())
root=o.vertex_groups['hat_root'].index
gold=metal('MAT_BrassHook',5);me.materials.append(gold);gidx=len(me.materials)-1
def support(p,dst):
    p=Vector(p);to=Vector(dst)
    axis=(to-p).normalized();side=axis.cross(Vector((0,0,1))).normalized();up=side.cross(axis)
    rows=[];faces=[]
    for fac,r in [(-.028,1.4),(.085,1.4),(.15,.83),(.58,.83),(1.05,.87)]:
        c=p.lerp(to,fac)+up*(max(0,4*fac*(1-fac))*min(3,(to-p).length*.19))
        row=[]
        for i in range(7):
            theta=tau*i/7
            v=bm.verts.new((c+r*(cos(theta)*side+sin(theta)*up))*.001)
            for key in keys:v[key]=v.co
            v[skin][root]=1;row.append(v)
        rows.append(row)
    for a,b in zip(rows,rows[1:]):
        for i in range(7):
            f=bm.faces.new([a[i-1],a[i],b[i],b[i-1]]);f.smooth=True;faces.append(f)
    for row in [rows[0],rows[-1]]:faces.append(bm.faces.new(row))
    for f in faces:f.material_index=gidx
    bmesh.ops.recalc_face_normals(bm,faces=faces)
    assert all(e.is_manifold for f in faces for e in f.edges)
for name,pivot,*_ in props:
    dist=np.linalg.norm(wire-pivot,axis=1)
    ix=int(np.argmin(dist))
    support(pivot,wire[ix]);print('fixed',name,ix,round(dist[ix],3))
bm.normal_update();bm.verts.index_update();bm.to_mesh(me);bm.free();me.update()
compose(sc,o,1);sc.cycles.samples=8
report=export(sc,o,src,out)
m,buf=parse(out/(src.stem+'.glb'))
basepos=np.concatenate([array(m,buf,t['attributes']['POSITION']) for t in m['meshes'][0]['primitives']])
def match(a,b):
    # Compare every target point against a mesh with possible normal-split duplicates.
    return float(max(np.min(np.linalg.norm(b-pt,axis=1)) for pt in a))
def glpoints(x):return np.array([gltf(v) for v in x])
assert match(glpoints(xyz[2810:3275]),basepos)<1.e-7
assert all(min(np.min(np.linalg.norm(basepos-pt,axis=1)) for pt in glpoints(xyz[k:k+52]))>1.e-7 for k in firsts)
fitted=[];checks=[]
for i,(name,anchor,pts,polys,center) in enumerate(props):
    mesh=bpy.data.meshes.new(name+' • Pendant')
    mesh.from_pydata((pts-anchor)*.001,[],polys)
    mesh.materials.append(metal('MAT_Ornament_'+['Gold','Cobalt','Cranberry'][i],i+5));mesh.materials.append(gold)
    cut=bmesh.new();cut.from_mesh(mesh);cut.verts.ensure_lookup_table()
    for f in cut.faces:
        f.material_index=int(f.verts[0].index>=52);f.smooth=True
    edges=[e for e in cut.edges if e.is_boundary]
    new=bmesh.ops.holes_fill(cut,edges=edges,sides=6)['faces']
    for f in new:f.material_index=1;f.smooth=False
    assert len(new)==3 and all(e.is_manifold for e in cut.edges)
    bmesh.ops.recalc_face_normals(cut,faces=list(cut.faces));cut.normal_update();cut.to_mesh(mesh);cut.free()
    mesh.update()
    obj=bpy.data.objects.new(name,mesh);sc.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
    file=out/(name+'.glb')
    bpy.ops.export_scene.gltf(filepath=str(file),export_format='GLB',use_selection=True,export_animations=False,
        export_morph=False,export_skins=False,export_yup=True)
    m,buf=parse(file)
    assert len(m['meshes'])==len(m['nodes'])==1 and not set(('skins','animations')).intersection(m)
    assert not set(('matrix','translation','rotation','scale')).intersection(m['nodes'][0])
    pos=np.concatenate([array(m,buf,t['attributes']['POSITION']) for t in m['meshes'][0]['primitives']])
    rebuilt=np.array(layout['balls'][i]['xyz'])+pos
    err=max(match(glpoints(pts),rebuilt),match(rebuilt,glpoints(pts)))
    assert err<1.e-7
    checks.append(dict(asset=file.name,center_xyz=gltf(center),anchor_xyz=gltf(anchor),max_error_m=err,vertices_restored=len(pts),closed=True,sha256=sha(file)))
    obj.location=Vector(anchor)*.001;obj['origin']='Original top hook centre';fitted.append(obj)
report.update(lights=len(seq),wire_stations=seq,balls=checks,static_ball_islands=0)
doc(out/'validation.json',report)
bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
compose(sc,o,1);save(sc,o,out)
render(sc,out/'hero.png',1080)
for obj in fitted:obj.hide_render=True
render(sc,out/'bare.png',1080)
for obj in fitted:obj.hide_render=False
camera(sc,(-23,-79,119),(-.38,-1,.14),244);render(sc,out/'detail.png',1200,850)
report['roundtrip']=readback(out)
for prop in checks:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(out/prop['asset']),merge_vertices=False)
    x,=[x for x in bpy.context.scene.objects if x.type=='MESH']
    assert x.location.length<1.e-8
report['ball_roundtrip']=True;doc(out/'validation.json',report)
print('OK 01',flush=True)
