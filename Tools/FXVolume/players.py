"""Textured GLB, facial morphs, hat secondary motion, studio lighting and an original recipient."""
from stage import *
import io,json
import shaders
ASSET=Path(__file__).resolve().parent/'input'
from PIL import Image

class Shape:
    def __init__(self,studio,buffers,ma=None,tex=None):
        self.st=studio
        a,idx=buffers
        if a.shape[1]==9:a=np.c_[a,np.zeros((len(a),2))]
        self.data=a.astype('f')
        c=studio.c
        self.buf=c.buffer(self.data)
        ib=c.buffer(idx.astype('u4'))
        self.va=c.vertex_array(studio.pg,[(self.buf,'3f 3f 3f 2f','p','n','colour','uv')],ib)
        self.dp=c.vertex_array(studio.depth,[(self.buf,'3f 32x','p')],ib)
        self.obj=mat()
        ma=ma or {}
        pb=ma.get('pbrMetallicRoughness',{})
        maps=[pb.get('baseColorTexture'),pb.get('metallicRoughnessTexture'),ma.get('normalTexture'),ma.get('emissiveTexture')]
        self.tex={j:tex(v['index']) for j,v in enumerate(maps) if v}
        power=ma.get('extensions',{}).get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1.)
        self.params=dict(factor=tuple(pb.get('baseColorFactor',[1.]*4)),roughness=pb.get('roughnessFactor',1. if ma else .67),
          metallic=pb.get('metallicFactor',1. if ma else 0.),cutoff=ma.get('alphaCutoff',0.),
          emission=tuple(power*x for x in ma.get('emissiveFactor',[0.]*3)),maps=sum(1<<j for j in self.tex),
          normalScale=ma.get('normalTexture',{}).get('scale',1.)*.86,glass=float(ma.get('alphaMode')=='BLEND'))
    def draw(self,shadow):
        pg=self.st.depth if shadow else self.st.pg
        matrix(pg['obj'],self.obj)
        if shadow:
            self.dp.render()
        else:
            for j,m in self.tex.items():m.use(j)
            for name,value in self.params.items():pg[name].value=value
            self.va.render()

def actor():
    m=Model()
    # Painted cheeks and a round stylized profile
    skin,rose,ink,hair,red,fur='ffb07e','ec7154','2c1621','482024','ec1f37','fff2ce'
    q=unit(63,96)
    m.ball([0,-65,0],[89,99,93],skin,rings=65,steps=92)
    pos,n,col=m.vertices[0][:,:3]*1000,m.vertices[0][:,3:6],m.vertices[0][:,6:9]
    amount=np.exp(-((abs(pos[:,0])-52)/20)**2-((pos[:,1]+96)/15)**2)*np.clip(pos[:,2]/42,0,1)
    col[:]+=amount[:,None]*[0,-.283,-.16]
    m.ball([0,-87,92],[9,7,8],'fa8760')
    for k in (-1,1):
        m.ball([k*87,-80,3],[14,18,16],skin)
        m.ball([k*91,-80,15],[7,10,5],rose)
        for x,y in [(42,92),(50,88),(55,94),(47,97)]:
            z=93*np.sqrt(1-(x/89)**2-((y-65)/99)**2)
            m.ball([k*x,-y,z],[1.7,1.52,1.5],'b54d37',steps=12,rings=8)
        m.rope([[k*16,-51,90],[k*27,-45,88],[k*39,-43,81],[k*47,-48,77]],[2,3.5,3,1.4],hair)
    # Swept hair, sculpted tapered locks.
    m.ball([0,-47,-15],[94,93,89],hair,rings=38,steps=56)
    for k in (-1,1):
        for j in range(4):
            m.ball([k*(75-j*5),-42-j*11,27-j*20],[18+j*3,39,23],['58221f','431a21'][j%2],k*12)
        m.rope([[k*45,4,33],[k*68,-16,46],[k*78,-45,42],[k*74,-68,39]],[24,20,13,2],'652620')
    for pts,r,colr in [
        ([[24,10,51],[-5,1,72],[-37,-14,71],[-56,-32,55],[-73,-40,43]],[24,26,21,15,2],'702824'),
        ([[15,15,57],[30,-9,77],[50,-20,71],[72,-39,52]],[17,17,14,2],'572020'),
        ([[22,7,67],[5,-9,83],[-18,-22,86],[-39,-30,79]],[15,15,11,1],'61201e'),
        ([[28,7,71],[10,-7,92],[-15,-17,96],[-29,-24,92]],[2,3,2,1],'9c4126')]:
        m.rope(pts,r,colr,26)
    m.rope([[-17,-109,82],[-9,-114,81],[0,-116,80],[10,-113,81],[17,-108,82]],[1.4,2.,2.,2.,1.4],ink)
    face=m.buffers()
    eyes=Model()
    pupils=Model()
    closed=Model()
    for k in [-1,1]:
        eyes.ball([k*34,-69,85],[16,19,8],ink)
        eyes.ball([k*34,-70,86],[15.7,17.3,8.5],'fff5df')
        pupils.ball([k*32,-70,92],[12.2,15,6.8],'472129')
        pupils.ball([k*32,-74,94],[10,10.5,5],'bf6328')
        pupils.ball([k*32,-69,96],[8.4,11,4.7],'200e1e')
        pupils.ball([k*32-4,-63,100],[3.8,4.2,1.8],'ffffff')
        pupils.ball([k*32+4,-74,100],[1.6,1.9,1.1],'ffeadd')
        closed.rope([[k*19,-73,91],[k*28,-67,90],[k*38,-66,85],[k*48,-71,79]],[2.,2.8,3.,1.7],ink)
    coat=Model()
    coat.ball([0,-520,-14],[140,103,88],'033e4a')
    for k in [-1,1]:coat.ball([k*66,-665,-10],[64,180,79],'202b4b')
    for k in [-1,1]:
        coat.ball([k*68,-799,-9],[62,31,74],fur)
        coat.ball([k*68,-844,13],[64,63,93],'692820')
        coat.ball([k*68,-879,18],[67,31,103],'381427')
    coat.ball([0,-363,-10],[156,196,106],'046066',rings=50,steps=64)
    for k in [-1,1]:
        coat.rope([[k*92,-235,-17],[k*143,-283,-12],[k*163,-375,29],[k*172,-454,56]],[45,48,43,36],'08696c',28)
        coat.ball([k*172,-470,60],[38,48,37],red)
        coat.ball([k*172,-438,53],[41,16,38],fur)
        for j in range(6):
            a=(j+.6)*.185
            x=k*142*sin(a)
            y=-295-3*cos(2*a)
            z=99*cos(a)-9
            coat.rope([[x-8,y-1,z+k*4],[x,y+10,z+1],[x+8,y-1,z-k*4]],[1.9,2.8,1.9],fur,8)
            coat.ball([x,y-9,z+4],[2.5]*3,'ffbf56',steps=10,rings=8)
    for j in range(4):
        coat.ball([0,-267-46*j,92-((j-2)*2)**2],[7,7,6],'ffb238')
    for y,c,r,angle in [(-211,'970927',27,4),(-197,red,26,6),(-182,'b70d2e',26,4),(-173,'ff2d36',23,-6)]:
        coat.ball([0,y,-4],[105,r,96],c,angle,25,72)
    coat.rope([[53,-194,62],[77,-204,72],[95,-238,73],[98,-280,83],[87,-319,87]],[30,30,25,25,23],red,32)
    for j in range(2):
        coat.ball([89+j*4,-316+j*10,87],[25,3,26],fur,17)
    for j in range(6):
        coat.rope([[68+7*j,-321,100],[61+7*j,-344+2*j,108]],3.1,red)
    return [face,eyes.buffers(),pupils.buffers(),closed.buffers(),coat.buffers()]

class Scene:
    def __init__(self,c,s,lighting_only=False):
        self.s=s
        self.c=c
        # PBR preview shader in the same project, with extra lighting driven by FX.
        fs=shaders.FRAG.replace('uniform vec3 eye','uniform vec3 magic; uniform vec3 eye').replace(
          'float v0=', '''L+=magic*(.08+al)*(.15+pow(1.-max(0.,dot(n,v)),2.)*1.65)*max(.1,dot(n,normalize(vec3(-.7,.4,-.4)))+.4);
            L+=vec3(.72,.9,1.5)*pow(max(0.,dot(n,normalize(vec3(.74,.24,-.62)))),3.4)*(.36+al);
            L*=1.07; float v0=''').replace('(.82+.18*(1.-exp(-4.*(v0-.82))))','(.82+.41*(1.-exp(-2.4*(v0-.82))))')
        self.pg=c.program(vertex_shader=shaders.VERT,fragment_shader=fs)
        self.depth=c.program(vertex_shader=shaders.DEPTH,fragment_shader='#version 330\nvoid main(){}')
        self.shadow_tex=c.depth_texture((3072,3072))
        self.shadow_tex.repeat_x=self.shadow_tex.repeat_y=False
        self.shadow=c.framebuffer(depth_attachment=self.shadow_tex)
        self.key=normalize(V([-.55,.73,.64]))
        w=self.key
        u=normalize(np.cross([0,1,0],w))
        light=mat()
        light[:3,:3]=[u,np.cross(w,u),w]
        light=np.diag([.92,.92,-.61,1])@light@mat(p=(-.22,-.015,-.33))
        self.pg['source'].value=tuple(w)
        matrix(self.depth['vp'],light)
        matrix(self.pg['lightvp'],light)
        for j,k in enumerate(['albedo','orm','normalMap','glowMap','depth']):self.pg[k].value=j
        if lighting_only:return
        self.people=[Shape(self,b) for b in actor()]
        if s==1:
            # A continuous drift wraps the felt lip. Millimetres in hat space.
            # Overlap the crown and the snowman at all azimuths; leave the icicles.
            drift=Model()
            r,y=np.array([(0,158),(82,158),(103,162),(109,168),(113,171),
                (116,173),(116.8,176),(115,179),(110,182),(101,187.5),(89,191),(68,192),(0,192)]).T
            a=np.arange(144)[None,:]*2*pi/144
            w=(r/117)[:,None]**3
            radius=r[:,None]+w*(1.3*np.sin(11*a+.4)+.87*np.cos(17*a-.72))
            levels=y[:,None]+w*(1.23*np.sin(8*a)+1.04*np.cos(14*a)+.64*np.sin(23*a))
            xyz=np.stack([radius*np.cos(a),levels,radius*np.sin(a)],axis=-1)
            normals=normalize(np.cross(np.gradient(xyz,axis=0),np.roll(xyz,-1,1)-np.roll(xyz,1,1)))
            normals[0]=[0,-1,0];normals[-1]=[0,1,0]
            drift.add(xyz,normals,'d6edff')
            self.drift=Shape(self,drift.buffers())
        h=self.hat=Hat(s+1,ASSET/f'hat_{s+1}.glb')
        g,r,_=read_glb(h.path)
        self.data=json.loads((ASSET/'catalogue.json').read_text(encoding='utf8'))
        self.baubles=[]
        self.lights=[]
        if not s:
            self.lights=self.data['tree']['lights']
            for k,b in enumerate(self.data['tree']['balls']):
                d,rd,_=read_glb(ASSET/b['asset'])
                for pr in d['meshes'][0]['primitives']:
                    a=pr['attributes']
                    geo=np.c_[rd(a['POSITION']),rd(a['NORMAL']),np.ones_like(rd(a['POSITION']))]
                    self.baubles.append((k,Shape(self,(geo,rd(pr['indices'])),d['materials'][pr['material']]),b['xyz']))
        buf=h.path.read_bytes()
        data=buf[28+int.from_bytes(buf[12:16],'little'):]
        @lru_cache(None)
        def tex(j):
            view=g['bufferViews'][g['images'][g['textures'][j]['source']]['bufferView']]
            a=view.get('byteOffset',0)
            im=Image.open(io.BytesIO(data[a:a+view['byteLength']])).convert('RGBA')
            tx=c.texture(im.size,4,im.tobytes());tx.build_mipmaps();tx.anisotropy=8.
            return tx
        self.parts=[]
        self.targets=[]
        a=0
        ns=[]
        for pr in g['meshes'][0]['primitives']:
            at=pr['attributes']
            n=r(at['NORMAL']);ns.append(n)
            uv=r(at['TEXCOORD_0']) if 'TEXCOORD_0' in at else np.zeros((len(n),2))
            geo=np.c_[r(at['POSITION']),n,np.ones_like(n),uv]
            for k,tgt in enumerate(pr.get('targets',[])):
                if 'POSITION' not in tgt:continue
                dp=r(tgt['POSITION']);dn=r(tgt['NORMAL']) if 'NORMAL' in tgt else 0*dp
                ids=np.flatnonzero(np.any(dp,1)|np.any(dn,1))
                if len(ids):self.targets.append((k,a+ids,dp[ids],dn[ids]))
            self.parts.append((Shape(self,(geo,r(pr['indices'])),g['materials'][pr['material']],tex),slice(a,a+len(n))))
            a+=len(n)
        self.N=np.vstack(ns)
        self.weights=h.w.astype('f')
    def draw(self,t,target,eye,vp,H):
        root,hd=body(t)
        s=self.s
        self.H=H
        dt=max(t-hit,0)
        spring=sin(21*dt)*exp(-4.3*dt)
        flight=bell(t,1.83,.24)
        sway=.36*spring+.15*flight+.068*sin(5.8*t)+.05*sin(10*t)
        if s==1:sway=.22*spring+bell(t,3.52,.46)*sin(39*t)*.118+.05*sin(4*t)
        skin=[mat() for i in range(12)]
        for k in range(5,12):
            if (s==1 and k<8) or s in (4,5,7,9,11):continue
            skin[k]=skin[self.hat.parent[k]]@mat(.032*spring,0,sway*(.09 if k<8 else .23),pivot=self.hat.pivot[k])
        palette=(self.weights@V(skin,dtype='f')[:,:3,:].reshape(12,12)).reshape(-1,3,4)
        p=self.hat.pos.copy()
        n=self.N.copy()
        gaze=.74*bell(t,1.3,.7)-.63*bell(t,4.7,.38)
        for k,ids,dp,dn in self.targets:
            w=self.hat.morph[k][1][round(t*90)%360] if k<len(self.hat.morph)-4 else [max(-gaze,0),max(gaze,0),0,.76*bell(t,3.24,.36)][k-len(self.hat.morph)]
            p[ids]+=w*dp;n[ids]+=w*dn
        p=np.einsum('ijk,ik->ij',palette[:,:,:3],p)+palette[:,:,3]
        n=np.einsum('ijk,ik->ij',palette[:,:,:3],n)
        items=[]
        if s==1:
            self.drift.obj=H
            items.append(self.drift)
        for geo,sl in self.parts:
            geo.data[:,:3]=p[sl];geo.data[:,3:6]=n[sl]
            geo.buf.write(geo.data);geo.obj=H;items.append(geo)
        for j,ball,anchor in self.baubles:
            a=[.83,.615,1.086][j];x=[.469,-.559,-.961][j];z=[.883,.829,.276][j]
            b=.19*sin(9*t+j)+.34*spring+.18*flight
            ball.obj=H@mat(x*b-z*a,0,z*b+x*a,p=anchor)
            items.append(ball)
        face,eyes,pupils,shut,coat=self.people
        coat.obj=root;face.obj=shut.obj=hd
        items.extend([face,coat])
        blink=max(bell(t,a,w) for a,w in [(.85,.062),(2.88,.158),(4.32,.074),(5.72,.295),(7.18,.075)])
        if blink>.69:items.append(shut)
        else:
            eyes.obj=hd@mat(scale=[1,1-blink,1],pivot=V([0,-.07,0]))
            pupils.obj=eyes.obj@mat(p=(-.003*(1-smooth(t,1.9,2.35)),.004*bell(t,2.21,.57)+.002*bell(t,4.5,.8),0))
            items.extend([eyes,pupils])
        self.c.enable_only(gl.DEPTH_TEST)
        self.shadow.use();self.shadow.clear()
        for o in items:o.draw(True)
        target.use();target.clear()
        self.shadow_tex.use(4)
        matrix(self.pg['vp'],vp);self.pg['eye'].value=tuple(eye)
        m=.7*bell(t,1.45,.25)+.42*flight+2.9*bell(t,2.866,.15)+.22
        self.pg['magic'].value=tuple(m*self.bounce)
        for o in items:
            if not o.params['glass']:o.draw(False)
        self.c.enable(gl.BLEND)
        self.c.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA
        for o in items:
            if o.params['glass']:o.draw(False)
        self.c.disable(gl.BLEND)
        self.c.disable(gl.DEPTH_TEST)
