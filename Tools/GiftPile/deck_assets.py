"""Generate a portable demonstrator using the staged glTF assets and a replaceable gift tube mock."""
from alive import *
from cast import Model,hand
import base64,io
from PIL import Image
from collections import defaultdict
DIR=OUT/'LeftDeck';DIR.mkdir(exist_ok=True)
def b64(v):return base64.b64encode(v).decode()
models={};images=[]
def load(path,key):
    g,r,_=read_glb(path)
    raw=path.read_bytes();b=28+struct.unpack_from('<I',raw,12)[0]
    parts=[]
    for p in g['meshes'][0]['primitives']:
        mat=g['materials'][p['material']]
        attr=p['attributes']
        pbr=mat['pbrMetallicRoughness']
        col=pbr.get('baseColorFactor',[1]*4)
        a=np.hstack([r(attr[x]) for x in ('POSITION','NORMAL','TEXCOORD_0')]+[np.tile(np.power(col[:3],1/2.2),(len(r(attr['POSITION'])),1))])
        uv=-1
        if 'baseColorTexture' in pbr:
            target=g['textures'][pbr['baseColorTexture']['index']]['source'];view=g['bufferViews'][g['images'][target]['bufferView']]
            off=b+view.get('byteOffset',0)
            transparent=mat.get('alphaMode') in ['MASK','BLEND']
            im=Image.open(io.BytesIO(raw[off:off+view['byteLength']])).convert('RGBA' if transparent else 'RGB')
            im.thumbnail((768,768))
            buf=io.BytesIO();im.save(buf,'PNG') if transparent else im.save(buf,'JPEG',quality=91,subsampling=0)
            uv=len(images);images.append(b64(buf.getvalue()))
        shapes=[b64(r(t['POSITION']).astype('<f4').tobytes()) for t in p.get('targets',[])]
        parts.append(dict(v=b64(a.astype('<f4').tobytes()),f=b64(r(p['indices']).astype('<u2').tobytes()),tex=uv,shapes=shapes,alpha=col[3],blend=mat.get('alphaMode')=='BLEND'))
    models[key]=sorted(parts,key=lambda p:p['blend'])
def add(key,arr):
    v,f=arr.buffers() if hasattr(arr,'buffers') else arr
    full=np.hstack([v[:,:6],np.zeros((len(v),2)),v[:,6:]])
    assert len(v)<65535
    models[key]=[dict(v=b64(full.astype('<f4').tobytes()),f=b64(f.astype('<u2').tobytes()),tex=-1,shapes=[],alpha=1)]
red='c72135';verm='ed383d';cream='fff3d1';gold='efb451';dark='532532';base='193244';green='147a5f';emerald='20ad87';brass='b27032'
def profile(m,seq,color,steps=64,arc=(0,np.pi*2)):
    pts=np.array(seq)
    a=np.linspace(*arc,steps)[None,:]
    r,z=pts[:,0,None],pts[:,1,None]
    P=np.stack([r*np.cos(a),r*np.sin(a),z+0*a],axis=-1)
    n=np.cross(np.gradient(P,axis=1),np.gradient(P,axis=0))
    n=n/np.maximum(1e-8,np.linalg.norm(n,axis=-1,keepdims=True))
    m.add(P,n,color)
def band(m,r,z,w,col):
    profile(m,[(r-6,z-w*.5),(r-1,z-w*.5),(r+1,z+2-w*.5),(r+1,z-2+w*.5),(r-1,z+w*.5),(r-6,z+w*.5)],col)
def torus(m,R,r,c,axis=1,off=(0,0,0),N=96):
    a=np.linspace(0,np.pi*2,N)[:,None];b=np.linspace(0,2*np.pi,10)[None,:]
    U=np.stack([np.sin(a)*np.cos(b),0*a+np.sin(b),np.cos(a)*np.cos(b)],2)
    X=U*r+np.stack([np.sin(a),0*a,np.cos(a)],2)*R
    if axis==2:X=X[:,:,[0,2,1]];U=U[:,:,[0,2,1]]
    m.add(X+np.array(off),U,c)
def rings():
    for name,r,col in [('rail',1.8,'b3fff3'),('halo',5,'71e9ef'),('mist',11,'64dfec')]:
        s=Model();torus(s,250,r,col);add(name,s)
    s=Model();s.ball([0,0,0],[1,1,1],cream,0,9,10);add('dot',s)
    # Right glove, open five fingers aimed downrange. Palm plane XY, wrist at origin.
    s=Model();color='f5e8d2'
    s.ball([0,47,0],[46,56,23],color,0,20,30)
    for x,y,h,lean,r in [(-30,77,77,-21,11),(-10,83,84,-6,11),(11,80,77,12,10),(30,68,65,24,9)]:
        s.rope([[x,y,-2],[x+lean*.45,y+h*.46,1],[x+lean*.8,y+h*.79,-1],[x+lean,y+h,-6]],[r+2,r,r*.94,r*.8],color,16)
        s.ball([x+lean,y+h,-6],[r*.83]*3,color,0,10,14)
    s.rope([[-23,32,0],[-50,41,-6],[-69,59,-13],[-80,74,-18]],[19,15,12,10],color,18)
    s.ball([-80,74,-18],[10]*3,color,0,10,14)
    s.rope([[0,0,0],[8,-54,20],[39,-149,67],[95,-260,181]],[29,35,47,57],red,32)
    s.rope([[0,12,0],[3,-10,5],[5,-20,9]],[35,38,35],color,32)
    s.rope([[7,-28,12],[7,-36,15]],[36,36],gold,32,False)
    add('reach',s)
    s=Model();s.ball([0,0,0],[500,1,500],'000000',0,8,42);add('shadow',s)
    for key,gap in [('mitten',16),('open',75)]:
        v,f=hand(gap);v[:,[0,3]]*=-1;add(key,(v,f))
def pack():
    rings()
    for i in range(18):load(ASSET/f'mini/{i}.glb',str(i))
    for key in ['body','tray']:load(APP/(key+'.glb'),key)
    load(ASSET/'lid.glb','lid')
    q=json.loads((ASSET/'pile.json').read_text())
    q.update(landing=json.loads((DIR/'landing.json').read_text()),parcel=json.loads((DIR/'parcel.json').read_text()))
    q.update(body=B.tolist(),lid=L.tolist(),size=[float(np.ptp(v,axis=0).max()) for v in V])
    (DIR/'track.json').write_text(json.dumps(q,separators=(',',':')))
    (DIR/'geometry.json').write_text(json.dumps(dict(models=models,images=images),separators=(',',':')))
if __name__=='__main__':pack()

