"""Local rebuilding of the snowman's mouth. All dimensions in mm."""
import bpy,bmesh,math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from survey import load
from mathutils import Vector
def local(co):
    x,y,z=co*1000
    u=x+6.05
    v=z-270.5+.115*u+(.007*u*u)
    return u,v,-y
def patch(bm):
    for v in bm.verts:v.tag=False
    faces=[]
    for f in bm.faces:
        if any(v.index<1680 or v.index>=2924 for v in f.verts):continue
        u,v,d=local(f.calc_center_median())
        if d>58 and (abs(u)/28)**2.6+(abs(v)/(17 if v>0 else 13.4))**2.6<=1:faces.append(f)
    fs=set(faces)
    boundary=set(e for f in faces for e in f.edges if len([s for s in e.link_faces if s in fs])==1)
    vs=set(v for e in boundary for v in e.verts)
    if __name__=='__main__':print('graph',len(faces),len(boundary),len(vs),[(v.index,len(set(v.link_edges)&boundary)) for v in vs if len(set(v.link_edges)&boundary)!=2])
    loop=[max(vs,key=lambda v:local(v.co)[0])]
    while True:
        remain=[e.other_vert(loop[-1]) for e in loop[-1].link_edges if e in boundary and e.other_vert(loop[-1]) not in loop]
        if not remain:break
        loop.append(remain[0])
    assert len(loop)==len(vs)==len(boundary)
    return faces,loop
def rebuild(ob,folder):
    me=ob.data
    assert not me.shape_keys
    bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
    cut,outer=patch(bm)
    if local(outer[1].co)[1]<local(outer[-1].co)[1]:outer.reverse()
    uv=bm.loops.layers.uv.active;skin=bm.verts.layers.deform.verify()
    def material(name,color,r,spec):
        mat=bpy.data.materials.new(name);mat.use_nodes=True
        p=mat.node_tree.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value=(*color,1);p.inputs["Roughness"].default_value=r
        p.inputs["Specular IOR Level"].default_value=spec
        if spec<.1:
            p.inputs['Emission Color'].default_value=(.003,.004,.007,1)
            p.inputs['Emission Strength'].default_value=.68
        me.materials.append(mat)
        return len(me.materials)-1
    snow=material('MAT_Mouth_Snow',(.70,.80,.89),.79,.24)
    black=material('MAT_Mouth_Velvet',(.004,.005,.008),.96,.012)
    def face(vs,mat):
        f=bm.faces.new(vs);f.material_index=mat;f.smooth=True
        for l in f.loops:
            x,z,_=local(l.vert.co);l[uv].uv=(.5+x/80,.5+z/58)
    # Remove the faceted patch only. Preserve adjacent faces and inherited skinning.
    bmesh.ops.delete(bm,geom=cut,context='FACES')
    for k in range(2):
        pos=[]
        for j,v in enumerate(outer):
            co=v.co*.52+(outer[j-1].co+outer[(j+1)%len(outer)].co)*.24
            u,z,d=local(co)
            co.y=-max(63,min(83.0,d))*.001
            pos.append(co)
        for v,p in zip(outer,pos):v.co=p
    def angle(v):
        x,z,d=local(v.co)
        return math.atan2(z/14,x/28) % math.tau
    s=min(range(len(outer)),key=lambda j:angle(outer[j]));outer=outer[s:]+outer[:s]
    angles=[angle(v) for v in outer]
    for k in range(1,len(angles)):angles[k]=max(angles[k],angles[k-1]+.023)
    for v,t in zip(outer,angles):
        u,z,d=local(v.co)
        u=.48*u+.52*(29*math.cos(t));z=.48*z+.52*(14*math.sin(t))
        if (u/25.5)**2+(z/11.8)**2<1:
            u,z=26.9*math.cos(t),12.7*math.sin(t)
        if abs(u)<7 and z>0:d=min(d,78.9)
        v.co=Vector((u-6.05,-d,270.5-.115*u-.007*u*u+z))*.001
    def vertex(co):
        v=bm.verts.new(co*.001)
        near=sorted(outer,key=lambda w:(v.co-w.co).length)[:5]
        weights={}
        for w in near:
            dist=(w.co-v.co).length_squared+.000035
            for j,val in w[skin].items():weights[j]=weights.get(j,0)+val/dist
        weights=dict(sorted(weights.items(),key=lambda q:-q[1])[:4])
        for j,val in weights.items():v[skin][j]=val/sum(weights.values())
        return v
    rings=[];N=40
    # 7 closed quad rings, with a rounded wet snow lip, turn-in and recessed matte floor.
    for k,(width,high,depth) in enumerate([(25.1,10.3,-.9),(23.6,9.35,.65),(22.2,8.15,1.05),(21.35,7.3,.25),(20.85,6.9,-1.0),(19.65,6.1,-3.9),(16.7,4.7,-5.1)]):
        ring=[]
        for j in range(N):
            t=j*math.tau/N
            x=width*math.cos(t)
            z=270.3-.114*x-.0079*x*x+high*math.sin(t)*(1+.24*math.cos(t)**2)
            y=79.9+.1*x-.009*x*x+depth
            ring.append(vertex(Vector((x-6.05,-y,z))))
        if k:
            for j in range(N):
                a=(j+1)%N
                face((rings[-1][j],rings[-1][a],ring[a],ring[j]),snow if k<=3 else black)
        rings.append(ring)
    j=k=0;M=len(outer)
    while j<M or k<N:
        if j<M and (k==N or (angles[j+1] if j+1<M else angles[0]+math.tau)<(k+1)*math.tau/N):
            face((outer[j%M],outer[(j+1)%M],rings[0][k%N]),snow);j+=1
        else:
            face((outer[j%M],rings[0][(k+1)%N],rings[0][k%N]),snow);k+=1
    # Fill behind the turn with smooth strips across the width; no shiny central triangle fan.
    r=rings[-1]
    for j in range(N//2):
        face(tuple(dict.fromkeys((r[j],r[j+1],r[-j-1],r[-j]))),black)
    assert all(len(e.link_faces)==2 for r in rings for v in r for e in v.link_edges)
    bm.verts.index_update()
    import json
    (folder/'mouth_loops.json').write_text(json.dumps([[v.index for v in r] for r in rings]))
    bm.normal_update();bm.to_mesh(me);bm.free();me.update()
    print('Snowman mouth: seven rings of 40, closed transitions')
if __name__=='__main__':
    f,ob=load(2)
    bm=bmesh.new();bm.from_mesh(ob.data);bm.verts.ensure_lookup_table()
    faces,vs=patch(bm)
    for v in vs:print(v.index,*(round(a,1) for a in local(v.co)))

