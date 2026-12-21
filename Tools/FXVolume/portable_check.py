"""Decode the exported files, reconstruct skin & animations from bytes and compare pivot tracks."""
from portable import *
from check import read_file
class Model:
    def __init__(self,n):
        g,r,h=read_glb(PACK/f'{n:02}.glb')
        import io
        b=(PACK/f'{n:02}.glb').read_bytes()
        start=28+struct.unpack_from('<I',b,12)[0]
        self.textures=[]
        for img in g['images']:
            buffer=g['bufferViews'][img['bufferView']]
            p=start+buffer['byteOffset']
            frame=Image.open(io.BytesIO(b[p:p+buffer['byteLength']]))
            assert frame.size==(128,128) and frame.mode=='RGB'
            self.textures.append(np.asarray(frame)/255.)
        sk=g['skins'][0]
        self.inv=r(sk['inverseBindMatrices']).astype(float)
        node=g['nodes'][sk['skeleton']]
        self.base=mat(p=node['translation'],scale=node['scale'])
        anim=g['animations'][0]
        sam=anim['samplers']
        self.t=r(sam[0]['input']).astype(float)
        assert np.all(np.diff(self.t)>0)
        attrs=['translation','rotation','scale']
        self.curves={key:V([[g['nodes'][j][key] for j in sk['joints']]]*len(self.t)) for key in attrs}
        for ch in anim['channels']:
            target=ch['target']
            j=sk['joints'].index(target['node'])
            self.curves[target['path']][:,j,:]=r(sam[ch['sampler']]['output'])
        assert np.max(abs(np.linalg.norm(self.curves['rotation'],axis=-1)-1))<.00001
        assert self.curves['scale'].min()>0
        self.sub=[]
        tris=0
        for p in g['meshes'][0]['primitives']:
            attrs={k:r(i) for k,i in p['attributes'].items()}
            pos=attrs['POSITION'];normal=attrs['NORMAL'];ids=r(p['indices'])
            assert ids.max()<len(pos) and len(ids)%3==0
            assert np.max(abs(np.linalg.norm(normal,axis=1)-1))<.0001
            assert (attrs['WEIGHTS_0'][:,0]==1).all()
            bones=attrs['JOINTS_0'][:,0];assert bones.max()<len(sk['joints'])
            material=g['materials'][p['material']]
            pbr=material['pbrMetallicRoughness']
            col0=np.broadcast_to(pbr['baseColorFactor'][:3],pos.shape)*attrs.get('COLOR_0',1.)
            if p['material']==0:
                uv=attrs['TEXCOORD_0'];tan=attrs['TANGENT']
                assert np.max(abs(np.sum(tan[:,:3]*normal,axis=1)))<.00001
                assert np.min(abs(tan[:,3]))==1
                # Vertex-sampled diagnostic only. Standard glTF viewers shade the actual UV map per pixel.
                x,y=np.mod(np.floor(128*uv).astype(int),128).T
                col0*=self.textures[0][y,x]**2.2
                xn,yn,zn=(self.textures[1][y,x]*2.-1.).T
                normal=norm(normal*zn[:,None]+.53*(tan[:,:3]*xn[:,None]+np.cross(normal,tan[:,:3])*(yn*tan[:,3])[:,None]))
            self.sub.append((pos,normal,bones,ids,col0,pbr['metallicFactor'],[.51,.14,2.7,.12][p['material']]))
            tris+=len(ids)//3
        assert sorted(p[5] for p in self.sub)==sorted([m["pbrMetallicRoughness"]["metallicFactor"] for m in g["materials"]])
        self.tris=tris;self.digest=h
    def pose(self,t):
        k=min(len(self.t)-2,max(0,np.searchsorted(self.t,t)-1))
        u=np.clip((t-self.t[k])/(self.t[k+1]-self.t[k]),0.,1.)
        p,q,s=[v[k]*(1-u)+v[k+1]*u for v in self.curves.values()]
        return self.base@affine(rot(q)*s[:,None,:],p)
    def geometry(self,t):
        bones=self.pose(t)@self.inv
        inv=np.linalg.inv(bones[:,:3,:3]).transpose(0,2,1)
        chunks=[]
        for p,n,j,i,c,m,e in self.sub:
            w=np.einsum('ijk,ik->ij',bones[j,:3,:3],p)+bones[j,:3,3]
            ns=norm(np.einsum('ijk,ik->ij',inv[j],n))
            chunks.append(np.c_[w,ns,c,np.tile([m,e],(len(c),1))][i])
        return np.vstack(chunks)
class Player(Stage):
    def assets(self,c,num):
        self.obj=Model(num)
        self.shop=Foundry(c,'')
    def draw(self,t,angle=0):
        focus=V([0.,.159,-.024])
        eye,vp=look(focus+.94*V([sin(angle),.025,cos(angle)]),focus,1.58)
        self.ms.use();self.ms.clear()
        self.c.enable_only(gl.DEPTH_TEST)
        self.shop.begin(t,eye,vp,focus,0.)
        self.shop.stream.dynamic(self.obj.geometry(t))
        self.shop.end()
        return self.resolve(t,eye,vp,1.038)
def run():
    results=[]
    panel=Image.new('RGB',(3*480,12*175))
    for j in range(12):
        vid=Player(324,4,j+1)
        src=Set(j+1);obj=vid.obj
        track=[]
        for k,t in enumerate(obj.t):
            data=obj.pose(t)
            ref=src.pose(min(4.04,t))
            ref[:,:3,3]*=.001
            error=np.max(abs(data-src.base@ref))
            track.append(float(error))
        assert max(track)<.0005,(j,max(track))
        for i,t in enumerate([.73,1.51,2.47]):
            frame=vid.still(t,[.0,.08,-.492][i])
            panel.paste(frame.crop((48,78,528,253)),(480*i,175*j))
        assert vid.c.error=='GL_NO_ERROR'
        vid.c.release()
        results.append(dict(n=j+1,triangles=obj.tris,keys=len(track),maximum_matrix_delta=max(track),sha256=obj.digest))
        print(j+1,obj.tris,max(track),flush=True)
    panel.save(PACK/'poses.jpg',quality=96)
    panel.resize((864,1260),Image.Resampling.LANCZOS).save(PACK/'review.jpg',quality=95)
    sc=Player(1080,4,1)
    with writer(PACK/'rotation.mp4',sc.size) as push:
        for k in range(360):
            if k<151:t=k/60.;a=.145*sin(t*3.)
            elif k<=270:t=2.5;a=.145*sin(t*3.)+tau*smooth((k-150)/120.)
            else:t=2.5+(k-270)*1.54/89.;a=.145*sin(t*3.)
            push(sc.draw(t,a))
    assert sc.c.error=='GL_NO_ERROR'
    sc.c.release()
    movie=read_file('Gold/Models/rotation.mp4',360,False)[0]
    (PACK/'qa.json').write_text(json.dumps(dict(models=results,movie=movie),indent=2))
if __name__=='__main__':run()
