"""06. The thermometer is in millimetres below. All exported coordinates are local Y-up metres."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from v3_core import *
import bmesh,json
from math import sin,cos,pi,tau
sc,o,src=read(6,True);out=ROOT/'ice_v4'/src.stem
me=o.data
replace_images(me.materials[0],V3/src.stem,'T_Dial')
def transparent(name,tex,c=(1,1,1)):
    m=material(name,c,.123,coat=.29,tex=out/tex)
    m.use_backface_culling=True;m.surface_render_method='BLENDED'
    nt=m.node_tree;sampler=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
    p=nt.nodes.get('Principled BSDF');p.inputs['IOR'].default_value=1.31
    nt.links.new(sampler.outputs['Alpha'],p.inputs['Alpha'])
    return m
me.materials[1]=transparent('MAT_IcePrism','T_Prism.png')
prism=1
def mat(*a,**kw):
    me.materials.append(material(*a,**kw));return len(me.materials)-1
me.materials.append(transparent('MAT_ThermoReadout','T_Readout.png'))
dial=len(me.materials)-1
inner=mat('MAT_IceCore',(.045,.35,.57),.116,alpha=.053,coat=.22)
glass=mat('MAT_ThermoGlass',(.10,.43,.56),.118,alpha=.042,coat=.32)
glow=mat('MAT_IceGlint',(.68,.95,1),.129,alpha=.55,lit=.28)
ruby=(.81,.003,.011)
bulb=mat('MAT_ThermoBulb',ruby,.19,coat=.45,lit=.048)
liquid=mat('MAT_ThermoRed',ruby,.21,coat=.35,lit=.084)
bm=bmesh.new();bm.from_mesh(me)
bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[bm.verts[i] for i in range(1852,2049)],context='VERTS')
skin=bm.verts.layers.deform.verify();keys=list(bm.verts.layers.shape.values());uv=bm.loops.layers.uv.active
root=o.vertex_groups['hat_root'].index
def v(p):
    a=bm.verts.new(Vector(p)*.001);a[skin][root]=1
    for key in keys:a[key]=a.co
    return a
fs=[]
def face(row,idx,smooth=False,coords=None):
    f=bm.faces.new(row);f.material_index=idx;f.smooth=smooth;fs.append(f)
    for j,l in enumerate(f.loops):l[uv].uv=coords[j] if coords else (.5,.5)
def walls(ra,rb,idx,s=False):
    for j in range(len(ra)):face([ra[j-1],ra[j],rb[j],rb[j-1]],idx,s)
def finish():
    bmesh.ops.recalc_face_normals(bm,faces=fs)
    assert all(e.is_manifold and e.is_contiguous for f in fs for e in f.edges)
    fs.clear()
def tile(k,coords):
    return [((k%3+.006+.988*a)/3,1-(k//3+.006+.988*b)/3) for a,b in coords]
std=[(0,1),(1,1),(1,0),(0,0)]
# Each polygon is a different plane in the crystal. Their junctions step
# up to an off-centre peak, following the painting rather than a lathe.
rad=[
[122,123,120,118,118,119,118,119,119,117,122,121],
[132,133,128,127,128,131,127,129,132,128,131,133],
[122,126,125,131,128,116,126,126,120,117,116,131],
[105,117,111,102,89,91,102,105,107,92,106,102],
[73,72,65,67,69,71,76,68,76,68,65,73]]
height=[
[8,6,6,9,4,5,3,8,6,7,7,5],
[55,41,63,47,65,61,76,54,72,75,68,54],
[110,98,123,149,117,126,118,110,123,107,93,130],
[172,186,202,192,187,161,181,165,160,191,183,176],
[221,216,226,219,216,225,220,207,219,222,214,232]]
shift=[-3,1,-6,6,-5]
def pt_shell(k,j,b,layer):
    a=(30*j+shift[k]+(4.5*sin(3.6*j+2*k) if k else 0)-18+layer*3)*pi/180
    rr=rad[k][j]-[3,9,12,11,12][k]*layer-b*[4,4.2,4.5,3.9,2.4][k]
    z=height[k][j]+[7,5,-1,-7,-9][k]*layer+b*[1.1,.57,-.55,-2.35,-3.7][k]
    return Vector((rr*sin(a),-rr*cos(a)*1.015,z))
low=[]
for layer in [0,1]:
    for b in [0,1]:
        rows=[[v(pt_shell(k,j,b,layer)) for j in range(12)] for k in range(5)]
        if not layer and not b:low=[p.co*1000 for p in rows[0]]
        if b:inside=rows
        else:ext=rows
        for k in range(4):
            for j in range(12):
                q=(j+1)%12
                verts=[rows[k][j],rows[k][q],rows[k+1][q],rows[k+1][j]]
                slot=[[0,2,5,4,3,2,4,3,4,6,1,0],[0,2,3,5,6,3,2,3,6,4,2,0],
                      [0,1,6,4,3,4,3,4,3,3,2,1],[0,1,4,5,3,6,2,4,4,2,4,2]][k][j]
                if b or layer:
                    face(verts,inner if slot>=2 else prism,False,tile(0,std))
                else:
                    face(verts,prism,False,tile(slot,std))
        peak=v((-2,-2,255-b*5-layer*12))
        for j in range(12):
            face([rows[-1][j],rows[-1][(j+1)%12],peak],prism,False,tile(0 if b or layer or j==0 else [2,3,5,3][j%4],[(0,1),(1,1),(.5,0)]))
    for j in range(12):
        q=(j+1)%12
        face([ext[0][j],ext[0][q],inside[0][q],inside[0][j]],prism,False,tile(2 if j in (0,11) else 6,std))
    finish()
# Unequal pendant lengths stay outboard of the face. Individual poles
# are rounded, and the shoulders are buried in the ice edge.
drops=[(1.18,15,5.3),(1.54,33,6.8),(1.85,21,4.2),(2.35,47,7.3),(2.67,19,4.3),(3.12,30,6.3),
       (4.14,24,5.3),(4.44,12,4.6),(5.03,29,5.7),(6.09,24,4.4),(6.46,12,3.6),(7.2,17,4.5),
       (8.2,32,5.6),(8.5,20,4.4),(9.23,45,6.75),(9.62,19,4),(10.14,32,6.4),(10.6,13,4)]
for ix,(t,length,radius) in enumerate(drops):
    j=int(t);org=low[j].lerp(low[(j+1)%12],t-j);org.xy*=.983
    rr=[];N=8
    for h,w in [(-.085,.51),(.004,1),(.135,.68),(.27,.51),(.77,.25),(.975,.16),(1,.072)]:
        rr.append([v(org+Vector((h*1.2*cos(ix)+radius*w*sin(tau*s/N),radius*w*cos(tau*s/N),-h*length))) for s in range(N)])
    for k,(a,b) in enumerate(zip(rr,rr[1:])):
        for i in range(N):
            x=(i%4)/4;z=k/6
            face([a[i-1],a[i],b[i],b[i-1]],prism,True,tile(8,[(x,z),(x+.25,z),(x+.25,z+1/6),(x,z+1/6)]))
    face(rr[0],glow);face(rr[-1],glow);finish()
B=Vector((38,-43.5,197.6));A=Vector((.557,-.153,.813)).normalized()
R=A.cross(Vector((-.275,-.96,.11))).normalized();F=R.cross(A).normalized()
def pt(x,h,d):return B+A*h+R*x+F*d
def lathe(prof,idx,x=0,d=0,n=16):
    rings=[[v(pt(x+rx*cos(tau*i/n),h,d+rz*sin(tau*i/n))) for i in range(n)] for h,rx,rz in prof]
    for lo,hi in zip(rings,rings[1:]):walls(lo,hi,idx,True)
    for cap in rings[0],rings[-1]:face(cap,idx)
    finish()
def globe(r,idx,m):
    lathe([(r*sin(pi*j/m),r*cos(pi*j/m),r*cos(pi*j/m)) for j in range(1-m//2,m//2)],idx,n=m+6)
globe(14.7,bulb,14);globe(16.65,glass,12)
lathe([(8,3.05,3.05),(8.5,3.46,3.46),(26.7,3.46,3.46),(27,3.15,3.15)],liquid,n=20)
# Clear thin round tube with engraved scale, gradual highlight and rounded tip.
tube=[]
profile=[(8,8.8),(17,9.6),(116,9.6),(119.7,8.88),(122.78,6.79),(124.84,3.67),(125.6,.54)]
for h,r in profile:
    tube.append([v(pt(4.25+r*cos(tau*j/20),h,-1.7+r*sin(tau*j/20))) for j in range(20)])
for k,(a,b) in enumerate(zip(tube,tube[1:])):
    for j in range(20):
        q=(j+1)%20
        x1=.5+.5*cos(tau*j/20);x2=.5+.5*cos(tau*q/20)
        face([a[j],a[q],b[q],b[j]],prism,True,tile(7,[(x1,.94-.87*k/6),(x2,.94-.87*k/6),(x2,.94-.87*(k+1)/6),(x1,.94-.87*(k+1)/6)]))
face(tube[0],glass);face(tube[-1],glow);finish()
# Curved face of the scale. One pinned strip on the inside, no old white backing.
g=[]
for j in range(7):
    x=3.25+j*10.5/6
    dep=math.sqrt(max(.2,9.57**2-(x-4.25)**2))-.98
    g.append([v(pt(x,h,dep)) for h in (19,118)])
for j in range(6):
    face([g[j][0],g[j+1][0],g[j+1][1],g[j][1]],dial,True,[(j/6,0),((j+1)/6,0),((j+1)/6,1),(j/6,1)])
fs.clear()
bm.normal_update();bm.verts.index_update();bm.to_mesh(me);bm.free();me.update()
xyz={name+'_xyz':gltf(B+A*h) for name,h in [('base',8),('zero',27),('full',111)]}
xyz['full_celsius']=40
doc(out/'thermo.json',xyz)
compose(sc,o,6);sc.cycles.samples=12;sc.cycles.transparent_max_bounces=24
report=export(sc,o,src,out)
g,b=parse(out/(src.stem+'.glb'))
names=[g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
at={g['materials'][t['material']]['name']:t for t in g['meshes'][0]['primitives']}
for name,t in at.items():
    if not name.startswith(('MAT_Thermo','MAT_Ice')):continue
    a=t['attributes'];wi=array(g,b,a['WEIGHTS_0']);ji=array(g,b,a['JOINTS_0'])
    assert (ji[wi>0]==names.index('hat_root')).all()
    assert all(not np.any(array(g,b,u['POSITION'])) for u in t['targets'])
    if name.startswith('MAT_Ice') or name.endswith('Glass'):
        assert g['materials'][t['material']]['alphaMode']=='BLEND',name
pos=array(g,b,at['MAT_ThermoRed']['attributes']['POSITION'])
base,zero,full=[np.array(xyz[k]) for k in ["base_xyz","zero_xyz","full_xyz"]];ax=(full-base)/np.linalg.norm(full-base)
h=(pos-base)@ax
assert np.linalg.norm(zero-base-ax*.019)<1e-7 and np.linalg.norm(full-zero-ax*.084)<1e-7
for y,c in [(0,base),(.019,zero)]:
    edge=np.unique(pos[abs(h-y)<1.e-7],axis=0)
    assert len(edge)==20 and np.linalg.norm(edge.mean(0)-c)<1.e-7
assert np.isclose(h.min(),0,atol=1.e-7) and np.isclose(h.max(),.019,atol=1.e-7)
report.update(root_only=True,liquid_closed=True,travel_m=.084,column_height_m=.019,ice_shells=2,thermo=xyz,full_celsius=40,target_celsius=36,target_xyz=gltf(B+A*102.6),reference=str(next(ROOT.glob('06_*.png'))),icicles=len(drops))
doc(out/'validation.json',report)
camera(sc,(0,0,129),(-.25,-.96,-.165),386)
save(sc,o,out)
sc.cycles.samples=10
render(sc,out/'hero.png',1200)
camera(sc,(0,0,132),(-.36,-.92,.06),388)
render(sc,out/'front.png',1080)
camera(sc,B+A*58+R*4,F,161)
render(sc,out/'thermo.png',884,1024)
report['roundtrip']=readback(out)
doc(out/'validation.json',report)
print('OK ICE',flush=True)
