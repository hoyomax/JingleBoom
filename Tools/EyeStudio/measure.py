import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from survey import *
# center x,z, width, angle, center y (mm)
FRAMES={1:(80,282,98,0,-25),2:(-4,288,95,-4,-74),3:(-23,107,131,-22,-46),4:(-29,116,110,-20,-88),5:(101,170,54,0,-5),6:(-36,38,84,-23,-90),7:(0,78,120,0,-142),8:(-6,135,112,0,-70),9:(-28,121,128,-16,-88),10:(-38,93,133,-21,-96),11:(122,118,87,0,-20),19:(70,195,53,0,-75)}
OLD={2:[2924,3124],3:[3648,3848],4:[2952,3152],6:[1982,2182],7:[2871,2999,3127,3255],9:[2884,3084],10:[2782,2982]}
def basis(code):
    x,z,w,angle,y=FRAMES[code]
    ang=math.radians(angle);F=Vector((math.sin(ang),-math.cos(ang),0))
    return Vector((x,y,z)),Vector((-F.y,F.x,0)),Vector((0,0,1)),F,w
def project(ob,code,skip):
    me=ob.data;me.calc_loop_triangles()
    T,H,V,F,w=basis(code)
    N=480;img=np.zeros((N,N,4),'f');img[:,:,3]=1
    depths=np.zeros((N,N),'f')-1000
    tx=next(n.image for n in me.materials[0].node_tree.nodes if n.type=='TEX_IMAGE' and 'BaseColor' in n.image.name)
    W,B=tx.size; px=np.empty(W*B*4,'f');tx.pixels.foreach_get(px);px=px.reshape(B,W,4)
    screen=np.array([v.co*1000-T for v in me.vertices])@np.array([H,V,F]).T
    screen[:,:2]=(screen[:,:2]/w+.5)*N
    uv=np.array([p.uv for p in me.uv_layers.active.data])
    for tr in me.loop_triangles:
        if tr.vertices[0] in skip or tr.material_index:continue
        pts=screen[list(tr.vertices)]
        (x,y),(u,v)=np.maximum(0,np.floor(pts[:,:2].min(0))).astype(int),np.minimum(N,np.ceil(pts[:,:2].max(0))).astype(int)
        if x>=u or y>=v:continue
        a=np.column_stack((pts[:,:2],np.ones(3)))
        if abs(np.linalg.det(a))<1e-7:continue
        yy,xx=np.mgrid[y:v,x:u]
        b=np.stack((xx+.5,yy+.5,np.ones_like(xx)),axis=-1)@np.linalg.inv(a)
        zz=b@pts[:,2];win=(b.min(-1)>=-1e-6)&(zz>depths[y:v,x:u])
        if not win.any():continue
        cu=b[win]@uv[list(tr.loops)]
        img[y:v,x:u][win]=px[(cu[:,1]*B).astype(int)%B,(cu[:,0]*W).astype(int)%W]
        depths[y:v,x:u][win]=zz[win]
    np.save(WORK/f'proj_{code:02d}.npy',depths)
    out=bpy.data.images.new('uv_probe',width=N,height=N,float_buffer=True)
    out.pixels.foreach_set(img.ravel());out.filepath_raw=str(WORK/f'proj_{code:02d}.png');out.file_format='PNG';out.save()
if __name__=='__main__':
    for i in [1,5,8,11,9,3,6,2,4,7,10]:
        _,o=load(i);skip={k for g in parts(o.data) if min(g) in OLD.get(i,[]) for k in g}
        project(o,i,skip)
        if i==9:project(o,19,skip)

