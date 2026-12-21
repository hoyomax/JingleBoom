"""Recover the user's approved type outline as closed bevelled gold solids.
Only this offline authoring step reads the reference. The live material is procedural."""
from jewels import *
from PIL import Image
from shapely import box,orient_polygons
ROWS=[(27,269),(300,511),(541,758),(789,1023),(1048,1271),(1297,1520)]
CUTS=[[170,270,359],[153,246,352],[157,264,358],[156,258,350],[174,262,359],[161,259,349],[165,262,349],[165,257,352],[170,268,358],[153,249,341],[168,264,357],[155,249,348]]
# Separate the bell at an outside knot. It is replaced by geometry in the scene.
BELL=[(90,71),(0,0),(-442,69),(0,0),(0,0),(86,44),(-439,80),(0,0),(91,50),(0,0),(0,0),(-430,85)]
def outlines():
    source=np.asarray(Image.open(HERE/'input/puppets.png').convert('RGB'))
    r,g,b=source.astype(float).transpose(2,0,1)
    mask=(r>91)&(g>r*.746)&(b>.498*r)&(r>=g)
    for n in range(12):
        x=n%2*512;y0,y1=ROWS[n//2]
        spans=[]
        for y,row in enumerate(mask[y0:y1,x:x+512]):
            for a,z in np.flatnonzero(np.diff(np.r_[False,row,False])).reshape(-1,2):
                spans.append(box(a,-y-1,z,-y))
        bins=[[] for j in range(4)]
        for shape in get_parts(union_all(spans)):
            l,bot,h,top=shape.bounds
            xx=(l+h)*.5
            j,cut=BELL[n]
            if j and (-bot<cut and (h<j if j>0 else l>-j)):continue
            if n==7 and h<85 and -bot<73:continue
            if n==10 and -bot<36 and h<115:continue
            if shape.area<8.:continue
            dest=int(np.searchsorted(CUTS[n],xx))
            if n==6 and 127<l<133 and h>195:dest=1
            if n==8 and 334<l<340 and h>390:dest=3
            bins[dest].append(shape)
        result=[]
        for group in bins:
            base=union_all(group).simplify(.71)
            base=base.buffer(.97,quad_segs=2).buffer(-.54,quad_segs=2).simplify(.54)
            base=union_all([p for p in get_parts(base) if p.area>32])
            result.append(base)
        yield result
def press(g):
    # The front rises above a 6 px gold wall. The perimeter slopes towards a machined arris.
    outer=orient_polygons(g.buffer(.682,join_style='mitre',mitre_limit=1.52).simplify(.509))
    inner=g.buffer(-1.33,quad_segs=2).simplify(.566).intersection(outer)
    back=g.buffer(-.291,quad_segs=1).simplify(.69).intersection(outer)
    v=np.vstack([cap(back,-4.3,'ffffff',.31,back=True),
        bevel(outer,back,-3.,-4.3,'ffffff',.59),
        plates(outer,-3.,2.04,'ffffff',.19),
        bevel(outer,inner,2.04,4.95,'ffffff',.87),
        cap(inner,4.95,'ffffff',1.)])
    return v
def build():
    directory=HERE/'input/glyphs'
    directory.mkdir(exist_ok=True)
    for n,forms in enumerate(outlines()):
        data={}
        pieces=[]
        for j,g in enumerate(forms):
            x,y,X,Y=g.bounds
            # Pivot at the highest real stroke, not at the bounding-box centre.
            line=get_coordinates(g)
            pin=line[np.argmax(line[:,1])]
            local=affinity.translate(g,-pin[0],-pin[1])
            mesh=press(local)
            pieces.append(mesh)
            data['g'+str(j)]=mesh
            data['pin'+str(j)]=pin
            data['box'+str(j)]=[x,y,X,Y]
        np.savez(directory/f'{n+1:02}.npz',**data)
        print(n+1,sum(len(i)//3 for i in pieces),[tuple(np.round(data['pin'+str(i)],1).tolist()) for i in range(4)],flush=True)
if __name__=='__main__':build()
