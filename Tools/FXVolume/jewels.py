"""Closed triangle solids. No image or raster text renderer."""
from space import *
from shapely import Polygon, MultiPolygon, LineString, Point, union_all, constrained_delaunay_triangles, get_parts, get_coordinates, points as qpoints, distance, shortest_line, affinity, make_valid
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

def rgb(s):
    return (V(list(bytes.fromhex(s)),dtype=float)/255)**2.2

class Outline(BasePen):
    def __init__(self,glyphs):
        super().__init__(glyphs)
        self.polys=[]
    def _moveTo(self,p): self.pts=[p]
    def _lineTo(self,p): self.pts.append(p)
    def _curveToOne(self,a,b,end):
        start=V(self.pts[-1])
        for u in np.linspace(.1,1.,10):self.pts.append((1-u)**3*start+3*(1-u)**2*u*V(a)+3*(1-u)*u**2*V(b)+u**3*V(end))
    def _qCurveToOne(self,p,end):
        start=V(self.pts[-1])
        for u in np.linspace(.1,1.,10):self.pts.append((1-u)**2*start+2*u*(1-u)*V(p)+u*u*V(end))
    def _closePath(self):
        if len(self.pts)>2:self.polys.append(Polygon(self.pts).buffer(0))
    _endPath=_closePath

def glyphs(font,phrase):
    f=TTFont('C:/Windows/Fonts/'+font,fontNumber=0)
    glyphs=f.getGlyphSet(); cmap=f.getBestCmap()
    whole=[]
    for char in phrase:
        o=Outline(glyphs)
        glyphs[cmap[ord(char)]].draw(o)
        shape=Polygon()
        for p in sorted(o.polys,key=lambda x:-x.area):shape=shape.symmetric_difference(p)
        x,y,X,Y=shape.bounds
        shape=affinity.translate(shape,-.5*(x+X),-.5*(y+Y))
        shape=affinity.scale(shape,1/(X-x),1/max(.89*(X-x),Y-y),origin=(0,0))
        shape=affinity.skew(shape,xs=5.5,origin=(0,0))
        whole.append(shape.buffer(.012,quad_segs=4).buffer(-.010,quad_segs=4).simplify(.00065))
    return whole

def flat(tri):
    n=norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))
    return np.repeat(n,3,axis=0)

def vtx(tri,col,metal=.86,glow=.02,ns=None):
    p=np.asarray(tri).reshape(-1,3)
    n=flat(p.reshape(-1,3,3)) if ns is None else ns
    return np.c_[p,n,np.tile(rgb(col),(len(p),1)),np.ones(len(p))*metal,np.ones(len(p))*glow].astype('f')

def tess(shape):
    faces=get_parts(constrained_delaunay_triangles(shape))
    pts=get_coordinates(faces).reshape(-1,4,2)[:,:3]
    return pts.reshape(-1,2)

def plates(g,z0,z1,c,metal,glow=0.):
    pieces=[]
    for poly in get_parts(g):
        if poly.geom_type!='Polygon' or poly.area < .000001:continue
        for ring in (poly.exterior,*poly.interiors):
            q=V(ring.coords)
            a=np.c_[q[:-1],np.full(len(q)-1,z0)]
            b=np.c_[q[1:],np.full(len(q)-1,z0)]
            v=V([0,0,z1-z0])
            pieces.append(vtx(np.stack([a,b,b+v,a,b+v,a+v],axis=1),c,metal,glow))
    return np.vstack(pieces)

def cap(g,z,c,metal,glow=0.,back=False):
    q=tess(g)
    return vtx(np.c_[q,np.full(len(q),z)],c,metal,glow,np.tile([0.,0.,-1. if back else 1.],(len(q),1)))

def bevel(outer,inner,z1,z2,color,metal,glow=0.):
    q=tess(outer.difference(inner))
    pts=qpoints(q)
    w=distance(pts,outer.boundary)
    h=distance(pts,inner.boundary)
    height=z1+(z2-z1)*w/np.maximum(w+h,.000001)
    return vtx(np.c_[q,height],color,metal,glow)

def typepiece(base):
    B=lambda g,x:g.buffer(x,quad_segs=4).simplify(.00035)
    outer=B(base,.057); side=B(base,.04); top=B(base,.019); inner=B(base,-.009)
    return np.vstack([
        cap(side,-.173,'8e0e21',.32,back=True),
        bevel(outer,side,-.146,-.173,'ffab37',.84),
        plates(outer,-.146,-.05,'c70e28',.38),
        bevel(outer,side,-.05,-.018,'ffab32',.83),
        cap(side,-.018,'f9b137',.85),
        plates(top,-.017,.013,'7f1221',.27),
        cap(top,.013,'ac0c23',.19,.12),
        plates(base,.013,.067,'eb7e1a',.85),
        bevel(base,inner,.067,.085,'ffda73',.86,.11),
        cap(inner,.085,'fff3c9',.20,.37)])

def star(n=5,ratio=.455):
    q=np.arange(n*2)*pi/n
    return np.stack([-np.sin(q),np.cos(q)],1)*np.where(np.arange(2*n)%2,ratio,1.)[:,None]

def gem(n=5,ratio=.48):
    pts=star(n,ratio)
    v=np.c_[pts,np.zeros(n*2)]
    tri=[]
    for p,q in zip(v,np.roll(v,-1,axis=0)):
        tri.extend([[p,q,[0,0,.38]],[q,p,[0,0,-.38]]])
    return vtx(V(tri),'ffffff',.92,.035)

def crystal():
    twig=[LineString([(0,0),(0,.98)])]
    for i in [-1,1]:
        for y,l in [(.22,.16),(.48,.235),(.69,.173)]:
            twig.append(LineString([(0,y),(i*l,y+l*.78)]))
    twig=union_all(twig).buffer(.034,cap_style='square',quad_segs=1)
    g=union_all([affinity.rotate(twig,j*60,origin=(0,0)) for j in range(6)]).simplify(.005)
    return np.vstack([cap(g,.036,'ffffff',.65,.3),cap(g,-.036,'ffffff',.65,.3,True),
                      plates(g,-.036,.036,'c0ecff',.84,.22)])

def diamond():
    v=V([[1,0,0],[0,0,1],[-1,0,0],[0,0,-1]])
    return vtx(V([[p,q,[0,-1,0]] for p,q in zip(v,np.roll(v,-1,axis=0))]+
                 [[q,p,[0,1,0]] for p,q in zip(v,np.roll(v,-1,axis=0))]),'ffffff',.85,.1)
def save_obj(path,groups):
    with path.open('w',encoding='utf8') as file:
        idx=1
        for name,verts in groups:
            file.write(f'o {name}\n')
            np.savetxt(file,verts[:,:3],fmt='v %.6f %.6f %.6f')
            np.savetxt(file,verts[:,3:6],fmt='vn %.6f %.6f %.6f')
            for k in range(idx,idx+len(verts),3):file.write(f'f {k}//{k} {k+1}//{k+1} {k+2}//{k+2}\n')
            idx+=len(verts)
@lru_cache(None)
def title_geometry(font,phrase):
    return [typepiece(g) for g in glyphs(font,phrase)]
