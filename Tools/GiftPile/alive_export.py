"""Create a standalone animated GLB and matching separate runtime mesh and weight tracks."""
from puff import *
from copy import deepcopy
d=np.load(AL/'take.npz')
T=d['frames'].round(8);W=d['weights'].round(7);Y=d['trayY'].round(8)
BW=np.load(AL/'bow.npz')['weights'].round(7)
rest=json.loads((APP/'pile.json').read_text())
assert np.allclose(T[42],np.array(rest['frames'])[42],atol=1.e-6)
assert np.max(np.abs(W[42:]))==0.
# Exactly preserve the opening/exit handoff.
T[42:]=np.array(rest['frames'])[42:]
Y[42:]=np.array(rest['trayY'])[42:]
for n,m in enumerate(M):
    glb_shapes(APP/f'mini/{n}.glb',ASSET/f'mini/{n}.glb',m,['Squeeze','Rebound','ArcLeft','ArcRight','TwistLeft','TwistRight'])
doc=dict(fps=30,trayY=Y.tolist(),frames=T.tolist(),morph=W[:43].reshape(43,-1).tolist(),ribbon=BW.tolist())
np.savez(AL/'export.npz',frames=T,weights=W,trayY=Y)
(ASSET/'pile.json').write_text(json.dumps(doc,separators=(',',':')))
def compile_scene():
    g=dict(asset=dict(version='2.0',generator='XmasSpace'),scenes=[dict(nodes=[])],scene=0,buffers=[{}],bufferViews=[],accessors=[],meshes=[],nodes=[],materials=[],images=[],textures=[],samplers=[],extensionsUsed=[],animations=[dict(name='BasketRelease',samplers=[],channels=[])])
    anim=g['animations'][0]
    data=bytearray()
    def array(a):
        a=np.asarray(a,dtype='<f4');assert np.isfinite(a).all()
        g['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=a.nbytes))
        g['accessors'].append(dict(bufferView=len(g['bufferViews'])-1,componentType=5126,count=len(a),type='SCALAR' if a.ndim==1 else 'VEC'+str(a.shape[1]),min=np.atleast_1d(a.min(0)).tolist(),max=np.atleast_1d(a.max(0)).tolist()))
        data.extend(a.tobytes())
        return len(g['accessors'])-1
    times=array(np.arange(96)/30)
    def add(path,tr,q,s,w=None):
        m,_,_=read_glb(path)
        raw=path.read_bytes();raw=raw[28+struct.unpack_from('<I',raw,12)[0]:]
        off={k:len(g[k]) for k in ['bufferViews','accessors','materials','textures','images','samplers']}
        assert len(m['nodes'])==1 and len(m['meshes'])==1
        for name in m.get('extensionsUsed',[]):
            if name not in g['extensionsUsed']:g['extensionsUsed'].append(name)
        for b in m['bufferViews']:b['byteOffset']=b.get('byteOffset',0)+len(data)
        for b in m['accessors']+m.get('images',[]):b['bufferView']+=off['bufferViews']
        for b in m.get('textures',[]):
            b['source']+=off['images']
            if 'sampler' in b:b['sampler']+=off['samplers']
        for ma in m['materials']:
            for group in [ma,ma.get('pbrMetallicRoughness',{})]:
                for name,b in group.items():
                    if name.endswith('Texture'):b['index']+=off['textures']
        for k in off:g[k].extend(m.get(k,[]))
        for piece in m['meshes'][0]['primitives']:
            piece['indices']+=off['accessors'];piece['material']+=off['materials']
            for group in [piece['attributes']]+piece.get('targets',[]):
                for k in group:group[k]+=off['accessors']
        idx=len(g['nodes'])
        g['meshes'].append(m['meshes'][0])
        g['nodes'].append(dict(mesh=idx,name=m['nodes'][0]['name'],translation=tr[0].tolist(),rotation=q[0].tolist(),scale=s[0].tolist()))
        if w is not None:g['nodes'][-1]['weights']=w[0].tolist()
        g['scenes'][0]['nodes'].append(idx)
        data.extend(raw)
        for prop,value in [('translation',tr),('rotation',q),('scale',s),('weights',None if w is None else w.ravel())]:
            if value is None:continue
            anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=idx,path=prop)))
            anim['samplers'].append(dict(input=times,output=array(value),interpolation='LINEAR'))
    R=rot(B[:,3:])
    add(APP/'body.glb',B[:,:3],B[:,3:],np.ones((96,3))*.75)
    LL=np.array([lid_pose(j)[0] for j in range(96)])
    lq=np.array([mix(L,j if j<23 else 23+(j-23)*10/19 if j<42 else j-9)[3:] for j in range(96)])
    lq/=np.linalg.norm(lq,axis=1)[:,None]
    add(ASSET/'lid.glb',LL,lq,np.ones((96,3))*.75,BW)
    add(APP/'tray.glb',B[:,:3]+R[:,:,1]*Y[:,None],B[:,3:],np.ones((96,3)))
    for i in range(18):
        tr=B[:,:3]+np.einsum('ijk,ik->ij',R,T[:,i,:3])
        q=np.array([qmul(v[3:],p[3:7]) for v,p in zip(B,T[:,i])])
        add(ASSET/f'mini/{i}.glb',tr,q,T[:,i,7:],W[:,i])
    g['buffers'][0]['byteLength']=len(data)
    for key in ['samplers','extensionsUsed']:
        if not g[key]:del g[key]
    j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
    f=AL/'BasketRelease.glb'
    f.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(j)+len(data),len(j),b'JSON')+j+struct.pack('<I4s',len(data),b'BIN\x00')+data)
    print(f,len(g['nodes']),len(anim['channels']),f.stat().st_size)
if __name__=='__main__':compile_scene()

