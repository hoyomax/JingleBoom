"""Prop look-dev pass 2: solid candy clearance, painted eye atlas and corrective lid arcs."""
from throw_probe import *
from contact import intersects
from math import pi
import math
work=OUT/'v2'
work.mkdir(exist_ok=True)
def norm(a):return a/np.maximum(1e-12,np.linalg.norm(a,axis=-1,keepdims=True))
def smooth(x):
    t=np.clip(x,0.,1.)
    return t*t*(3-2*t)
class Scene:
    def __init__(self,k):
        self.key=k
        self.path=orig/(k+'.glb')
        self.g,b=read(self.path)
        self.chunks=[b[q.get('byteOffset',0):q.get('byteOffset',0)+q['byteLength']] for q in self.g['bufferViews']]
        self.r=read_glb(self.path)[1]
    def view(self,data,target=None):
        i=len(self.chunks)
        self.chunks.append(data)
        obj={'buffer':0}
        if target:obj['target']=target
        self.g['bufferViews'].append(obj)
        return i
    def acc(self,x,index=False,anim=False):
        a=np.asarray(x,dtype='<u2' if index else '<f4')
        assert np.isfinite(a).all()
        v=self.view(a.tobytes(),None if anim else (34963 if index else 34962))
        a=a.reshape(len(a),-1)
        self.g['accessors'].append(dict(bufferView=v,componentType=5123 if index else 5126,count=len(a),type=['','SCALAR','VEC2','VEC3','VEC4'][a.shape[1]],min=a.min(0).tolist(),max=a.max(0).tolist()))
        return len(self.g['accessors'])-1
    def tex(self,x,name):
        i=len(self.g['images'])
        self.g['images'].append(dict(name=name,bufferView=self.view(png(x)),mimeType='image/png'))
        self.g['textures'].append(dict(source=i))
        return {'index':len(self.g['textures'])-1}
    def replace(self,t,x):
        view=self.g['images'][self.g['textures'][t['index']]['source']]['bufferView']
        self.chunks[view]=png(x)
    def mat(self,name,tex,rough):
        i=len(self.g['materials'])
        self.g['materials'].append(dict(name=name,pbrMetallicRoughness=dict(baseColorTexture=self.tex(tex,name),metallicFactor=0,roughnessFactor=rough)))
        return i
    def save(self):
        self.g['extensionsUsed']=sorted({e for m in self.g['materials'] for e in m.get('extensions',{})})
        dump(work/(self.key+'.glb'),self.g,self.chunks)
def grid(w,h):
    j=np.arange(w*h).reshape(h,w)[:-1,:-1].ravel()
    return np.stack([j,j+1,j+w,j+1,j+1+w,j+w],1).reshape(-1,3)
def eye_map():
    y,x=np.mgrid[0:512,0:512]
    x=(x-255.5)/254;y=(255.5-y)/254
    r=np.hypot(x,y);a=np.arctan2(y,x)
    iris=r/.427
    line=3*np.sin(49*a+iris*8)+4*np.cos(85*a-iris*3)+3*np.sin(a*109)
    sclera=np.array([255,250,240])-smooth((r-.54)/.46)[...,None]*[37,69,63]
    ring=np.maximum(0,1-((iris-.755)/.256)**2)
    colors=np.array([14,35,52])+(ring*(.85-.36*np.sin(a)+line*.021))[...,None]*[53,114,131]
    colors=colors*smooth((iris-.55)/.1)[...,None]+(1-smooth((iris-.55)/.1))[...,None]*[8,14,29]
    out=sclera+(colors-sclera)*smooth((1.02-iris)/.024)[...,None]
    for u,v,s,col in [(-.135,.158,.091,[255,255,255]),(.089,.077,.038,[225,249,255]),(.155,-.233,.024,[193,236,254])]:
        out+=(np.array(col)-out)*smooth((s-np.hypot(x-u,y-v))/.011)[...,None]
    return out
def lid_map():
    y,x=np.mgrid[0:256,0:512]; y=y/255
    coffee=np.random.default_rng(198).normal(size=y.shape)
    cocoa=blur(coffee*28+128,1.3)-128
    v=np.array([203,127,72])+((coffee*4.2+cocoa*1.1)*smooth((y-.09)/.15))[...,None]
    v+=(np.array([206,102,76])-v)*smooth((.35-y)/.24)[...,None]
    v+=(np.array([92,34,23])-v)*smooth((.127-y)/.065)[...,None]
    v+=(np.array([48,18,24])-v)*smooth((.045-y)/.018)[...,None]
    return v
def face_mesh(L,blink=0.,lid=False):
    center,radii,tilt,sight,start,stop,close=L
    m=[]
    def addgrid(angles,arc,radius,tex,reverse=False):
        x=np.sin(angles);y=np.cos(angles)*np.sin(arc);z=np.cos(angles)*np.cos(arc)
        u=np.stack([x,y,z],-1)
        v=u*(np.array(radii)*np.asarray(radius)[...,None])
        n=norm(u/np.array(radii))
        R=np.array([[np.cos(tilt),-np.sin(tilt),0],[np.sin(tilt),np.cos(tilt),0],[0,0,1]])
        f=grid(*x.shape[::-1])
        if reverse:f=f[:,::-1]
        m.append(((v@R.T+center).reshape(-1,3)*.001,(n@R.T).reshape(-1,3),tex(x,y).reshape(-1,2),f))
    if not lid:
        # Front globe continues past the equator into the cookie, hidden by the lid returns.
        av,ah=np.meshgrid(np.linspace(-1.569,1.569,35),np.linspace(-2.18,2.18,36))
        def eyeball(x,y):
            return np.stack([.5+(x-sight[0])*.492,.5-(y-sight[1])*.492],-1).clip(.002,.998)
        addgrid(av,ah,1.,eyeball)
    else:
        for top in (True,False):
            s=1 if top else -1
            v=np.array([0,.021,.055,.117,.18,.262,.36,.472,.594,.7,.815,.907,1.])
            av,u=np.meshgrid(np.linspace(-1.569,1.569,35),v)
            a0=(start if top else stop)
            # Roll the rim around the globe. Three in-betweens keep the lid above the cornea.
            z=(1-blink)*(a0-.08*np.cos(av)*s)+blink*(close-.075*np.cos(av)-s*.03)
            arc=z*(1-u)+s*u*2.10
            radius=1.058+.018*np.exp(-((u-.043)/.04)**2)
            if top:radius+=.012
            def covering(x,y):return np.stack([av/pi+.5,.004+.99*u],-1)
            addgrid(av,arc,radius,covering,not top)
    return merge(m)
def merge(objs):
    start=0;ix=[]
    for v,n,uv,f in objs:ix.append(f+start);start+=len(v)
    return tuple(np.vstack([obj[j] for obj in objs]) for j in range(3))+(np.vstack(ix),)
eyes=[((-28.4,124.8,53.6),(15.2,13.95,10.7),.109,(.07,-.293),.0,-.805,-.31),
      ((41.3,120.9,53.7),(20.75,21.33,18.95),-.08,(-.10,.004),1.24,-1.16,-.18)]
def build_cookie():
    S=Scene('cookie');g=S.g
    v,f,uv,n=geometry(S.path,1)
    # Countersink the imported, baked eyes. The brow and the pained cheek keep their silhouette.
    for center,radii,tilt,*_ in eyes:
        dx,dy=(v[:,:2]-center[:2]).T
        r=np.hypot((dx*np.cos(tilt)+dy*np.sin(tilt))/radii[0],(dy*np.cos(tilt)-dx*np.sin(tilt))/radii[1])
        a=smooth((1.08-r)/.24)*smooth((v[:,2]-40)/11)
        v[:,2]-=a*np.maximum(v[:,2]-center[2]+1,0)
    # Retire two small dark remnants of the old baked eyes, under the inner canthi.
    prim=g['meshes'][1]['primitives'][0]
    from glacial import bake
    patch=np.zeros(len(v))
    region=np.zeros(len(v),bool)
    for x,y,rx,ry,d in [(-14.7,116.1,6.7,4.3,54.6),(24.9,103.8,6.7,6.7,57.5)]:
        dist=np.hypot((v[:,0]-x)/rx,(v[:,1]-y)/ry)
        m=smooth((1.45-dist)/.69)*smooth((v[:,2]-43)/8)
        # Preserve seam positions. Move the baked tear highlights into the surrounding biscuit tones.
        patch=np.maximum(m,patch)
        region|=(dist<2.4)&(v[:,2]>45)
    triangles=f[np.any(region[f],axis=1)]
    data=bake(v,triangles,uv,n,1024)
    X,Y,Z=data[:,:,:3].transpose(2,0,1)
    m=np.maximum(smooth((1.16-np.hypot((X+14.9)/6.7,(Y-116.2)/4.6))/.52),smooth((1.18-np.hypot((X-25)/6.3,(Y-103.8)/6.4))/.59))
    m=(m*smooth((Z-45)/6))[:,:,None]
    idx=g['materials'][1]['pbrMetallicRoughness']['baseColorTexture']
    def readmap(k):
        q=g['images'][g['textures'][k['index']]['source']]
        return np.asarray(Image.open(io.BytesIO(S.chunks[q['bufferView']])).convert('RGB'),dtype='f')
    tone=readmap(idx)
    rng=np.random.default_rng(1235)
    grain=rng.normal(size=Z.shape)
    fixed=np.array([176,95,47])+(grain*8+(blur(grain*30+128,1.2)-128)*2)[:,:,None]
    S.replace(idx,tone+(fixed-tone)*m)
    nm=g['materials'][1]['normalTexture']
    tex=readmap(nm)
    S.replace(nm,tex+([128,128,255]-tex)*m*.85)
    # Smooth the residual tear-shaped lumps without splitting the UV seams.
    pts,first,inv=np.unique(v,axis=0,return_index=True,return_inverse=True)
    inv=inv.reshape(-1)
    a1=inv[f].ravel();a2=np.roll(inv[f],1,axis=1).ravel()
    count=np.maximum(1,np.bincount(a1,minlength=len(pts)))[:,None]
    weights=patch[first,None]
    for _ in range(6):
        tot=np.zeros_like(pts)
        np.add.at(tot,a1,pts[a2])
        pts+=.55*weights*(tot/count-pts)
    v=pts[inv]
    a1,a2,a3=np.moveaxis(v[f],1,0)
    q=np.cross(a2-a1,a3-a1)
    accum=np.zeros_like(pts)
    for j in range(3):np.add.at(accum,inv[f[:,j]],q)
    ns=norm(accum[inv])
    weights=patch[:,None]*(np.linalg.norm(ns,axis=1)>.9)[:,None]
    prim['attributes']['NORMAL']=S.acc(norm(n*(1-weights)+ns*weights))
    a=prim['attributes']
    a['POSITION']=S.acc(v*.001)
    # Candy is seated in the right tooth gap, in front of the tongue, with positive skin clearance.
    w,t,*_=geometry(S.path,0)
    old=g['nodes'][0];old_hit=intersects(np.vstack([v,w@rot(old['rotation']).T+np.array(old['translation'])*1000]),f,t.astype(int)+len(v))
    q=norm(np.array([-.054,.104,.126,1]))
    best=None
    center=np.array([8.7,65.3,56.8])
    for y in np.arange(64.4,66.9,.125):
        c=np.array([8.7,y,56.8])
        lo,hi=.3,.51
        for j in range(10):
            s=(lo+hi)*.5
            if intersects(np.vstack([v,(w*[s,s,.48])@rot(q).T+c]),f,t.astype(int)+len(v)):hi=s
            else:lo=s
        if best is None or best[0]<lo:best=lo,c
    size,center=best
    scale=np.array([size*.978,size*.978,.456])
    adjusted=(w*scale)@rot(q).T
    for test in [1,1.015]:
        assert not intersects(np.vstack([v,adjusted*test+center]),f,t.astype(int)+len(v))
    print('candy',old_hit,center,scale)
    old.update(translation=(center*.001).tolist(),scale=scale.tolist(),rotation=q.tolist())
    candy=g['materials'][0];p=candy['pbrMetallicRoughness']
    key=p['baseColorTexture']
    im=g['images'][g['textures'][key['index']]['source']]
    x=np.array(Image.open(io.BytesIO(S.chunks[im['bufferView']])).convert('RGB'),dtype=float)
    red=smooth((x[:,:,0]-x[:,:,1]-16)/114)
    S.replace(key,np.array([255,252,242])+red[:,:,None]*[0,-226,-190])
    p['roughnessFactor']=.64
    candy['emissiveTexture']=key.copy()
    candy['emissiveFactor']=[.265,.228,.204]
    candy['extensions']['KHR_materials_clearcoat'].update(clearcoatFactor=1.,clearcoatRoughnessFactor=.066)
    def part(data,mat):
        p,n,u,f=data
        return dict(attributes=dict(POSITION=S.acc(p),NORMAL=S.acc(n),TEXCOORD_0=S.acc(u)),indices=S.acc(f.ravel(),True),material=mat)
    eye=S.mat('MAT_IcingEyes',eye_map(),.27)
    g['materials'][eye]['extensions']={'KHR_materials_clearcoat':dict(clearcoatFactor=.36,clearcoatRoughnessFactor=.16)}
    g['meshes'][1]['primitives'].append(part(merge([face_mesh(x) for x in eyes]),eye))
    lids=S.mat('MAT_ToastedLids',lid_map(),.65)
    base=merge([face_mesh(x,0,True) for x in eyes])
    pr=part(base,lids);pr['targets']=[]
    for t in [1.,.25,.5,.75]:
        pose=merge([face_mesh(x,t,True) for x in eyes])
        pr['targets'].append(dict(POSITION=S.acc(pose[0]-base[0]),NORMAL=S.acc(pose[1]-base[1])))
    g['meshes'].append(dict(name='GingerBlink',weights=[0.]*4,primitives=[pr],extras=dict(targetNames=['Blink','Lid25','Lid50','Lid75'])))
    g['nodes'][1]['children'].append(2)
    g['nodes'].append(dict(name='GingerBlink',mesh=2))
    ts=[0.];wt=[[0.]*4]
    for start in [.85,2.83,3.18]:
        for offset,step in zip([0,.027,.049,.07,.095,.125,.163,.199,.242,.287],[0,1,2,3,4,4,3,2,1,0]):
            ts.append(start+offset);wt.append([float(step==j) for j in [4,1,2,3]])
    ts.append(5.);wt.append([0.]*4)
    g['animations']=[dict(name='Blink',extras={'loop':True},channels=[dict(sampler=0,target=dict(node=2,path='weights'))],
        samplers=[dict(input=S.acc(ts,anim=True),output=S.acc(np.ravel(wt),anim=True),interpolation='LINEAR')])]
    S.save()
    (work/'cookie_qa.json').write_text(json.dumps(dict(previous_collision=old_hit,new_collision=False,clearance_scale_test=1.015,position_mm=center.tolist(),scale=scale.tolist(),timeline=ts,keys=wt),indent=2))
if __name__=='__main__':build_cookie()
