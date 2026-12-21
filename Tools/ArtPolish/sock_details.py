"""Turned cloth patch, individually fitted stitches, a dressed coal opening."""
import numpy as np,math,bmesh
from math import sin,cos,tau,pi
from mathutils import Vector
def tailor(scope):
    globals().update(scope)
    def project(p,fwd):
        q=surface.ray_cast((p+fwd*32)*.001,-fwd,.065)[0]
        if q is not None and ((q*1000-p).length<21):return q*1000
        return p
    def stitch(a,b,ref,r,amt,mat=None):
        ref=Vector(ref).normalized();a=Vector(a);b=Vector(b)
        p=[a.lerp(b,t)+ref*d for t,d in [(0,-1.65),(.148,.36),(.465,amt),(.825,.62),(1,-1.68)]]
        sweep(p,mat or flax,[r*.63,r,r,r,r*.63],n=5,pitch=8.5,ref=ref)
    # The fabric is evaluated in the tangent plane of the original quilt.
    # Weights are transferred per lattice vertex from the red body below it.
    def coords(x,h):
        s=x-10+.127*h+.63*sin(.18*h+.055*x)
        z=h+12-.205*x+.77*sin(.12*x+.09*h)
        return s,z
    from functools import lru_cache
    @lru_cache(None)
    def cloth(x,h):
        s,z=coords(x,h)
        d=106.1-.00635*(s+4)**2-.0036*min(z,0)**2-.0095*max(z-4,0)**2
        a=C+U*s+V*z+F*d
        q=project(a,F)
        return a.lerp(q,.72)+F*(2.88+.28*cos(.43*x+.091*h))
    def piece(x1,x2,y1,y2,i,n,m):
        rows=[];fs=[]
        for j in range(m+1):
            row=[]
            for k in range(n+1):
                x=x1+(x2-x1)*k/n;z=y1+(y2-y1)*j/m
                if k in (0,n) and j in (0,m):
                    x+=1.32*(1 if not k else -1);z+=1.3*(1 if not j else -1)
                p=cloth(x,z)+F*(.34*(i%2)-.53*int(k in (0,n) or j in (0,m)))
                row.append(vert(p))
            rows.append(row)
        def uv(x,y):return (.49-(i%2==0)*0+.5*(i%2)-.47*x/n,.98-.5*(i//2)-.46*y/m)
        for j in range(m):
            for k in range(n):
                f=face([rows[j][k],rows[j][k+1],rows[j+1][k+1],rows[j+1][k]],patch,[uv(k,j),uv(k+1,j),uv(k+1,j+1),uv(k,j+1)])
                fs.append(f)
        grid=[(k,0) for k in range(n)]+[(n,j) for j in range(m)]+[(k,m) for k in range(n,0,-1)]+[(0,j) for j in range(m,0,-1)]
        a=[rows[j][k] for k,j in grid]
        outer=[vert(mm(v)+U*(.76 if k==n else -.76 if k==0 else 0)+V*(.58 if j==m else -.58 if j==0 else 0)-F*1.15) for v,(k,j) in zip(a,grid)]
        bottom=[vert(mm(v)-F*7.5) for v in a]
        for r1,r2 in [(a,outer),(outer,bottom)]:
            for j,v in enumerate(a):
                u1=uv(*grid[j-1]);u2=uv(*grid[j])
                fs.append(face([r1[j-1],r1[j],r2[j],r2[j-1]],patch,[u1,u2,(u2[0]+.006,u2[1]+.006),(u1[0]+.006,u1[1]+.006)]))
        # Return the hem behind the garment and seal the fabric panel.
        fs.append(face(bottom[::-1],patch,[(.25+(i%2)*.5,.25+(1-i//2)*.5)]*len(bottom),False))
        for f in fs:
            f.normal_update()
        bmesh.ops.recalc_face_normals(bm,faces=fs)
        if fs[len(fs)//8].normal.dot(F)<0:bmesh.ops.reverse_faces(bm,faces=fs)
    piece(-48,13,-2,34,0,8,5)
    piece(14,46,-2,34,1,5,5)
    piece(-48,5,-34,-3,2,7,5)
    piece(6,46,-34,-3,3,6,5)
    for j,x in enumerate(np.linspace(-40,39,8)):
        stitch(cloth(x,-6.1),cloth(x+.52*cos(j),.99),F,.81,1.1)
    for j,h in enumerate([-28,-20,-12,3,11,19,27]):
        x=5.5 if h<0 else 13.5
        stitch(cloth(x-3.98,h+.67),cloth(x+3.98,h-.67),F,.82,1.18)
    for j,x in enumerate([-39,-25.8,-11.7,3.6,18.8,36.7]):
        for side in [1,-1]:
            a=cloth(x,side*28.4);b=cloth(x+2.6*sin(x*.16+side),side*38.6)-F*3
            stitch(a,b,F,1.36,1.54)
    for side in [-1,1]:
        for z in [-23,-7,7,22]:
            stitch(cloth(side*42,z),cloth(side*52,z+2.1*cos(z))-F*3.7,F,1.27,1.5)
    def cross(p,N,r=1.4,size=6):
        f=Vector(N).normalized()
        right=Vector((0,0,1)).cross(f).normalized()
        up=f.cross(right).normalized()
        for i,side in enumerate([1,-1]):
            axis=(right+up*(.68*side)).normalized()
            points=[project(p+axis*size*t,f)+f*lift for t,lift in [(-1,-2.5),(-.72,.72),(0,1.65+1.56*i),(.72,.72),(1,-2.5)]]
            sweep(points,flax,[r*.68,r,r,r,r*.68],n=6,pitch=10,ref=f)
    for p,n in zip(pins,[(-.28,.93,.18),(-.23,-.76,.64),(-.49,-.76,.58),(.35,-.86,.2),(.48,-.88,.12)]):
        cross(p,n,1.39,7.85)
    for side in [-1,1]:
        a=cloth(27-6,-22-side*5)
        b=cloth(27+6,-22+side*5)
        stitch(a,b,F,1.21,2.16+side*.7)
    # Cut coal planes, low roughness graphite highlights and a red binding
    # following the opening, inside the two original crossed reinforcements.
    ctr=Vector((20.7,-72.6,126.8));norm=Vector((.384,-.917,.104)).normalized()
    right=V.cross(norm).normalized();up=norm.cross(right).normalized()
    def point(a,b,d):return ctr+right*a+up*b+norm*d
    poly=[(-24,5),(-18,17),(-9,23),(5,21),(19,13),(24,4),(22,-9),(12,-20),(-1,-22),(-17,-10)]
    h=[2,4.3,1.4,3.7,4,2.65,4.23,2.88,4.52,2.13]
    ws=weights(np.array(ctr))
    vs=[]
    for j,(x,y) in enumerate(poly):
        vs.extend([vert(point(x*.92,y*.91,-13),ws),vert(point(x*1.056,y,h[j]),ws),vert(point(.79*x,.70*y,11.65+h[j]*.86),ws)])
    for x,y,d in [(-8,4,18.4),(6,7,17.56),(10,-6,16.7),(-5,-7,17.5)]:
        vs.append(vert(point(x,y,d),ws))
    hull=bmesh.ops.convex_hull(bm,input=vs,use_existing_faces=False)
    for f in hull['geom']:
        if isinstance(f,bmesh.types.BMFace):
            f.material_index=rock;f.smooth=False
            for l in f.loops:
                d=mm(l.vert)-ctr;l[uv].uv=(.5+d.dot(right)/60,.5+d.dot(up)/60)
    bmesh.ops.delete(bm,geom=[v for v in vs if not v.link_faces],context='VERTS')
    for side in (-1,1):
        path=[(0,31.2,.3),(6.3,26.55,2.11),(15.3,22.75,2.05),(23.6,15.8,1.9),(27.78,6.12,1.95),(28,0,1.99),(26.4,-10.12,1.6),(22.4,-16.43,2.06),(15.5,-21.21,1.91),(7,-25.7,1.61),(0,-31.2,.4)]
        centres=[project(point(side*x,y-1.6*side*sin(j*.31),0),norm)+norm*(depth+.31) for j,(x,y,depth) in enumerate(path)]
        for j in range(2,9):
            dep=(centres[j]-ctr).dot(norm)
            centres[j]+=norm*max(0,1.5-dep)
        for s in (1,-1):
            curve=[p+right*(1.08*s*cos(j*2.7))+norm*(1.12*s*sin(j*2.7)) for j,p in enumerate(centres)]
            sweep(curve,ruby,[1.01,1.68,1.78,1.75,1.77,1.81,1.7,1.68,1.74,1.64,.93],n=6,pitch=15,ref=norm)
