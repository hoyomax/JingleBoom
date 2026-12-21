"""Fitted candy, turned metalwork and felt. Keep support points in source mesh space."""
from math import sin,cos,tau,pi
def cut(scope):
    globals().update(scope)
    if i==10:
        cap=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=(0,0,.222),plane_no=(0,0,1),clear_outer=True,dist=1e-7)
        for v in bm.verts:
            if v not in group:
                group[v]=0
                for key in keys:v[key]=v.co
                v[skin].clear()
                for k,w in nearest(mm(v),0).items():v[skin][k]=w
        ring=[e for e in bm.edges if e.is_boundary and min(mm(v).z for v in e.verts)>221.9]
        faces=bmesh.ops.holes_fill(bm,edges=ring,sides=0)['faces']
        print('SEAL',len(ring),len(faces),sum(e.is_boundary for e in ring))
        for f in faces:
            f.material_index=0
            for l in f.loops:
                l[uv].uv=next(q[uv].uv for q in l.vert.link_loops if q.face not in faces)
    if i==4:
        vs={v for v in bm.verts if group[v]==1792 and (mm(v).z>124.8 or mm(v).z<78 and mm(v).x< -140)}
        closed_cut(vs)
    if i==1:closed_cut({v for v in bm.verts if group[v] in (3380,3452)})
    if i==8:closed_cut({v for v in bm.verts if group[v]==897})
    if i==5:
        vs={v for v in bm.verts if group[v]==2242}
        if vs:bmesh.ops.delete(bm,geom=list(vs),context='VERTS')
def hook():
    gold=metal()
    centre=Vector((-11.45,-10,251))
    h=Vector((.855,-.519,0)).normalized();up=Vector((-.06,-.029,1)).normalized()
    h=(h-up*h.dot(up)).normalized()
    a=np.linspace(-.37*pi,1.37*pi,37)
    path=[centre+h*(15.42*cos(t))+up*(16*sin(t)) for t in a]
    tube(path,2.57,10,gold,lambda p:nearest(p,0))
    # Turned edge, with a second bead on the cap to catch the rim light.
    rows=[];fs=[]
    for z,r in [(215.8,25.6),(220.5,33.3),(224,33.6),(225,32.6),(226,33.6),(227.4,33.1),(228,32.1),(231,31.98),(232.5,32.65),(234,32.44),(235.5,30.92),(236.3,27.8),(237.1,9.1)]:
        row=[]
        for j in range(48):
            a=tau*j/48;base=Vector((-9,-9,z))
            p=base+Vector((r*cos(a),r*sin(a),2.7*sin(a+.5)))
            row.append(vert(p,nearest(p,0)))
        rows.append(row)
    for a,b in zip(rows,rows[1:]):
        for j in range(48):fs.append(face([a[j-1],a[j],b[j],b[j-1]],gold))
    for row in [rows[0],rows[-1]]:fs.append(face(row,gold))
    finish(fs)
def spring():
    # Sample the existing 64 turn stations so both endpoints stay in place.
    coord=lookup[897][0]
    stations=coord[:384].reshape(64,6,3).mean(1)
    assert np.max(np.linalg.norm(np.diff(stations,axis=0),axis=1))<23
    pts=[]
    for j in range(len(stations)-1):
        a,b=stations[j:j+2];d=(b-stations[max(0,j-1)])*.5;e=(stations[min(63,j+2)]-a)*.5
        for t in (0,1/3,2/3):
            pts.append((1-t)**2*(a*(1+2*t)+d*t)+t*t*(b*(3-2*t)-e*(1-t)))
    pts.append(stations[-1])
    slot=addmat(material('MAT_SpringSteel',(.56,.677,.815),.177,.91,coat=.23))
    tube(pts,4.18,10,slot,lambda p:nearest(p,897),ref=Vector((0,0,1)))
def peppermint(slot,g,base,axis,side,L,R,r):
    axis=Vector(axis).normalized();side=Vector(side)
    side=(side-axis*side.dot(axis)).normalized();base=Vector(base);ctr=base+axis*L
    pts=[];widths=[]
    for t in np.linspace(1.53,0,5):
        pts.append(base-axis*(r*sin(t)));widths.append(r*cos(t))
    for t in (.25,.5,.75,1.):
        pts.append(base+axis*(L*t));widths.append(r)
    for a in np.linspace(0,pi,25)[1:]:
        pts.append(ctr+R*((1-cos(a))*side+sin(a)*axis));widths.append(r)
    end=pts[-1]-axis*R*.53
    pts.append(end);widths.append(r)
    for t in np.linspace(0,1.53,6)[1:]:
        pts.append(end-axis*(r*sin(t)));widths.append(r*cos(t))
    tube(pts,widths,14 if i==1 else 18,slot,lambda p:nearest(p,g),pitch=3.72*r)
def sticks():
    slot=addmat(material('MAT_Peppermint',(.87,.05,.026),.199,coat=.35,tex=ROOT/'knit_v5/11_sock/T_Mint.png'))
    if i==1:
        peppermint(slot,3380,(-74,-17,116),(-.23,-.09,1),(-1,-.18,0),31.1,14.9,5.74)
        peppermint(slot,3452,(68,-17,128),(.23,-.094,1),(1,-.22,0),31.1,14.9,5.74)
    else:
        peppermint(slot,1792,(-149,-20,69.5),(-.065,.023,1),(-1,-.357,.01),81.4,18.53,7.48)
def details(scope):
    globals().update(scope)
    if i==10:hook()
    if i==8:spring()
    if i in (1,4):sticks()
