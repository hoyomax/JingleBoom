"""Regression checks for the decodable glTF data, independent of Blender."""
from pathlib import Path
from collections import Counter
import hashlib,io,json
from PIL import Image
from audit import parse,array,ROOT
import numpy as np
out=ROOT/'knit_v6/11_sock'
prev=ROOT/'knit_v5/11_sock'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def doc(p,d):
    tmp=p.with_suffix('.pending')
    tmp.write_text(json.dumps(d,indent=2,ensure_ascii=False),encoding='utf-8')
    tmp.replace(p)
def verify():
    report=json.loads((out/'validation.json').read_text('utf-8'))
    assert report['roundtrip'] and report['eye_and_rig_match']
    assert sha(out/'11_sock.glb')==report['glb_sha256']
    saved={}
    for folder in [prev,out]:
        m,b=parse(folder/'11_sock.glb')
        mats={z['name']:z for z in m['materials']}
        def read(n):return array(m,b,n)
        closures={'body':Counter(),'coal':Counter()}
        tri=0;fixed={}
        for p in m['meshes'][0]['primitives']:
            name=m['materials'][p['material']]['name']
            a=p['attributes'];idx=read(p['indices']).ravel()
            xyz=read(a['POSITION'])
            assert np.allclose(read(a['WEIGHTS_0']).sum(1),1.,atol=.0001)
            tri+=idx.size//3
            if name in ['M_11_Sock_4K','MAT_Shearling','MAT_ClaretKnit','MAT_Stockinette','MAT_Anthracite']:
                counts=closures['coal' if name=='MAT_Anthracite' else 'body']
                points=[row.tobytes() for row in xyz]
                for x,y,z in idx.reshape(-1,3):
                    r,s,t=points[x],points[y],points[z]
                    assert len({r,s,t})==3
                    for a1,b1 in [(r,s),(s,t),(t,r)]:counts[tuple(sorted((a1,b1)))]+=1
            if name.startswith('MAT_Yarn_') or name in ['MAT_PorcelainEyes','MAT_Peppermint','MAT_HoneyFlax','MAT_Canvas','MAT_Stockinette']:
                corners=np.hstack([read(a[z]) for z in ('POSITION','JOINTS_0','WEIGHTS_0','TEXCOORD_0')])[idx].round(7)
                corners[corners==0]=0
                fixed[name]=hashlib.sha256(b''.join(sorted(row.tobytes() for row in corners))).hexdigest()
        for group,e in closures.items():
            print(folder.parent.name,group,Counter(e.values()))
            assert set(e.values())=={2}
        if folder==prev:
            report.update(previous_triangles=tri,previous_glb_sha256=sha(prev/'11_sock.glb'))
            saved=fixed
        else:
            assert len(fixed)==9 and saved==fixed,[n for n in fixed if fixed[n]!=saved.get(n)]
            assert tri==report['triangles']
            mat=mats['MAT_CurlyTips']
            assert mat['alphaMode']=='MASK' and mat['doubleSided']
            tex=m['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]
            view=m['bufferViews'][m['images'][tex['source']]['bufferView']]
            start=8+view.get('byteOffset',0)
            im=Image.open(io.BytesIO(b[start:start+view['byteLength']]))
            assert im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255)
            assert all('normalTexture' in mats[z] for z in ['MAT_Shearling','MAT_Anthracite'])
            report.update(unchanged_positions_uv_skin=list(fixed),welded_coal_closed=True,welded_knit_and_cuff_closed=True,
                          fiber_tips_alpha='MASK',alpha_cutoff=round(mat['alphaCutoff'],3),blend_sha256=sha(out/'11_sock.blend'))
    doc(out/'validation.json',report)
    print(report)
    return report
if __name__=='__main__':verify()
