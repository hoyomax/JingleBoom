"""Normalize glTF sheen factors and check the skinned GLBs without a renderer."""
from pathlib import Path
import json,struct,sys,numpy as np
from expressions import CUES,DESIGN
ROOT=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon'
DEST=ROOT/'eye_studio_v1'
def parse(p):
    b=p.read_bytes()
    magic,version,size,chunk,typ=struct.unpack('<4sIII4s',b[:20])
    assert (magic,version,size,typ)==(b'glTF',2,len(b),b'JSON')
    return json.loads(b[20:20+chunk]),b[20+chunk:]
def tone(p,i):
    # Blender 5.3 exports the sheen tint as RGB 1, even when the coat
    # weight is low. Fold the actual weight into the glTF tint.
    weights=[0,.08,.09,.18,.04,.045,.17,.145,.09,0,0,.23,.12]
    m,data=parse(p);s=m['materials'][0].get('extensions',{}).get('KHR_materials_sheen')
    if s and s.get('sheenColorFactor')==[1.,1.,1.]:
        s['sheenColorFactor']=[weights[i]]*3
    elif i not in (5,6):
        return
    if i in (5,6):
        # Layer Weight + Map Range cannot travel in glTF. Give both closed
        # transparent shells a bounded single-pass alpha instead of opaque white.
        shell=m['materials'][1]
        shell['pbrMetallicRoughness']['baseColorFactor'][3]=.62 if i==5 else .205
        shell['extensions']['KHR_materials_specular']['specularColorFactor']=[1,1,1]
        shell['alphaMode']='BLEND'
    js=json.dumps(m,ensure_ascii=False,separators=(',',':')).encode()
    js+=b' '*(-len(js)%4)
    out=struct.pack('<4sIII4s',b'glTF',2,20+len(js)+len(data),len(js),b'JSON')+js+data
    part=p.with_suffix('.tmp')
    part.write_bytes(out);part.replace(p)
def validate(p,i):
    m,buf=parse(p)
    old=next((ROOT/'retopo_6k'/p.stem).glob('*_rigged.glb'));ref,_=parse(old)
    def skeleton(s):
        ids=s['skins'][0]['joints'];n=s['nodes']
        return sorted((n[j]['name'],sorted(n[k]['name'] for k in n[j].get('children',[]) if k in ids)) for j in ids)
    assert len(m['skins'])==1 and len(skeleton(m))==12 and skeleton(m)==skeleton(ref)
    assert all('bufferView'in z for z in m['images'])
    def arr(idx):
        a=m['accessors'][idx]
        v=m['bufferViews'][a['bufferView']]
        size={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
        dtype={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']]
        return np.frombuffer(buf,dtype=dtype,offset=8+v.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*size).reshape((-1,size))
    def tris(meta):return sum(meta['accessors'][s['indices']]['count']//3 for mesh in meta['meshes'] for s in mesh['primitives'])
    n=3*len(DESIGN[i])
    for prim in m['meshes'][0]['primitives']:
        a=prim['attributes'];w=arr(a['WEIGHTS_0']);ids=arr(a['JOINTS_0'])
        assert (ids.max()<12 and abs(w.sum(1)-1).max()<.001 and np.isfinite(arr(a['POSITION'])).all())
        assert len(prim.get('targets',[]))==n
    if n:
        act=m['animations'][0]
        assert len(m['animations'])==1 and [c['target']['path'] for c in act['channels']]==['weights']
        t=arr(act['samplers'][0]['input']).ravel()
        weights=arr(act['samplers'][0]['output']).reshape((-1,n))
        assert len(t)==len(weights)==120 and np.allclose(t,np.arange(1,121)/30)
        assert np.allclose(weights[0],0) and np.allclose(weights[-1],0)
        for j,cues in enumerate(CUES[i]):
            w=weights[:,j*3:j*3+3]
            assert w.min()>=0 and w.sum(1).max()<1.0001
            assert all(w[c-1,2]>.999 for c in cues)
    else:assert not m.get('animations')
    return dict(name=p.stem,source_triangles=tris(ref),triangles=tris(m),materials=len(m['materials']),skin_joints=12,eyes=len(DESIGN[i])*2,animation='Blink' if n else None,blendshapes=n,embedded_images=len(m['images']),megabytes=round(p.stat().st_size/1048576,2))
if __name__=='__main__':
    stats=[]
    for p in sorted(DEST.glob('??_*/*.glb')):
        i=int(p.stem[:2])
        if '--tone' in sys.argv:tone(p,i)
        rec=validate(p,i);stats.append(rec);print(i,rec['triangles'],rec['eyes'],flush=True)
    assert len(stats)==12 and sum(z['eyes'] for z in stats)==26
    (DEST/'manifest.json').write_text(json.dumps(stats,indent=2))

