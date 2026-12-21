"""Weighted local surface subdivision and swept accessories, millimetres in Blender space."""
import sys,math
from math import sin,cos,tau,pi
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from atelier_survey import *
from mathutils import Vector
from collections import defaultdict
def blend(weights):
    accum=defaultdict(float)
    for w,t in weights:
        for k,v in w.items():accum[k]+=v*t
    w=dict(sorted(accum.items(),key=lambda p:-p[1])[:4])
    return {k:v/sum(w.values()) for k,v in w.items() if v>0}
def bounded(p,limit):return p*(limit/p.length) if p.length>limit else p
def mm(v):return v.co*1000
def shift(v,d):
    v.co+=d*.001
    for key in keys:v[key]+=d*.001
def vert(p,w):
    v=bm.verts.new(Vector(p)*.001)
    for key in keys:v[key]=v.co
    for k,val in w.items():v[skin][k]=val
    return v
def face(vs,idx,coords=None):
    f=bm.faces.new(vs);f.material_index=idx;f.smooth=True
    if coords:
        for l,xy in zip(f.loops,coords):l[uv].uv=xy
    return f
def finish(fs):
    bmesh.ops.recalc_face_normals(bm,faces=fs)
    assert all(e.is_contiguous and e.is_manifold for f in fs for e in f.edges)
def weight(v):return dict(v[skin].items())
def nearest(p,grp):
    pts,ws=lookup[grp];l=np.sum((pts-np.array(p))**2,axis=1)
    return blend([(ws[j],1/(l[j]+1.5)) for j in np.argpartition(l,3)[:4]])
def addmat(mat):
    me.materials.append(mat)
    return len(me.materials)-1
def metal():return addmat(material('MAT_MilledBrass',(.94,.484,.091),.218,.876,coat=.18))
def tube(pts,r,n,idx,weightfn,pitch=14,ref=Vector((0,-1,0))):
    rows=[];fs=[];length=0;pts=list(map(Vector,pts))
    for j,p in enumerate(pts):
        a=pts[max(j-1,0)];b=pts[min(j+1,len(pts)-1)]
        tg=(b-a).normalized()
        if abs(tg.dot(ref))>.987:ref=tg.orthogonal().normalized()
        side=tg.cross(ref).normalized();ref=side.cross(tg).normalized()
        length+=(p-a).length
        z=r[j] if isinstance(r,list) else r
        row=[vert(p+z*(cos(tau*k/n)*ref+sin(tau*k/n)*side),weightfn(p)) for k in range(n)]
        rows.append((row,length/pitch))
    for (a,u),(b,v) in zip(rows,rows[1:]):
        for j in range(n):
            k=(j+1)%n
            fs.append(face([a[j],a[k],b[k],b[j]],idx,[(j/n,u),((j+1)/n,u),((j+1)/n,v),(j/n,v)]))
    for row,h in (rows[0],rows[-1]):fs.append(face(row,idx,[(k/n,h) for k in range(n)]))
    finish(fs)
def closed_cut(vs):
    border={v for t in vs for e in t.link_edges for v in e.verts if v not in vs}
    bmesh.ops.delete(bm,geom=list(vs),context='VERTS')
    edges=[e for v in border if v.is_valid for e in v.link_edges if e.is_boundary and all(k in border for k in e.verts)]
    if edges:
        fill=bmesh.ops.holes_fill(bm,edges=list(set(edges)),sides=0)['faces']
        for f in fill:
            f.material_index=0;f.smooth=True
            for l in f.loops:
                adj=next((q for q in l.vert.link_loops if q.face not in fill),None)
                if adj:l[uv].uv=adj[uv].uv
        assert not any(e.is_boundary for e in edges)
def split():
    # Split only complete edges. Each triangle handles 0/1/2/3 split edges
    # explicitly. Shared edge midpoints are never duplicated at UV seams.
    candidate={f for f in bm.faces if f.material_index==0 or i==5 and f.material_index==1}
    def gain(g):
        if i==1:return {0:.77,1268:.81}.get(g,0)
        if i==2:return {0:.69,1680:.84,2924:.61}.get(g,0)
        if i==3:return {0:.91,1070:.89,1436:.89,1774:.8,2031:.8,2835:.74,2895:.74,3512:.74,3572:.74}.get(g,0)
        if i==4:return .87 if g in (0,1792,2016) else .59
        if i==5:return .89 if g in (0,2698) else .66 if g>=3500 else .78
        if i==6:return .7
        if i==7:return .83 if g==0 else .67 if g==913 else .8
        if i==8:return .47 if g==0 else .51 if g==1459 else .74 if g in (1811,897) else 0
        if i==9:return .96 if g==0 else .81 if g==2253 else .6
        if i==10:return .94
        return .62 if g==0 else .89
    candidate={f for f in candidate if gain(group[f.verts[0]]) and len(f.verts)==3}
    frozen={v for f in bm.faces if f not in candidate for v in f.verts}
    moves={};mid={};vco={}
    def amount(v):
        if v in frozen or not v.is_manifold or v.co.z<=.005:return 0
        return gain(group[v])
    for v in list(bm.verts):
        if v in frozen or len(v.link_edges)<3:continue
        ns=[e.other_vert(v) for e in v.link_edges]
        wt=amount(v)*(.5625 if len(ns)==3 else .375)
        d=(sum((mm(t) for t in ns),Vector())/len(ns)-mm(v))*wt
        if i==6 and v.co.z>.169:wt*=.18;d*=.18
        limit=1.75 if i!=8 else .92
        moves[v]=bounded(d,limit)
    for e in list(bm.edges):
        if not e.is_manifold or not all(f in candidate for f in e.link_faces):continue
        a,b=e.verts
        if e.calc_length()<.0011 or (max(a.co.z,b.co.z)<.005 and i!=1):continue
        if i==6 and min(a.co.z,b.co.z)>.168:continue
        if i==10 and min(a.co.z,b.co.z)>.213:continue
        if i==4 and group[a] in (2186,2343,2651) and e.calc_length()<.0048:continue
        if i==5 and group[a]==1584 and e.calc_length()<.004:continue
        if i==7 and group[a] in (2157,2743):continue
        opp=[v for f in e.link_faces for v in f.verts if v not in (a,b)]
        if len(opp)!=2:continue
        h=(mm(a)+mm(b))*.5
        d=bounded(((mm(opp[0])+mm(opp[1]))*.5-h)*(.125*(amount(a)+amount(b))),1.35 if i!=8 else .72)
        v=vert(h+d,blend([(weight(a),.5),(weight(b),.5)]))
        mid[e]=v;group[v]=group[a]
    for v,d in moves.items():shift(v,d)
    old=[];orphan=set()
    for f in sorted(candidate,key=lambda f:f.index):
        loops=list(f.loops)
        ids=[j for j,l in enumerate(loops) if l.edge in mid]
        if not ids:continue
        start=ids[0]
        if len(ids)==2:start=next(j for j in ids if (j+1)%3 in ids)
        ls=loops[start:]+loops[:start]
        vs=[l.vert for l in ls]+[mid.get(l.edge) for l in ls]
        xy=[l[uv].uv.copy() for l in ls]
        xy.extend([(xy[j]+xy[(j+1)%3])*.5 for j in range(3)])
        patterns={1:((0,3,2),(3,1,2)),2:((0,3,2),(3,4,2),(3,1,4)),3:((0,3,5),(1,4,3),(2,5,4),(3,4,5))}
        for idset in patterns[len(ids)]:face([vs[j] for j in idset],f.material_index,[xy[j] for j in idset])
        old.append(f);orphan.update(f.edges)
    bmesh.ops.delete(bm,geom=old,context='FACES_ONLY')
    bmesh.ops.delete(bm,geom=[e for e in orphan if e.is_wire],context='EDGES')
    bm.normal_update()
    print('SUBDIV',i,len(mid),flush=True)
def prepare(o,num):
    global i,bm,me,uv,skin,keys,group,lookup
    i=num;me=o.data
    bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table();bm.normal_update()
    uv=bm.loops.layers.uv.active;skin=bm.verts.layers.deform.verify();keys=list(bm.verts.layers.shape.values())
    ids=np.load(Q/f'groups{i}.npy')
    group={v:int(ids[v.index]) for v in bm.verts}
    lookup={}
    for g in np.unique(ids):
        points=[bm.verts[j] for j in np.where(ids==g)[0]]
        lookup[g]=(np.array([mm(v) for v in points]),[weight(v) for v in points])
    for n in me.materials[0].node_tree.nodes:
        if n.type!='TEX_IMAGE':continue
        for name in ('BaseColor','Normal','ORM'):
            if name+'_4K' not in n.image.name:continue
            tex=bpy.data.images.load(str(Q/f'{i}_{name}.png'),check_existing=False)
            tex.colorspace_settings.name=n.image.colorspace_settings.name
            tex.pack();n.image=tex
    from atelier_props import cut,details
    cut(globals())
    split()
    details(globals())
    if i in (3,4,5,9):
        from atelier_confection import tailor
        tailor(globals())
    if i in (1,6,12):
        from atelier_fleece import dress
        dress(globals(),o)
    bm.normal_update();bm.verts.index_update();bm.to_mesh(me);bm.free();me.update()
