"""Verify independent artwork builds against the actual Studio V1 GLBs."""
from pathlib import Path
import sys,json,numpy as np,hashlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'EyeStudio'))
from delivery import validate,parse,ROOT,DEST
OUT=ROOT/'finish_v2'
def array(doc,bin,n):
    a=doc['accessors'][n];size={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
    def get(info,total,dtype):
        v=doc['bufferViews'][info['bufferView']]
        return np.frombuffer(bin,dtype=dtype,offset=8+v.get('byteOffset',0)+info.get('byteOffset',0),count=total)
    types={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'};dt=types[a['componentType']]
    val=np.zeros((a['count'],size),dtype=dt)
    if 'bufferView' in a:val[:]=get(a,a['count']*size,dt).reshape((-1,size))
    if 'sparse' in a:
        sp=a['sparse'];indices=sp['indices'];ii=get(indices,sp['count'],types[indices['componentType']])
        val[ii]=get(sp['values'],sp['count']*size,dt).reshape((-1,size))
    return val
def check(file,i):
    m,buf=parse(file)
    def read(k):return array(m,buf,k)
    def blob(im):
        v=m['bufferViews'][im['bufferView']];start=8+v.get('byteOffset',0)
        return hashlib.sha256(buf[start:start+v['byteLength']]).hexdigest()
    refs={z['name']:blob(z) for z in m['images']}
    mesh=m['meshes'][0];skin=m['skins'][0];nodes=m['nodes']
    bones=[(nodes[k]['name'],nodes[k].get('translation'),nodes[k].get('rotation'),nodes[k].get('scale')) for k in skin['joints']]
    protected={};nose={};count=0
    for p in mesh['primitives']:
        a=p['attributes'];idx=read(p['indices']).ravel();pos=read(a['POSITION']);norm=read(a['NORMAL'])
        assert np.isfinite(norm).all() and np.isfinite(pos).all()
        assert pos.shape[0]>idx.max()
        name=m['materials'][p['material']]['name']
        count+=len(idx)//3
        if name=='MAT_RubyNose':
            import collections
            tris=idx.reshape((-1,3))
            edges=collections.Counter(tuple(sorted((a,b))) for tri in tris for a,b in zip(tri,np.roll(tri,1)))
            assert set(edges.values())=={2}
            assert len(pos)-len(edges)+len(tris)==2
            assert np.allclose(read(a['WEIGHTS_0']),read(a['WEIGHTS_0'])[0])
            assert np.allclose(read(a['JOINTS_0']),read(a['JOINTS_0'])[0])
            c=(pos.max(0)+pos.min(0))*.5;r=np.ptp(pos,axis=0)*.5
            t=np.deg2rad(22);cs=np.cos(t);sn=np.sin(t)
            local=(pos-c)@np.array([[cs,0,-sn],[0,1,0],[sn,0,cs]])
            assert np.max(abs(np.linalg.norm(local/[.0251,.0228,.02365],axis=1)-1))<.001
            assert np.min(np.einsum('ij,ij->i',pos-c,norm))>0
            nose=dict(material=name,vertices=len(pos),triangles=len(tris),closed=True,center_glTF_m=c.round(7).tolist(),radius_glTF_m=r.round(7).tolist(),bones=[bones[k][0] for k,w in zip(read(a['JOINTS_0'])[0],read(a['WEIGHTS_0'])[0]) if w>0])
        for tar in p.get('targets',[]):
            assert np.isfinite(read(tar['POSITION'])).all()
        if name in ('MAT_PorcelainEyes','MAT_Mouth_Snow','MAT_Mouth_Velvet'):
            # Compare full sets of posed vertices in triangle order. Allow a pure
            # change in the order of faces or the starting corner of a triangle.
            arrays=[read(a[z]) for z in ('POSITION','TEXCOORD_0','WEIGHTS_0','JOINTS_0')]
            arrays.extend(read(t['POSITION']) for t in p.get('targets',[]))
            v=np.hstack(arrays)[idx].round(7)
            v[v==0]=0
            protected[name]=sorted(row.tobytes() for row in v)
    animation=[]
    for anim in m.get('animations',[]):
        for s in anim['samplers']:animation.append((anim['name'],s.get('interpolation'),read(s['input']).tobytes(),read(s['output']).tobytes()))
    return dict(protected=protected,eye_maps={k:v for k,v in refs.items() if k in ('Iris','EyeORM')},targets=mesh.get('extras',{}).get('targetNames',[]),animation=animation,bones=bones,bind=read(skin['inverseBindMatrices']).tobytes(),nose=nose,tris=count,maps=refs)
def main():
    details=[]
    for p in sorted(OUT.glob('??_*/*.glb')):
        i=int(p.stem[:2]);rep=validate(p,i);src=check(DEST/p.stem/p.name,i);fin=check(p,i)
        match={k:src[k]==fin[k] for k in ['eye_maps','targets','animation','bones','bind']}
        match.update({k:src['protected'][k]==fin['protected'][k] for k in src['protected']})
        rep['matches_eye_studio_v1']=match;rep['input_triangles']=src['tris']
        rep['glb_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
        if i==3:assert fin['nose'];rep['ruby']=fin['nose']
        print(i,rep['triangles'],match,flush=True);details.append(rep)
    (OUT/'_qa'/'glb_checks.json').write_text(json.dumps(details,indent=2))
    assert len(details)==12 and sum(r['eyes'] for r in details)==26
    assert all(all(r['matches_eye_studio_v1'].values()) for r in details)
if __name__=='__main__':main()
