"""Append GLB channels without running an importer or rewriting artwork."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import json
import struct
import hashlib
import numpy as np
from model import ROOT, ASSETS, BONES, Hat, read_glb, affine, rot, N, DT
from spring_v3 import local_tracks, KNOT, tap_test, transforms

DEST=ROOT/'output/HatMotionV3'
ART=ASSETS/'thermo_v3'
ICE=ART/'06_frozen_ice'
TREE=ART/'01_xmas_tree'
KNIT=ASSETS/'knit_v4'/'11_sock'
DEST.mkdir(exist_ok=True)
ZERO='06_frozen_ice.glb'
BOX='08_gift_box.glb'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sock_path():
    ready=KNIT/'ready.json'
    if not ready.exists():
        return None
    info=json.loads(ready.read_text(encoding='utf8'))
    if not info.get('ready',info.get('status')=='ready'):
        return None
    file=KNIT/info.get('glb','11_sock.glb')
    assert file.is_file()
    if info.get('glb_sha256'):
        assert info['glb_sha256']==sha(file)
    return file


class Writer:
    def __init__(self,path):
        self.g,self.read,self.digest=read_glb(path)
        b=path.read_bytes()
        self.blob=bytearray(b[28+int.from_bytes(b[12:16],'little'):])
        self.skin=self.g['skins'][0]
        self.joints=self.skin['joints']
        self.ids={self.g['nodes'][idx]['name']:idx for idx in self.joints}
        self.node=lambda j:self.g['nodes'][self.ids[BONES[j]]]
        assert set(self.ids)==set(BONES) and len(self.ids)==len(self.joints)==12

    def add(self,x,kind=None,where=None):
        x=np.asarray(x)
        if x.dtype not in (np.uint8,np.uint16):
            x=x.astype('<f4')
        if kind is None:
            kind='SCALAR' if x.ndim==1 else 'VEC'+str(x.shape[1])
        if kind=='MAT4':
            x=x.transpose(0,2,1)
        self.blob.extend(b'\x00'*(-len(self.blob)%4))
        index=len(self.g['bufferViews'])
        view=dict(buffer=0,byteOffset=len(self.blob),byteLength=x.nbytes)
        if where is not None:
            view['target']=where
        self.g['bufferViews'].append(view)
        self.blob.extend(x.tobytes())
        dtype={np.dtype(np.uint8):5121,np.dtype(np.uint16):5123,np.dtype(np.float32):5126}[x.dtype]
        acc=dict(bufferView=index,count=len(x),componentType=dtype,type=kind)
        if kind in ('SCALAR','VEC3'):
            y=x.reshape(len(x),-1)
            acc.update(min=y.min(0).tolist(),max=y.max(0).tolist())
        self.g['accessors'].append(acc)
        return len(self.g['accessors'])-1

    def action(self,name,t,tracks):
        timeline=self.add(t)
        anim=dict(name=name,channels=[],samplers=[],extras={'loop':False})
        for j,path,samples in tracks:
            assert len(samples)==len(t)
            anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=self.ids[BONES[j]],path=path)))
            anim['samplers'].append(dict(input=timeline,output=self.add(samples),interpolation='LINEAR'))
        self.g.setdefault('animations',[]).append(anim)

    def save(self,path):
        self.blob.extend(b'\x00'*(-len(self.blob)%4))
        self.g['buffers'][0]['byteLength']=len(self.blob)
        js=json.dumps(self.g,ensure_ascii=False,separators=(',',':')).encode()
        js+=b' '*(-len(js)%4)
        temp=path.with_suffix('.part')
        temp.write_bytes(struct.pack('<4sIII4s',b'glTF',2,len(js)+len(self.blob)+28,len(js),b'JSON')+
                         js+struct.pack('<I4s',len(self.blob),b'BIN\x00')+self.blob)
        g,read,digest=read_glb(temp)
        for anim in g['animations']:
            for s in anim['samplers']:
                assert np.diff(read(s['input'])).min()>0
                assert np.isfinite(read(s['output'])).all()
        temp.replace(path)


def mulquat(a,b):
    a=np.broadcast_to(a,b.shape)
    return np.column_stack([a[:,:3]*b[:,3:]+a[:,3:]*b[:,:3]+np.cross(a[:,:3],b[:,:3]),
                            a[:,3]*b[:,3]-(a[:,:3]*b[:,:3]).sum(1)])


def playback(m,name,times):
    """Read back local GLB tracks independently and rebuild the FK palette."""
    g,read,_=read_glb(m.path)
    skin=g['skins'][0]
    ids={g['nodes'][i]['name']:i for i in skin['joints']}
    a=next(anim for anim in g['animations'] if anim['name']==name)
    channels={}
    for ch in a['channels']:
        sm=a['samplers'][ch['sampler']]
        t=read(sm['input'])
        vals=read(sm['output'])
        if sm.get('interpolation')=='CUBICSPLINE':
            assert len(t)==2 and np.all(vals[[0,2,3,5]]==0)
            u=np.clip((times-t[0])/(t[1]-t[0]),0,1)
            channels[(ch['target']['node'],ch['target']['path'])]=vals[1]+(u*u*(3-2*u))[:,None]*(vals[4]-vals[1])
            continue
        channels[(ch['target']['node'],ch['target']['path'])]=np.stack(
            [np.interp(times,t,v) for v in vals.T],axis=1)
    global_pose=[]
    for j,bone in enumerate(BONES):
        idx=ids[bone]
        nd=g['nodes'][idx]
        q=channels.get((idx,'rotation'),np.broadcast_to(nd.get('rotation',[0,0,0,1]),(len(times),4)))
        tr=channels.get((idx,'translation'),nd.get('translation',[0,0,0]))
        pose=affine(rot(q)*np.array(nd.get('scale',[1,1,1]))[None,None,:],tr)
        if j:
            pose=global_pose[m.parent[j]]@pose
        global_pose.append(pose)
    return m.globals_to_skin(np.stack(global_pose,axis=1))


def gift(path=None):
    m=Hat(8,path)
    w=Writer(m.path)
    # Rest-pose repair on the copy only: seat the rigid knot, move its bind frame
    # and keep the inverse bind matched. The main shell and spring stay untouched.
    slot=int(np.where(m.order==11)[0][0])
    for mesh in w.g['meshes']:
        for p in mesh['primitives']:
            a=p['attributes']
            weights=(w.read(a['WEIGHTS_0'])*(w.read(a['JOINTS_0'])==slot)).sum(1)
            if weights.max()<.5:
                continue
            assert np.all((weights<1.e-5)|(weights>.99999))
            pos=w.read(a['POSITION'])
            pos[weights>.99]+=KNOT
            a['POSITION']=w.add(pos,where=34962)
    shift=np.linalg.inv(m.bind[10,:3,:3])@KNOT
    w.node(11)['translation']=(np.array(w.node(11)['translation'])+shift).tolist()
    inv=w.read(w.skin['inverseBindMatrices'])
    inv[slot,:3,3]-=inv[slot,:3,:3]@KNOT
    w.skin['inverseBindMatrices']=w.add(inv,'MAT4')
    tracks=[]
    sample=tap_test()
    for j,path,values in local_tracks(m,sample):
        nd=w.node(j)
        if path=='rotation':
            values=mulquat(nd.get('rotation',[0,0,0,1]),values)
            values/=np.linalg.norm(values,axis=1,keepdims=True)
        else:
            values=values+nd['translation']
        tracks.append((j,path,np.vstack([values,values[-1]])))
    w.action('SoftSpring',np.arange(N+1)*DT,tracks)
    w.save(DEST/BOX)
    b=Hat(8,DEST/BOX)
    test=playback(b,'SoftSpring',np.arange(N)*DT)
    diff=abs(test-transforms(b,sample)[:,b.order]).max()
    assert diff<3.e-6 and b.blink==m.blink and np.array_equal(b.order,m.order)
    print('08 SoftSpring readback',diff,flush=True)
    return b


if __name__=='__main__':
    gift()
