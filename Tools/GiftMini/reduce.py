"""Isolate material islands so face and ornaments have a dedicated decimation budget. glTF coordinates throughout."""
import bpy,bmesh,sys,json,numpy as np
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/HatMotion'))
from model import read_glb,rot
out=root/'output/GiftMini'
assets=root/'app/src/main/assets'
src=[assets/'winter'/f'hat_{i}.glb' for i in range(1,13)]+[assets/'props'/(n+'.glb') for n in 'snow pig clock coal cookie turkey'.split()]
cat=json.loads((assets/'winter/catalogue.json').read_bytes())
targets=[
[986,144,228,44,18,114,240,0,48,10,48,10,48,10],
[1480,82,84,292],[1164,168,272,160,108],[820,70,104,104,320,136,184,190],
[894,92,248,54,620,86],[752,440,284,12,0,48,50,70,32,288,0],
[1564,356],[1246,258,374,90],[1308,456,180],[1420,360],
[612,254,70,104,80,50,150,92,100,68,74,82,188,0],[1550,286,0],
[1260],[160,56,448,1292],[558,1410],[174,1548],[120,1270,362,224],[1900]]
def coal_eyes():
    # The source atlas intersects both pupils at UV seams. Give the eyes a continuous mapping.
    result=[]
    for c in ((-.0149,.0061,.0403),(.0179,.0041,.0367)):
        i,j=np.mgrid[0:13,0:7]
        theta=i*(np.pi/6)
        r=j*2.47/6
        x=np.cos(theta)*np.sin(r);y=np.sin(theta)*np.sin(r);z=np.cos(r)
        coords=np.stack((x*.00965,y*.01055,z*.00795),axis=-1)+c
        mesh=np.concatenate([coords,np.stack([x,y,z,.5+.46*x,.5-.46*y],axis=-1)],axis=-1)
        q=np.arange(91).reshape(13,7)[:-1,:-1]
        ix=np.stack([q,q+1,q+7,q+7,q+1,q+8],axis=-1).reshape(-1,3)
        ix=ix[(ix[:,0]%7!=0)|(ix[:,2]-ix[:,0]==1)]
        result.append(mesh.reshape(-1,8)[ix.ravel()])
    return np.concatenate(result).astype('f')
def tinsel(p,u):
    rows=[]
    for first,count in [(0,26),(156,30),(336,32)]:
        line=p[first:first+2*count].reshape(-1,2,3).mean(1)
        radial=line.copy()
        radial[:,1]=0
        radial/=np.maximum(np.linalg.norm(radial,axis=1,keepdims=True),1.e-8)
        arc=np.gradient(line,axis=0)
        side=np.cross(arc,radial)
        side/=np.maximum(np.linalg.norm(side,axis=1,keepdims=True),1.e-8)
        side*=np.sign(side[:,1:2])
        pts=np.repeat(line+.007*radial,2,axis=0)
        pts[::2]+=.008*side;pts[1::2]-=.008*side
        norm=np.repeat(radial,2,axis=0)
        norm[::2]+=.65*side;norm[1::2]-=.65*side
        data=np.c_[pts,norm,u[first:first+count*2]]
        k=np.arange(count-1)*2
        tris=np.stack([k,k+1,k+2,k+2,k+1,k+3],-1).reshape(-1,3)
        a,b,c=pts[tris].transpose(1,0,2)
        flip=(np.cross(b-a,c-a)*norm[tris[:,0]]).sum(1)<0
        tris[flip]=tris[flip,::-1]
        rows.append(data[tris.ravel()])
    return np.concatenate(rows).astype('f')
def brim():
    # A closed swept band replaces the high-density fibre shell on the tree.
    a,b=np.mgrid[0:21,0:7]
    t=2*np.pi*a/20;v=2*np.pi*b/6
    x,y,z=np.cos(t),np.sin(v),np.sin(t)
    r=.093+.021*np.cos(v)+.0014*np.sin(t*7)
    q=np.stack([x*r,.026+.026*y+.0015*np.sin(5*t),z*r,x*np.cos(v),y,z*np.cos(v),a/4,b/6],axis=-1)
    u=np.arange(147).reshape(21,7)[:-1,:-1]
    ix=np.stack([u,u+1,u+7,u+7,u+1,u+8],axis=-1)
    return q.reshape(-1,8)[ix.ravel()].astype('f')
def decimate(p,uv,f,n,model,slot):
    m=bpy.data.meshes.new('Island')
    m.from_pydata((p*100).tolist(),[],f.tolist())
    m.update()
    layer=m.uv_layers.new()
    layer.data.foreach_set('uv',np.ascontiguousarray(uv[f].reshape(-1),dtype='f'))
    bm=bmesh.new();bm.from_mesh(m)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00009)
    bm.to_mesh(m);bm.free();m.update()
    ob=bpy.data.objects.new('Part',m)
    bpy.context.scene.collection.objects.link(ob)
    mod=ob.modifiers.new('Simplify','DECIMATE');mod.use_collapse_triangulate=True
    if (model,slot) in [(15,1),(14,1),(6,0),(8,0),(16,1),(0,0),(10,0),(4,0)]:
        group=ob.vertex_groups.new(name='KeepFace')
        for vert in m.vertices:
            x,y,z=np.array(vert.co)/100.
            if model==15:face=abs(x)<.034 and -.009<y<.017 and z>.032
            elif model==14:face=abs(x)<.033 and -.028<y<.018 and z>.012
            elif model==6:face=abs(x)<.065 and .023<y<.110 and z>.09
            elif model==8:face=z>.06 and .025<y<.118 and abs(x)<.065
            elif model==16:face=z>.024 and abs(x)<.034 and -.043<y<-.008
            elif model==10:face=z>.045 and x>.08
            elif model==4:face=x>.07 and .13<y<.23
            else:face=y>.25
            group.add([vert.index],.76 if face else 1.,'REPLACE')
        mod.vertex_group=group.name;mod.vertex_group_factor=.00007
    mod.ratio=min(1,(n+.25)/max(1,len(m.polygons)))
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    md=ev.data
    vc=len(md.vertices);lc=len(md.loops)
    assert lc==3*len(md.polygons)
    pos=np.empty(vc*3,'f');md.vertices.foreach_get('co',pos)
    nor=np.empty_like(pos);md.vertices.foreach_get('normal',nor)
    ix=np.empty(lc,'i');md.loops.foreach_get('vertex_index',ix)
    tex=np.empty(lc*2,'f');md.uv_layers[0].data.foreach_get('uv',tex)
    a=np.c_[pos.reshape(-1,3)[ix]*.01,nor.reshape(-1,3)[ix],tex.reshape(-1,2)].reshape(-1,3,8)
    x,y,z=a[:,:,:3].transpose(1,0,2)
    a=a[np.linalg.norm(np.cross(y-x,z-x),axis=1)>1e-11]
    bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(m)
    return a.reshape(-1,8)
def parts(path,off=(0,0,0)):
    g,r,_=read_glb(path)
    mats={}
    def collect(i,w):
        n=g['nodes'][i]
        s=np.eye(4)
        s[:3,:3]=rot(n.get('rotation',[0,0,0,1]))@np.diag(n.get('scale',[1]*3))
        s[:3,3]=n.get('translation',[0]*3)
        if 'matrix' in n:s=np.reshape(n['matrix'],(4,4)).T
        mats[i]=w@s
        for j in n.get('children',[]):collect(j,mats[i])
    for i in g['scenes'][g.get('scene',0)]['nodes']:collect(i,np.eye(4))
    for i,n in enumerate(g['nodes']):
        if 'mesh' not in n:continue
        w=mats[i]
        m=g['meshes'][n['mesh']]
        for q in m['primitives']:
            a=q['attributes'];p=r(a['POSITION']).copy()
            for k,t in zip(n.get('weights',m.get('weights',[])),q.get('targets',[])):
                if k and 'POSITION' in t:p+=k*r(t['POSITION'])
            u=r(a['TEXCOORD_0']) if 'TEXCOORD_0' in a else np.zeros((len(p),2))
            yield p@w[:3,:3].T+w[:3,3]+off,u,r(q['indices']).reshape(-1,3).astype('i')
if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for i in list(map(int,sys.argv[sys.argv.index('--')+1:])) or range(18):
        args=list(parts(src[i]))
        if not i:
            for item in cat['tree']['balls']: args.extend(parts(src[0].parent/item['asset'],item['xyz']))
        data={}
        for j,((p,u,f),budget) in enumerate(zip(args,targets[i],strict=True)):
            if not budget:continue
            if i==12:f=f[f.max(axis=1)<4947]
            if (i,j)==(0,6):a=brim()
            elif (i,j)==(0,1):a=tinsel(p,u)
            else:a=decimate(p,u,f,budget,i,j)
            if len(a):data[str(j)]=a
        if i==15:data['2']=coal_eyes()
        print(i,sum(len(v)//3 for v in data.values()),[len(v)//3 for v in data.values()],flush=True)
        np.savez(out/f'{i}.npz',**data)
