import sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from probe import *
for i in (3,4,8,11,1,2,5,6,7,9,10,12):
 sc,o,p=read(i);bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update();bm.verts.ensure_lookup_table()
 f=open(QA/f'edge{i}.txt','w')
 for g in parts(o.data):
    if len(g)<24:continue
    vs=[bm.verts[j] for j in g]
    ee=set(e for v in vs for e in v.link_edges)
    if vs[0].link_faces[0].material_index:continue
    bdy=[e for e in ee if not e.is_manifold]
    crease=[e for e in ee if e.is_manifold and e.calc_face_angle()>1.72]
    print(i,min(g),len(g),len(bdy),len(crease),file=f)
    if i not in (3,4,8,11) or min(g)>0:continue
    for lab,es in [('B',bdy),('C',crease)]:
        for e in es:
            a,b=e.verts
            x,z,d=here(i,np.array((a.co+b.co)*500))
            print('%s %4d %4d   %4.1f %4.1f %4.1f     %4.2f  %4.2f'%(lab,a.index,b.index,x,z,d,e.calc_length()*1000,e.calc_face_angle(0)),file=f)
 f.close();bm.free()
