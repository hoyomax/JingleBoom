"""Jingle Bell • run in a fresh background session. Units below are decimetres."""
import bpy,bmesh,sys,os,math,json,random,collections
from pathlib import Path
from math import *
from mathutils import Vector as V, Matrix, Euler, Quaternion
assert bpy.app.background
B=bpy.data
OUT=Path(__file__).resolve().parents[1]
tex=OUT/'Textures'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name='Jingle Bell  |  Gift launcher'
s.render.fps=30;s.frame_start=1;s.frame_end=192
s.render.resolution_percentage=100;s.render.resolution_x=1600;s.render.resolution_y=1200
s.unit_settings.system='METRIC'
S=.10; X=V((1,0,0));Y=V((0,1,0));Z=V((0,0,1));O=V((0,0,0))
random.seed(352)
def rad(a):return V((0,-sin(a),cos(a)))
def tanv(a):return V((0,-cos(a),-sin(a)))
def P(x,r,a):return X*x+rad(a)*r
def unhex(col):
    return tuple(((k/255+.055)/1.055)**2.4 if k>10 else k/3294.6 for k in bytes.fromhex(col))+(1,)
def mat(name,c,m=.0,r=.45,atlas=None,light=0,coat=0):
    a=B.materials.new('M_'+name);a.use_nodes=True;a.diffuse_color=unhex(c);a.metallic=m;a.roughness=r
    tr=a.node_tree; add=tr.nodes.new; link=tr.links.new
    sh=next(n for n in tr.nodes if n.type=='BSDF_PRINCIPLED')
    sh.inputs['Base Color'].default_value=unhex(c);sh.inputs['Metallic'].default_value=m;sh.inputs['Roughness'].default_value=r
    sh.inputs['Coat Weight'].default_value=coat;sh.inputs['Coat Roughness'].default_value=.22
    if light:
        sh.inputs['Emission Color'].default_value=unhex(c);sh.inputs['Emission Strength'].default_value=light
    if atlas:
        def im(n,h,nc=False):
            t=add('ShaderNodeTexImage'); t.location=(-950,h); t.image=B.images.load(str(tex/(n+'.png')),check_existing=True)
            if nc:t.image.colorspace_settings.name='Non-Color'
            return t.outputs[0]
        link(im(atlas+('_Color' if atlas!='Dial' else ''),500),sh.inputs['Base Color'])
        if atlas!='Dial':
            sep=add('ShaderNodeSeparateColor');sep.location=(-505,110); link(im(atlas+'_ORM',130,True),sep.inputs[0])
            link(sep.outputs[1],sh.inputs['Roughness']);link(sep.outputs[2],sh.inputs['Metallic'])
            nm=add('ShaderNodeNormalMap');nm.location=(-495,-210);link(im(atlas+'_Normal',-233,True),nm.inputs['Color'])
            link(nm.outputs[0],sh.inputs['Normal'])
    return a
red=mat('01 • Oxblood enamel','B62E25',.26,.35,'Garnet')
frost=mat('02 • Snowflake print','AD302D',.24,.36,'Frost')
bore=mat('03 • Inner chimney','582621',.5,.44,'Bore')
recv=mat('04 • HOYO-BooM','AA352E',.23,.36,'Receiver')
candy=mat('05 • Peppermint','F1E6D3',.16,.37,'Peppermint')
stripe=mat('06 • Candy cane','ECDBC3',.25,.35,'CandyRing')
gold=mat('07 • Aged brass','D4A76B',.9,.34,'Gilt')
green=mat('08 • Spruce lacquer','28754C',.4,.33,'Fir')
steel=mat('09 • Oiled nickel','9A948C',.91,.36,'Steel')
dial=mat('10 • North Pole instrument','F7ECC9',.07,.32,'Dial',coat=.44)
dark=mat('11 • Graphite gasket','28211E',.42,.46)
brown=mat('12 • Smoked bronze','755944',.7,.454)
chrome=mat('13 • Piston silver','C4C7C4',.9,.218)
shine=mat('14 • Polished chime','EFC273',.89,.249)
ribbon=mat('15 • Silk satin','CB2527',.49,.295,coat=.24)
lip=mat('16 • Selvedge','F04B3E',.52,.31)
holly=mat('17 • Holly','3E712E',.17,.33,coat=.17)
vein=mat('18 • Midrib','879242',.14,.4)
berry=mat('19 • Winter berries','BD2117',.22,.26,coat=.45)
needle=mat('20 • Vermilion','D42213',.25,.26)
coal=mat('21 • Cutout','160E0B',.05,.69)
forest=mat('22 • Balsam','234824',.15,.46)
ice=mat('23 • Snowball proxy','D8EDF4',.1,.31,coat=.18)
lamps=[mat('Fairy light '+str(i),c,.1,.25,light=4.3) for i,c in enumerate(('FFA51B','17BFFF','F6320B','63E624'))]
def col(name):
    c=B.collections.new(name);s.collection.children.link(c);return c
controls=col('00  /  Animation controls')
front=col('01  /  Travelling muzzle')
body=col('02  /  Receiver and breech')
mech=col('03  /  Cylinders and return springs')
lid=col('04  /  Service hatch')
watch=col('05  /  Pressure and release')
deco=col('06  /  Winter trim')
demo=col('07  /  Ball placeholder')
stage=col('STUDIO  /  Lights & camera')
piv={}
def place(ob,where,par,c):
    c.objects.link(ob);piv[ob]=V(where);ob.parent=par;ob.location=S*(piv[ob]-piv.get(par,O))
    return ob
def ctrl(name,w=O,par=None):
    o=place(B.objects.new('CTRL_'+name,None),w,par,controls);o.empty_display_type='PLAIN_AXES';o.empty_display_size=.019
    return o
root=ctrl('Lift_and_kick')
slide=ctrl('Telescope',O,root)
hx,ha,hb=1.49,-.465,1.055
hingep=P(hx,1.074,ha-.06)
hinge=ctrl('Hatch',hingep,root)
gcent=V((1.86,-1.304,-.163))
pin=ctrl('Pressure',gcent,root)
button=ctrl('Push_RED',(-.018,-1.207,-.033),root)
sway=ctrl('Pendulum',(-.018,-1.184,-.384),root)
bell=ctrl('Chime',(-.018,-1.184,-.693),sway)
bow=ctrl('Knot',(-2.215,0,1.043),slide)
wings=[ctrl('Bow_'+suffix,(-2.215,.075*side,1.116),bow) for side,suffix in [(-1,'Near'),(1,'Far')]]
tails=[ctrl('Tail_'+str(i),(-2.215,.12*i,1.079),bow) for i in (-1,1)]
counts={};allmesh=[]
def batch(name,c,par=root,org=None):
    global verts,faces,uvs,mats,idx,flags,obinfo,manual
    obinfo=(name,c,par,V(org) if org is not None else piv[par])
    verts=[];faces=[];uvs=[];mats=[];idx=[];flags=[];manual=set()
def points(v):
    base=len(verts);verts.extend([V(i) for i in v]);return list(range(base,len(verts)))
def face(f,m,uv=None,smooth=True):
    if m is None:return
    if m not in mats:mats.append(m)
    f=list(f);faces.append(f);idx.append(mats.index(m));flags.append(smooth)
    if uv is None:
        vs=[verts[i] for i in f]
        n=(vs[1]-vs[0]).cross(vs[-1]-vs[0]).normalized()
        ax=max(range(3),key=lambda i:abs(n[i]));u=(ax+1)%3;v=(ax+2)%3
        uv=[(.43+p[u]*.82,.49+p[v]*.82) for p in vs]
    uvs.extend(uv)
def finish(sharp=49,orient=True):
    name,c,par,org=obinfo
    me=B.meshes.new('SM_'+name)
    me.from_pydata([(v-org)*S for v in verts],[],faces);me.update()
    for m in mats:me.materials.append(m)
    uv=me.uv_layers.new(name='UVMap')
    for u,st in zip(uv.data,uvs):u.uv=st
    for f,i,flag in zip(me.polygons,idx,flags):f.material_index=i;f.use_smooth=flag
    bm=bmesh.new();bm.from_mesh(me)
    if orient:bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.normal_update()
    for e in bm.edges:
        if e.is_manifold and (e.calc_face_angle(0)>radians(sharp) or tuple(sorted(v.index for v in e.verts)) in manual):
            e.smooth=False
    bm.to_mesh(me);bm.free();me.update()
    ob=place(B.objects.new(me.name,me),org,par,c);allmesh.append(ob)
    counts[name]=sum(len(f.vertices)-2 for f in me.polygons)
    return ob
def basis(axis):
    a=V(axis).normalized(); z=Z if abs(a.z)<.85 else X
    b=(z-z.dot(a)*a).normalized();return a,b,a.cross(b)
def lat(center,axis,profile,n,m,closed=False,caps=False,u=None,start=-pi,repeat=1):
    a,b,c=basis(axis);cen=V(center)
    ring=[]
    for x,r in profile:
        ring.append(points([cen+x*a+r*(cos(start+tau*j/n)*b+sin(start+tau*j/n)*c) for j in range(n)]))
    N=len(ring)
    if u is None:
        u=[.01]
        for i in range(N-1+closed):u.append(u[-1]+dist(profile[i],profile[(i+1)%N]))
        u=[t/(u[-1]+.011) for t in u]
    for i in range(N-1+closed):
        k=(i+1)%N;mt=m[i] if isinstance(m,list) else m
        for j in range(n):
            l=(j+1)%n;v0=j/n*repeat;v1=(j+1)/n*repeat
            face([ring[i][j],ring[i][l],ring[k][l],ring[k][j]],mt,[(u[i],v0),(u[i],v1),(u[i+1],v1),(u[i+1],v0)])
    if caps:
        face(ring[0][::-1],m[0] if isinstance(m,list) else m,smooth=False);face(ring[-1],m[-1] if isinstance(m,list) else m,smooth=False)
    return ring
def cyl(start,end,r,m,n=12,b=0,caps=True):
    delta=V(end)-V(start);h=delta.length
    p=[(0,r),(h,r)] if not b else [(0,r-b),(b,r),(h-b,r),(h,r-b)]
    return lat(start,delta,p,n,m,caps=caps)
def band(x1,x2,r,m,n=36,b=.022,low=None):
    h=low or r-.067
    return lat(O,X,[(x1,h),(x1,r-b),(x1+b,r),(x2-b,r),(x2,r-b),(x2,h)],n,[m,m,m,m,m,None],True,u=[0,.04,.07,.92,.96,.98,1])
def orb(center,r,m,n=10,k=6,scale=(1,1,1)):
    cen=V(center);rings=[]
    for i in range(1,k):
        a=pi*i/k
        rings.append(points([cen+r*V((scale[0]*sin(a)*cos(j*tau/n),scale[1]*sin(a)*sin(j*tau/n),scale[2]*cos(a))) for j in range(n)]))
    top,bt=points([cen+Z*(r*scale[2]),cen-Z*(r*scale[2])])
    for j in range(n):
        l=(j+1)%n
        face([top,rings[0][j],rings[0][l]],m);face([bt,rings[-1][l],rings[-1][j]],m)
        for a,b in zip(rings,rings[1:]):face([a[j],b[j],b[l],a[l]],m)
def tube(path,r,m,n=7,closed=False,cap=False):
    path=list(map(V,path)); N=len(path); rings=[];b=None
    for i,p in enumerate(path):
        d=(path[(i+1)%N if closed else min(i+1,N-1)]-path[i-1 if i or closed else 0]).normalized()
        if b is None: a,b,c=basis(d)
        else:b=(b-d*b.dot(d)).normalized();c=d.cross(b)
        rad0=r[i] if isinstance(r,list) else r
        rings.append(points([p+rad0*(cos(j*tau/n)*b+sin(j*tau/n)*c) for j in range(n)]))
    for i in range(N-1+closed):
        a=rings[i];b=rings[(i+1)%N]
        for j in range(n):
            l=(j+1)%n
            face([a[j],a[l],b[l],b[j]],m,[(i/N,j/n),(i/N,(j+1)/n),((i+1)/N,(j+1)/n),((i+1)/N,j/n)])
    if cap:face(rings[0][::-1],m,smooth=False);face(rings[-1],m,smooth=False)
def torus(center,axis,R,r,m,n=18,k=6):
    a,b,c=basis(axis);tube([V(center)+R*(b*cos(j*tau/n)+c*sin(j*tau/n)) for j in range(n)],r,m,k,True)
def prism(center,h,v,coords,depth,m,bev=0):
    h=V(h);v=V(v);a=h.cross(v).normalized();cen=V(center);N=len(coords)
    def row(z,shrink):
        arr=[]
        for j,(x,y) in enumerate(coords):
            p=V((x,y));l=(V(coords[j-1])-p).normalized();r=(V(coords[(j+1)%N])-p).normalized()
            p+=(l+r)*shrink/max(.3,1+l.dot(r))
            arr.append(cen+h*p[0]+v*p[1]+a*z)
        return points(arr)
    rows=[row(-depth/2,0),row(depth/2,0)] if not bev else [row(-depth/2,bev),row(-depth/2+bev,0),row(depth/2-bev,0),row(depth/2,bev)]
    for l,t in zip(rows,rows[1:]):
        for j in range(N):face([l[j-1],l[j],t[j],t[j-1]],m,smooth=False)
    face(rows[0][::-1],m,smooth=False);face(rows[-1],m,smooth=False)
def box(c,dims,m,bev=0,h=X,v=Z):
    w,t,d=dims;w*=.5;t*=.5
    prism(c,h,v,[(-w,-t),(w,-t),(w,t),(-w,t)],d,m,bev)
def bolt(p,a,r,m=gold,n=6,slot=False):
    p=V(p);a=V(a).normalized();cyl(p-.012*a,p+r*.51*a,r,m,n)
    if slot:
        t,h,v=basis(a);box(p+r*.52*a,(1.32*r,.2*r,.004),dark,0,h,v)


# Deflector and nested chimney. UV seam sits along the underside.
batch('Bellmouth',front,slide)
prof=[(-3.277,.875),(-3.331,.937),(-3.331,1.064),(-3.30,1.105),(-3.149,1.113),(-3.103,1.08),(-3.076,1.046),(-2.706,.975),(-2.623,.969),(-2.016,.957),(-1.047,.899),(-.975,.854),(-.975,.734),(-1.20,.699),(-2.756,.766),(-3.058,.811),(-3.20,.843)]
lat(O,X,prof,40,[frost]*12+[bore]*5,True,u=[.015,.075,.201,.235,.304,.334,.353,.563,.597,.702,.927,.957,.983,1,.25084,.10544,.03707,0])
finish(46)
batch('Ribbon_and_brass_belts',front,slide)
band(-2.706,-2.47,1.022,gold,36,.023,.949)
band(-2.441,-2.102,.999,ribbon,32,.023,.944)
lat(O,X,[(-.999,.726),(-.402,.726),(-.37,.733),(-.325,.733),(-.313,.669)],28,[dark,brown,gold,brown])
band(-1.112,-.946,.924,gold,30,.019,.857)
for j in range(12):
    a=tau*(j+.33)/12
    box(P(-2.589,1.038,a),(.106,.096,.048),gold,0,X,-tanv(a))
for i in [-1,1]:
    q=P(-2.281,1.042,pi/2+i*.094)
    box(q,(.302,.163,.134),gold,.018)
    bolt(q-Y*.066,-Y,.056,brown,10,True)
finish()
batch('Sliding_liner',mech)
lat(O,X,[(-2.064,.533),(-2.064,.606),(-2.002,.66),(-.258,.66),(-.18,.752),(.244,.754),(.244,.545)],28,[brown,steel,steel,brown,green,steel,dark],True)
band(-.263,-.052,.978,green,28,.026,.647)
band(-.122,-.014,1.043,gold,32,.028,.955)
band(-.039,.203,1.00,stripe,32,.014,.946)
finish()
batch('Breech_cap',body)
band(2.91,3.164,1.019,green,32,.034,.906)
lat(O,X,[(2.9,.836),(3.145,.947),(3.247,.945),(3.29,.919),(3.32,.838),(3.355,.805),(3.38,.58)],32,[red,red,red,gold,gold,red],caps=True)
for j in range(12):
    a=tau*(j+.2)/12;bolt(P(3.024,1.012,a),rad(a),.062)
cyl((3.36,0,0),(3.4,0,0),.378,brown,20,caps=False)
cyl((3.4,0,0),(3.424,0,0),.307,gold,20)
finish()
# Receiver cutaway. A continuous tubular wall and matching rounded seating rings.
x0=.131;x1=2.982;xl=.364;xr=2.616
def oval(l,r,b,t,corner=.151,n=10,k=2):
    # clockwise in (x, angle) from lower left, around near side
    out=[]
    for cx,cy,st,ex,ey,div in [(l+corner,t-corner,pi,r-corner,t,k),(r-corner,t-corner,pi/2,r,b+corner,n),(r-corner,b+corner,0,l+corner,b,k),(l+corner,b+corner,-pi/2,l,t-corner,n)]:
        for j in range(4):
            a=st-j*pi/6;out.append((cx+corner*cos(a),cy+corner*sin(a)))
        x,y=out[-1]
        for j in range(1,div):out.append((x+(ex-x)*j/div,y+(ey-y)*j/div))
    return out
def border(d,rr):
    return oval(xl+d,xr-d,ha+d,hb-d,rr)
def wrap(seq,r):return points([P(x,r,a) for x,a in seq])
def barrel_uv(x,a):return ((x-x0)/(x1-x0),.5-a/tau)
def ringmesh(spec,mats0,uvtype=0,close=False):
    rows=[];data=[]
    for d,r,rd in spec:
        seq=border(d,rd);rows.append(wrap(seq,r));data.append(seq)
    for i in range(len(rows)-1+close):
        l=(i+1)%len(rows);p=rows[i];q=rows[l]
        for j in range(len(p)):
            k=(j+1)%len(p)
            coords=[data[i][j],data[i][k],data[l][k],data[l][j]]
            uv=[barrel_uv(x,a) for x,a in coords] if uvtype==1 else [((x-xl)/2.252,(a-ha)/1.52) for x,a in coords]
            if mats0[i]==candy:uv=[((x-xl)/2.25,.5+(a-ha)*.41) for x,a in coords]
            face([p[j],q[j],q[k],p[k]],mats0[i],[uv[w] for w in [0,3,2,1]])
    return rows,data
batch('Receiver',body)
shell,coords=ringmesh([(-.117,.946,.26),(-.107,.971,.25),(.00,.971,.156),(.027,.955,.13),(.038,.909,.119),(.038,.806,.119),(.012,.775,.145),(-.117,.775,.26)],[red,candy,gold,dark,brown,gold,brown],1)
# Fill the barrel around the opening by projecting the corner arcs to straight outer edges.
for layer,r,m in [(0,.946,recv),(-1,.775,brown)]:
    contour=coords[layer];N=len(contour)
    outline=[]
    for j,(x,a) in enumerate(contour):
        
        left=x<hx
        top=a>(ha+hb)*.5

        # Send each normal to an axial cap or a longitudinal strip.
        nearcorner=(abs(x-hx)>(xr-xl)/2-.143+.0001)
        along=abs(a-(ha+hb)/2)>(hb-ha)/2-.143+.0001
        if nearcorner and (not along or abs(x-hx)-(xr-xl)/2>abs(a-(ha+hb)/2)-(hb-ha)/2):
            outline.append((x0 if left else x1,a))
        else:
            outline.append((x,hb+.236 if top else ha-.236))
    # unroll the seam under the body
    rr=wrap(outline,r)
    def patch(a,b,c,d):
        ids=[a,b,c,d];u=[]
        for ix in ids:
            v=verts[ix];u.append((v.x,atan2(-v.y,v.z)))
        if max(x[1] for x in u)-min(x[1] for x in u)>pi:u=[(x,a+tau if a<0 else a) for x,a in u]
        face(ids,m,[barrel_uv(x,a) for x,a in u])
    for j in range(N):
        k=(j+1)%N;patch(shell[layer][j],shell[layer][k],rr[k],rr[j])
    # complete each of four corner triangles
    ends={}
    for j in range(N):
        k=(j+1)%N;a,b=outline[j],outline[k]
        if abs(a[0]-b[0])>1e-6 and abs(a[1]-b[1])>1e-6:
            x=x0 if a[0]<hx else x1; t=hb+.236 if a[1]>.3 else ha-.236
            p=wrap([(x,t)],r)[0];ends[(x,t)]=p
            face([rr[j],rr[k],p],m,[barrel_uv(*a),barrel_uv(*b),barrel_uv(x,t)])
    top=hb+.236;bot=ha-.236
    strip=sorted([(x,rr[i]) for i,(x,a) in enumerate(outline) if a==top])
    last=[ends[x0,top]]+[v for x,v in strip]+[ends[x1,top]]
    lower=sorted([(x,rr[i]) for i,(x,a) in enumerate(outline) if a==bot])
    for j in range(1,26):
        a=top+(bot+tau-top)*j/25
        nxt=wrap([(x0,a),(x1,a)],r) if j<25 else [ends[x0,bot],ends[x1,bot]]
        if j==1:
            ids=last+nxt[::-1]
        elif j==25:
            ids=last+[nxt[1]]+[v for x,v in lower[::-1]]+[nxt[0]]
        else: ids=last+nxt[::-1]
        u=[(verts[t].x,atan2(-verts[t].y,verts[t].z)) for t in ids]
        if max(t for x,t in u)-min(t for x,t in u)>pi:u=[(x,t+tau if t<0 else t) for x,t in u]
        face(ids,m,[barrel_uv(x,t) for x,t in u])
        last=nxt
    # (end rings are inlaid under the retaining bands)
    if layer==0:
        endrows={x:sorted([i for i in set(sum(faces,[])) if abs(verts[i].x-x)<.00001 and abs(verts[i].yz.length-r)<.0001],key=lambda i:atan2(-verts[i].y,verts[i].z)) for x in [x0,x1]}
    else:
        for x in [x0,x1]:
            row=sorted([i for i in set(sum(faces,[])) if abs(verts[i].x-x)<.00001 and abs(verts[i].yz.length-r)<.0001],key=lambda i:atan2(-verts[i].y,verts[i].z))
            for j in range(len(row)):face([row[j-1],row[j],endrows[x][j],endrows[x][j-1]],brown)
finish()
batch('Loading_cradle',body)
for a in [-1.31,-1.96,2.46]:
    box(P(1.53,.733,a),(2.81,.092,.103),brown,.014,X,tanv(a))
    for x in [.748,2.352]:bolt(P(x,.684,a),-rad(a),.041,steel)
for x in [.49,2.715]:
    lat(O,X,[(x-.052,.802),(x-.052,.712),(x-.031,.67),(x+.031,.67),(x+.052,.712),(x+.052,.802)],20,[brown,brown,brown,brown,brown,None],True)
for x in [xl+.015,xr-.015]:
    for a in [hb-.014,ha+.028]:bolt(P(x,.969,a),rad(a),.033,steel,6)
# rear pressure plate and bore seal
lat(O,X,[(2.735,.777),(2.728,.6),(2.687,.564),(2.687,.455),(2.724,.41)],20,[brown,steel,brown,dark])
cyl((2.719,0,0),(2.774,0,0),.418,dark,18)
finish()


batch('Vaulted_cover',lid,hinge)
rows,data=ringmesh([(.037,.911,.12),(.014,.985,.143),(.035,1.015,.122),(.117,1.015,.072),(.117,.859,.072),(.079,.859,.085),(.061,.883,.103),(.061,.911,.103)],[red,red,red,None,steel,red,red,red],0,True)
# Replace the middle bridge with contoured panels bounded by identical rails.
for layer,mt in [(3,red),(4,brown)]:
    seq=data[layer];row=rows[layer]
    axis=sorted(set(round(a,5) for x,a in seq))
    for low,high in zip(axis,axis[1:]):
        side1=sorted([(x,row[i]) for i,(x,a) in enumerate(seq) if abs(low-a)<.000007])
        side2=sorted([(x,row[i]) for i,(x,a) in enumerate(seq) if abs(high-a)<.000007])
        ids=side1+side2[::-1]
        face([v for x,v in ids],mt,[((x-xl)/2.25,.5+(atan2(-verts[v].y,verts[v].z)-.295)*.65) for x,v in ids])
for x in [.616,.987,2.006,2.379]:
    sections=[]
    for j in range(8):
        a=ha+.13+(hb-ha-.26)*j/7
        sections.append(points([P(x+w,r,a) for w,r in [(-.078,.866),(-.067,.812),(.067,.812),(.078,.866)]]))
    for a,b in zip(sections,sections[1:]):
        for i in range(3):face([a[i],a[i+1],b[i+1],b[i]],steel)
    for seq0 in [sections[0],sections[-1]]:face(seq0,brown)
    for a in [ha+.228,hb-.228]:bolt(P(x,.822,a),-rad(a),.033,steel,7,True)
for x in [.887,2.093]:
    box(P(x,1.039,.98),(.256,.175,.071),gold,.017,X,tanv(.98))
    bolt(P(x,1.071,.98),rad(.98),.068,brown,10)
handle=[(.887,1.071),(.887,1.315),(.9,1.39),(.954,1.44),(1.012,1.45),(1.968,1.45),(2.026,1.44),(2.08,1.39),(2.093,1.315),(2.093,1.071)]
tube([P(x,r,.98) for x,r in handle],.057,gold,8)
for x in [1.044,1.933]:
    cyl(P(x-.033,1.45,.98),P(x+.033,1.45,.98),.071,brown,8,caps=False)
for x in [.584,2.39]:bolt(P(x,1.01,.932),rad(.932),.044,gold,6)
finish()
for mobile in [True,False]:
    batch('Trunnions' if mobile else 'Hinge_pins',lid,hinge if mobile else root)
    for x in [.895,2.085]:
        a=hingep+X*(x-hx)
        if mobile:
            cyl(a-X*.09,a+X*.09,.082,gold,10,caps=False)
            box(P(x,1.036,ha+.027),(.16,.241,.112),gold,.011,X,tanv(ha))
        else:
            cyl(a-X*.256,a+X*.256,.048,brown,8)
            for sign in [-1,1]:
                cyl(a+X*(.095*sign),a+X*(.228*sign),.084,gold,10,caps=False)
                box(P(x+.157*sign,.995,ha-.123),(.12,.17,.146),gold,0,X,tanv(ha))
    finish()
# Telescoping rams. Two return coils share a morph, seats stay fixed to their stops.
rod_angles=[.8,pi-.8,-.8,-pi+.8]
def shoe(x,a,r=.914):
    prism(P(x,0,a),rad(a),tanv(a),[(r,-.148),(1.187,-.148),(1.294,-.089),(1.32,.0),(1.294,.089),(1.187,.148),(r,.148)],.149,gold,.016)
batch('Tie_rods',mech,slide)
for a in rod_angles:
    shoe(-2.00,a,.929)
    ctr=P(-2,1.167,a)
    cyl(ctr-X*.136,ctr+X*1.303,.082,chrome,10,caps=False)
    cyl(ctr-X*.115,ctr-X*.062,.108,brown,8,caps=False)
    bolt(ctr-X*.134,-X,.065,gold,8,True)
    cyl(ctr+X*.069,ctr+X*.151,.147,gold,12)
finish()
batch('Guides',mech)
for a in rod_angles:
    shoe(-.054,a,.937)
    c=P(0,1.167,a)
    cyl(c-X*1.553,c-X*.043,.101,brown,10,caps=False)
    lat(c,X,[(-1.482,.102),(-1.469,.176),(-1.334,.186),(-1.33,.177),(-.452,.177),(-.447,.188),(-.313,.188),(-.269,.148),(-.269,.088)],14,[dark,gold,gold,green,gold,gold,gold,brown])
    cyl(c-X*.262,c-X*.208,.128,steel,10,caps=False)
    bolt(c+X*.075,X,.077,brown)
    bolt(c+tanv(a)*.14,tanv(a),.061)
finish()
batch('Return_coils',mech,root,(-1.48,0,0))
for a in rod_angles[:2]:
    ctr=P(-1.486,1.167,a)
    tube([ctr-X*(.003+.357*j/60)+rad(a+j*tau/12)*.131 for j in range(61)],.020,shine,5,False,True)
spring=finish()
basis_key=spring.shape_key_add(name='Basis')
extend=spring.shape_key_add(name='Spring pitch')
extend.slider_min=0;extend.slider_max=1.0;extend.value=.093/.826
for k,v in enumerate(extend.data):
    t=(k%(61*5)//5)/60
    v.co.x-=S*.733*t
    basis_key.data[k].co.x+=S*.093*t
    spring.data.vertices[k].co.x+=S*.093*t
# Button socket, bearing eye, momentary cap and a single broad stirrup.
batch('Button_socket',watch)
bc=V((-.018,-.872,-.033))
lat(bc,-Y,[(0,.264),(.135,.306),(.25,.313),(.283,.342),(.339,.342),(.366,.308),(.366,.249),(.297,.235),(.12,.235)],22,[brown,brown,gold,gold,gold,brown,dark,dark])
for j in range(6):
    a=tau*(j+.5)/6
    bolt(bc-Y*.366+(.286*cos(a)*X+.286*sin(a)*Z),-Y,.022,brown,5)
torus((-.018,-1.184,-.396),X,.059,.016,gold,12,5)
finish()
batch('Plunger_RED',watch,button)
lat(bc,-Y,[(.187,.213),(.352,.22),(.414,.226),(.468,.223),(.505,.197),(.522,.125)],24,[dark,berry,berry,berry,berry],caps=True)
finish(51)
batch('Carry_stirrup',body)
gy=-.332;grx=[.158,2.721];depth=-1.89
path=[]
for x in grx:
    box((x,gy,-.918),(.405,.284,.455),brown,.041)
    box((x,gy,-1.067),(.384,.096,.417),gold,.019)
    for q in [-1,1]:bolt((x,gy+q*.229,-.963),Y*q,.052,gold,6)
path=[(.158,-1.015),(.158,-1.618)]
for i in range(1,7):
    a=pi*i/12;path.append((.43-.272*cos(a),-1.618-.272*sin(a)))
path.append((2.449,depth))
for i in range(1,7):
    a=pi*i/12;path.append((2.449+.272*sin(a),-1.618-.272*cos(a)))
path+=[(2.721,-1.015)]
profile=[(-.107,-.115),(-.072,-.166),(.072,-.166),(.107,-.115),(.107,.115),(.072,.166),(-.072,.166),(-.107,.115)]
handle_segs=[]
for j,(x,z) in enumerate(path):
    tx,tz=path[max(0,j-1)];ex,ez=path[min(j+1,len(path)-1)]
    n=V((ez-tz,0,tx-ex)).normalized()
    handle_segs.append(points([V((x,gy,z))+n*t+Y*y for t,y in profile]))
for j,(a,b) in enumerate(zip(handle_segs,handle_segs[1:])):
    for k in range(8):
        face([a[k-1],b[k-1],b[k],a[k]],green,[(j*.147,k*.09),((j+1)*.147,k*.09),((j+1)*.147,(k+1)*.09),(j*.147,(k+1)*.09)])
# Soft-touch grip and ferrules.
lt=lat((0,gy,depth),X,[(.582,.15),(.62,.2),(.726,.2),(.751,.192),(.791,.188),(2.088,.188),(2.128,.192),(2.153,.2),(2.259,.2),(2.297,.15)],16,[brown,gold,gold,brown,dark,brown,gold,gold,brown])
for row in lt:
    for k in row:verts[k].z=depth+.83*(verts[k].z-depth)
for x in [.885,1.014,1.865,1.994]:
    for row in lat((0,gy,depth),X,[(x-.016,.184),(x,.2),(x+.016,.184)],12,brown):
        for k in row:verts[k].z=depth+.83*(verts[k].z-depth)
finish()


# Barometer printed insert and hinged needle
batch('Manometer',watch)
c=gcent
lat(c,-Y,[(-.468,.223),(-.398,.296),(-.362,.342),(-.307,.354),(-.272,.335),(-.101,.324),(-.083,.377),(-.027,.372),(.013,.348),(.016,.311),(-.043,.301),(-.043,.257)],32,[brown,brown,gold,gold,brown,gold,gold,gold,gold,brown,brown])
idxs=points([c+Y*.037+.308*(cos(tau*j/40)*X+sin(tau*j/40)*Z) for j in range(40)])
face(idxs,dial,[(.5+.5*cos(tau*j/40),.5+.5*sin(tau*j/40)) for j in range(40)],False)
for j in range(6):
    a=tau*j/6;d=cos(a)*X+sin(a)*Z
    bolt(c+d*.324+Y*.208,d,.033,gold,6,True)
def hose(u):
    a=V((1.05,-.64,-.491)); b=V((1.05,-.64,-1.138)); c=V((1.86,-1.112,-1.166)); d=V((1.86,-1.112,-.464))
    return a*(1-u)**3+3*b*(1-u)**2*u+3*c*u*u*(1-u)+d*u**3
tube([hose(j/23) for j in range(24)],.063,dark,8)
for x,y,z in [(1.86,-1.112,-.573),(1.05,-.639,-.596)]:
    cyl((x,y,z-.076),(x,y,z+.12),.093,gold,8)
finish()
batch('Needle',watch,pin)
prism(c+Y*.018,X,Z,[(-.027,-.113),(.027,-.113),(.024,.026),(.0,.263),(-.024,.026)],.012,needle)
cyl(c+Y*.039,c-Y*.009,.042,brown,12);cyl(c-Y*.009,c-Y*.02,.032,shine,10)
finish()

