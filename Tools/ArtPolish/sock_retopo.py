"""Replace the old sewn-on clutter under the quilt and the upper fleece edge."""
import math,numpy as np
def remove_pleats(scene):
    globals().update(scene)
    def cut(group):
        base.difference_update(group)
        bmesh.ops.delete(bm,geom=list(group),context='VERTS')
        wire=[e for e in bm.edges if e.is_wire]
        if wire:bmesh.ops.delete(bm,geom=wire,context='EDGES')
        base.intersection_update({v for v in bm.verts if v.link_faces})
        loops=[]
        edges={e for e in bm.edges if e.is_boundary and e.verts[0] in base}
        while edges:
            e=edges.pop();a,b=e.verts;vs=[a,b]
            while b!=a:
                rest=[e for e in b.link_edges if e in edges];assert len(rest)==1,(len(rest),mm(b),len(vs))
                e=rest[0];edges.remove(e);b=e.other_vert(b)
                if b!=a:vs.append(b)
            loops.append(vs)
        print('RETOPO',list(map(len,loops)),flush=True)
        return loops
    def orient(fs):
        bmesh.ops.recalc_face_normals(bm,faces=fs)
        if any(not e.is_contiguous for e in fs[0].edges):bmesh.ops.reverse_faces(bm,faces=fs)
    def new(p,w):
        a=vert(p,w);base.add(a);return a
    def avg(at):
        return dict(at[skin].items())
    def in_patch(p):
        x,y,z=p
        u=.46*(x+27)-y*.888;h=z-136;d=-.888*(x+27)-y*.46
        return ((h-8+.19*(u+10))/43)**8+((u+10-.133*(h-12))/58)**8<1 and d>60
    one,=cut([v for v in base if in_patch(initial[v])])
    fs=[]
    def cloth_face(row):
        fs.append(face(row,darn,[(mm(q).dot(U)/52,mm(q).z/54) for q in row]))
    rings=[one]
    for t in [.18,.45,.73]:
        ring=[]
        for j,v in enumerate(one):
            p=mm(v).lerp((mm(one[j-1])+mm(one[(j+1)%len(one)]))*.5,min(.8,t*2))
            p=p.lerp(C-U*10+V*6+F*106,t)
            s=(p-C).dot(U);h=(p-C).dot(V)
            dep=104.3-.0064*(s+3)**2-.0097*max(h-2,0)**2-.003*min(0,h)**2
            p+=F*(dep-(p-C).dot(F))*min(1,t*3.44)
            ring.append(new(p,weights(np.array(p))))
        rings.append(ring)
    for a,b in zip(rings,rings[1:]):
        for j,q in enumerate(a):cloth_face([a[j-1],q,b[j],b[j-1]])
    p=C-U*10+V*6+F*104.7;center=new(p,weights(np.array(p)))
    for j,v in enumerate(rings[-1]):cloth_face([rings[-1][j-1],v,center])
    orient(fs)
    def cuff(p):
        x,y,z=p
        return 70<z<86 and math.hypot(x+34,y)>81
    loops=cut([v for v in base if cuff(initial.get(v,mm(v)))])
    assert len(loops)==2
    lo,hi=sorted(loops,key=lambda x:sum(mm(q).z for q in x)/len(x))
    def angle(v):
        q=mm(v);return math.atan2(q.x+34,-q.y)%tau
    def sort(vs):
        a=np.unwrap([angle(v) for v in vs])
        if a[0]>a[-1]:vs=vs[::-1]
        j=min(range(len(vs)),key=lambda i:angle(vs[i]))
        return vs[j:]+vs[:j]
    lo,hi=sort(lo),sort(hi)
    def angles(vs):
        raw=np.unwrap([angle(q) for q in vs])
        a=raw*.34+np.convolve(np.r_[raw[-2:]-tau,raw,raw[:2]+tau],[.08,.22,.4,.22,.08],mode='valid')*.66
        for j in range(1,len(a)):a[j]=max(a[j],a[j-1]+.018)
        return a
    low=angles(lo);high=angles(hi);mid=np.arange(86)*tau/86
    levels=[(lo,low)]
    for a,radius,z in [(low,110,70.9),(mid,107,77.6),(mid,101,81.25),(mid,92.1,80.7),(high,89.94,79.18)]:
        ring=[]
        for t in a:
            r=radius+1.24*sin(19*t+.02*z)+.62*cos(33*t-.07*z)
            h=z+1.13*cos(23*t)+.71*sin(14*t+.43*z)
            p=Vector((-34+r*sin(t),r*cos(t)*-.977,h))
            ring.append(new(p,weights(np.array(p))))
        levels.append((ring,a))
    levels.append((hi,high));fs=[]
    for index,((a,as0),(b,bs0)) in enumerate(zip(levels,levels[1:])):
        m,n=len(a),len(b);i=j=0
        ts=[0,.14,.31,.465,.55,.60,.78]
        sa=np.r_[as0,as0[0]+tau];sb=np.r_[bs0,bs0[0]+tau]
        while i<m or j<n:
            next1=sa[i+1] if i<m else 999;next2=sb[j+1] if j<n else 999
            q=[a[i%m]];coords=[(sa[i]*8/tau,ts[index])]
            if next1<=next2+.024:
                i+=1;q.append(a[i%m]);coords.append((sa[i]*8/tau,ts[index]))
            if next2<=next1+.024:
                q.append(b[(j+1)%n]);coords.append((sb[j+1]*8/tau,ts[index+1]))
                q.append(b[j%n]);coords.append((sb[j]*8/tau,ts[index+1]));j+=1
            else:q.append(b[j%n]);coords.append((sb[j]*8/tau,ts[index+1]))
            if index==5:
                coords=[(x*1.35,mm(v).z/57) for (x,y),v in zip(coords,q)]
            fs.append(face(q,darn if index==5 else fleece,coords))
    orient(fs)
    print('STITCHED',sum(not e.is_manifold for v in base for e in v.link_edges),flush=True)
    bm.normal_update()
