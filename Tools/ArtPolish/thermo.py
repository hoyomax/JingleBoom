"""06. The thermometer is in millimetres below. All exported coordinates are local Y-up metres."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from v3_core import *
import bmesh,json
from math import sin,cos,pi,tau
sc,o,src=read(6,True); out=V3/src.stem
me=o.data
replace_images(me.materials[0],out,'T_Dial')
outer=1;me.materials[1]=material('MAT_IceOuter',(.42,.85,1),.118,alpha=.073,coat=.43,lit=.055)
def mat(*a,**kw):
    me.materials.append(material(*a,**kw));return len(me.materials)-1
inner=mat('MAT_IceInner',(.09,.45,.84),.165,alpha=.111,coat=.26,lit=.065)
clear=mat('MAT_IceCrystal',(.06,.23,.34),.085,alpha=.010,coat=.27,lit=.015)
rim=mat('MAT_IceEdge',(.51,.92,1),.12,alpha=.345,coat=.31,lit=.125)
dial=mat('MAT_ThermoDial',(.91,.96,1),.40,tex=out/'T_06_Dial.png')
back=mat('MAT_ThermoEnamel',(.64,.85,.92),.24,coat=.26)
glass=mat('MAT_ThermoGlass',(.11,.34,.46),.095,alpha=.025,coat=.50,lit=.04)
ruby=(.965,.002,.008)
bulb=mat('MAT_ThermoBulb',ruby,.23,coat=.44,lit=.11)
liquid=mat('MAT_ThermoRed',ruby,.24,coat=.35,lit=.14)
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
def ice(is_inner):
    n=12;th=3.25 if is_inner else 4.25
    # A stepped lip, tall broken planes and a short crown bevel. Rear and
    # outward skins share only their bottom seam and form one closed volume.
    profile=([(121,52),(126,57),(129,136),(115,194),(62,238),(42,243)] if is_inner else
             [(133,32),(138,37),(145,133),(129,204),(75,255),(50,262)])
    def ring(k,inside):
        r,z=profile[k];row=[]
        for j in range(n):
            t=tau*(j+.25+(0.32 if is_inner else 0))/n
            a=t+[0,0,.125,-.069,.052,.052][k]
            w=2.9*cos(t*3-.6)+1.5*sin(t*5)
            dz=[6,6,10,9,3,0][k]*sin(t*4+.6)+[1,1,0,0,0,0][k]*(49 if is_inner else 53)*max(0,-sin(t+.41))**2
            rr=r+w-th*inside*[.76,1,1,.89,.42,.12][k]
            row.append(v((rr*cos(a),rr*sin(a),z+dz+inside*th*[.33,.38,0,-.56,-.93,-1][k])))
        return row
    rows=[[ring(k,b) for k in range(6)] for b in [0,1]]
    for b,seq in enumerate(rows):
        for k in range(5):walls(seq[k],seq[k+1],rim if not b and k in (0,4) else inner if is_inner else outer)
        face(seq[-1],inner if is_inner else outer)
    walls(rows[0][0],rows[1][0],rim)
    for f in fs:
        c=f.calc_center_median()*1000
        if c.y<0 and c.z>150 and c.x>-20 and f.material_index!=rim:
            f.material_index=clear
    finish()
ice(False);ice(True)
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
# White enamel insert. Front face is an exact planar projection of T_06_Dial.
def plate(u0,u1,h0,h1,r):
    return [(x+r*cos(a+j*pi/6),h+r*sin(a+j*pi/6)) for x,h,a in [(u1-r,h0+r,-pi/2),(u1-r,h1-r,0),(u0+r,h1-r,pi/2),(u0+r,h0+r,pi)] for j in range(4)]
xy=plate(-8.5,18,7,127,5.1)
front=[v(pt(x,h,-3.77)) for x,h in xy];rear=[v(pt(x,h,-6.23)) for x,h in xy]
face(front,dial,False,[((x+8.5)/26.5,(h-7)/120) for x,h in xy])
face(rear,back);walls(front,rear,back,True);finish()
# External glass rounded sleeve and a narrower closed capillary over the scale.
lathe([(9,4.46,4.46),(114,4.46,4.46),(116,3.9,3.9),(117.6,2,2)],glass)
xy=plate(-10.4,19.9,7.8,129.4,7)
g=[]
for depth,inset in [(-8.6,2.6),(-6.85,0),(1.14,0),(4.95,1.85)]:
    g.append([v(pt(4.75+(x-4.75)*(1-inset/15),68.6+(h-68.6)*(1-inset/61),depth)) for x,h in xy])
for a,b in zip(g,g[1:]):walls(a,b,outer,True)
face(g[0],glass);face(g[-1],glass);finish()
bm.normal_update();bm.verts.index_update();bm.to_mesh(me);bm.free();me.update()
xyz={name+'_xyz':gltf(B+A*h) for name,h in [('base',8),('zero',27),('full',111)]}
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
base,zero,full=[np.array(v) for v in xyz.values()];ax=(full-base)/np.linalg.norm(full-base)
h=(pos-base)@ax
assert np.linalg.norm(zero-base-ax*.019)<1e-7 and np.linalg.norm(full-zero-ax*.084)<1e-7
for y,c in [(0,base),(.019,zero)]:
    edge=np.unique(pos[abs(h-y)<1.e-7],axis=0)
    assert len(edge)==20 and np.linalg.norm(edge.mean(0)-c)<1.e-7
assert np.isclose(h.min(),0,atol=1.e-7) and np.isclose(h.max(),.019,atol=1.e-7)
report.update(root_only=True,liquid_closed=True,travel_m=.084,column_height_m=.019,ice_shells=2,thermo=xyz)
doc(out/'validation.json',report)
save(sc,o,out)
render(sc,out/'hero.png',1080)
camera(sc,B+A*59+R*3,F,166);render(sc,out/'thermo.png',930,1024)
camera(sc,(0,0,140),(.68,-.92,.4),374);render(sc,out/'ice.png',950)
report['roundtrip']=readback(out)
doc(out/'validation.json',report);print('OK 06',flush=True)
