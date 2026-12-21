import sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from sock_studio import *
src=ROOT/'knit_v5/11_sock/11_sock.blend'
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
o=next(o for o in bpy.context.scene.objects if o.type=='MESH')
me=o.data;bm=bmesh.new();bm.from_mesh(me)
def data(v):
    x,y,z=v.co*1000
    return np.array([math.hypot(x+34,y/.977),z,x,y])
for i,mat in enumerate(me.materials):
    fs=[f for f in bm.faces if f.material_index==i]
    vs={v for f in fs for v in f.verts}
    p=np.array([data(v) for v in vs])
    print(i,mat.name,len(fs),len(vs),p.min(0).round(2),p.max(0).round(2))
    if mat.name=='MAT_Shearling':
        for idx in [0,me.materials.find('MAT_Stockinette')]:
            edges=[e for e in bm.edges if set(f.material_index for f in e.link_faces)=={i,idx}]
            vr={v for e in edges for v in e.verts};pt=np.array([data(v) for v in vr])
            print('E',i,idx,len(edges),len(vr),pt.min(0).round(2),pt.max(0).round(2))
            print([(o.vertex_groups[k].name,round(w,4)) for k,w in list(vr)[0][bm.verts.layers.deform.active].items()])
    if not i:
        for j in range(0,77,7):
            vs0=p[(p[:,1]>=j)&(p[:,1]<j+7)];print(j,len(vs0),np.percentile(vs0[:,0],[0,10,30,50,90,100]).round(1))
fs=[f for f in bm.faces if not f.material_index and f.calc_center_median().z<.074]
for limit in [78,77,76,75,73,70,69,65,63,60,57,54,50,48,40,35,28,20,16,12,8,0]:
    inside={f for f in fs if data(f.calc_center_median() if False else f.verts[0])[0]>=-1 and min(data(v)[0] for v in f.verts)>limit}
    edges={e for f in inside for e in f.edges if any(a not in inside for a in e.link_faces)}
    vr={v for e in edges for v in e.verts}
    print(limit,len(inside),len(edges),len(vr),sum(len(set(v.link_edges)&edges)!=2 for v in vr))
