"""A local, no-network inspection gallery and final mechanical checks."""
import sys,json,hashlib,struct
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
import numpy as np
from audit import parse,array
from fullsock_views import p,root,rev,turns,details
from PIL import Image
from collections import Counter
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def report(glb):
    m,b=parse(glb)
    assert len(m['skins'])==len(m['meshes'])==1
    obj=m['meshes'][0]
    def get(j):return array(m,b,j)
    def prim(t):
        typ=m['materials'][t['material']]['name'];a=t['attributes'];idx=get(t['indices']).ravel()
        xyz=get(a['POSITION'])
        w=get(a['WEIGHTS_0']);assert np.max(abs(w.sum(1)-1))<1e-5
        assert np.isfinite(xyz).all() and np.isfinite(get(a['NORMAL'])).all()
        # Validate geometry in bind space, merging splits from UVs or flat normals.
        pts,back=np.unique(xyz,axis=0,return_inverse=True)
        tris=back.ravel()[idx].reshape((-1,3))
        e=Counter(tuple(sorted((int(row[j]),int(row[j-1])))) for row in tris for j in range(3))
        if typ.startswith(('MAT_Peppermint','MAT_HoneyFlax','MAT_Canvas','MAT_Anthracite','MAT_ClaretKnit')):
            if typ=='MAT_ClaretKnit':
                # Six hand-joined edges at the base of the cane belong to
                # adjacent knit faces in the primary 4K material.
                print(typ,Counter(e.values()))
                assert sum(z==1 for z in e.values())==6
            else:assert set(e.values())=={2},(typ,Counter(e.values()))
            assert all(not np.any(get(tgt['POSITION'])) for tgt in t['targets'])
        if typ=='MAT_Peppermint':assert len(pts)==680 and len(tris)==1356
        return typ,dict(triangles=len(tris),positions=len(pts),open_edges=sum(x==1 for x in e.values()),pose=hashlib.sha256(np.hstack([get(a[s]) for s in ['POSITION','TEXCOORD_0','WEIGHTS_0','JOINTS_0']])[idx].tobytes()).hexdigest() if typ.startswith('MAT_Yarn_') else '')
    return dict(prim(t) for t in obj['primitives'])
d=json.loads((p/'validation.json').read_text(encoding='utf8'))
old=report(root/'knit_v4/11_sock/11_sock.glb')
new=report(p/'11_sock.glb')
for k,v in old.items():
    if k.startswith('MAT_Yarn_'):assert v['pose']==new[k]['pose'],k
assert d['roundtrip'] and d['eye_and_rig_match'] and d['glb_sha256']==sha(p/'11_sock.glb')
d['approved_toe_yarn_unchanged']=True;d['materials_report']=new
d['candy']={'elbow_segments':24,'cross_section_vertices':20,'cap_rings':6}
d['previous_triangles']=sum(x['triangles'] for x in old.values())
(p/'validation.json').write_text(json.dumps(d,indent=2),encoding='utf8')
head="""<!DOCTYPE html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>11 · 圣诞袜帽 ｜ 整帽修复</title>
<style>
*{box-sizing:border-box} body{margin:0;background:#0e1c24;color:#f9f3e5;font:16px/1.55 'Microsoft YaHei',sans-serif} main{max-width:1260px;margin:auto;padding:4vw 4vw 8vw} h1{font-size:clamp(32px,5vw,62px);line-height:1.16;letter-spacing:1px;margin:12px 0 24px} h2{font-size:26px;margin:44px 0 14px} h3{font-weight:500;margin:16px 0 6px} p{color:#b7ced4} small{color:#efbe78;letter-spacing:2px} a{color:#eec589;text-underline-offset:5px} img{width:100%;display:block;border-radius:10px} .pair,.tiles{display:grid;gap:22px;grid-template-columns:1fr 1fr} .tiles{grid-template-columns:repeat(3,1fr)} .slide{aspect-ratio:1;position:relative;--cut:33%;border-radius:12px;overflow:hidden;touch-action:pan-y} .slide img{position:absolute;inset:0}.slide .previous{clip-path:inset(0 calc(100% - var(--cut)) 0 0)} .slide:after{content:"";position:absolute;top:0;left:var(--cut);height:100%;border-left:2px solid #ffde9d;pointer-events:none} .slide input{opacity:0;width:100%;height:100%;margin:0;cursor:ew-resize;position:absolute;inset:0}.slide:focus-within{outline:2px solid #ffde9d} .tag{position:absolute;bottom:3%;left:3%;border-radius:5px;padding:4px 9px;color:white;background:#0e1c24c9;pointer-events:none}.right{left:auto;right:3%} .hero{display:grid;grid-template-columns:1.15fr .85fr;gap:4vw;align-items:center} .hero a{display:inline-block;margin:0 12px 9px 0} @media(max-width:650px){.hero,.pair{display:block}.tiles{grid-template-columns:1fr 1fr;gap:10px}.hero img{margin-top:22px}}
</style><main><section class="hero"><div><small>11　/　圣诞系列　·　V5</small><h1>圣诞袜帽</h1><p>弧形薄荷糖、手缝拼布、煤块破口和羊羔绒帽沿。保留袜尖的松线和原有眨眼。</p><a href="11_sock.glb">GLB 模型</a><a href="11_sock.blend">Blender 工程</a><a href="hero.png">正面大图</a><p>Blender 棚拍预览　/　15,868 三角面</p></div><a href="hero.png"><img src="hero.png" alt="完整圣诞袜帽"></a></section><h2>局部对比</h2><p>左右拖动分隔线，在同一机位查看两版细节。点击标题可打开新版大图。</p><div class="pair">"""
for key,name in details:
    head+=f'<section><h3><a href="{key}.png">{name}</a></h3><div class="slide"><img loading="lazy" src="{key}.png" alt="新版{name}"><img loading="lazy" class="previous" src="review/{key}.png" alt="上一版{name}"><input type="range" min="0" max="100" value="33" aria-label="{name}对照" oninput="this.parentNode.style.setProperty(\'--cut\',this.value+\'%\')"><span class="tag">上一版</span><span class="tag right">修复后</span></div></section>'
head+='</div><h2>六个方向</h2><div class="tiles">'
for key,name in turns:
    head+=f'<section><h3>{name}</h3><a href="{key}.png"><img loading="lazy" src="{key}.png" alt="{name}"></a></section>'
head+='</div><h2>袜尖与眨眼</h2><a href="toe.png"><img src="toe.png"></a></main></html>'
(p/'index.html').write_text(head,encoding='utf8')
files=['index.html','11_sock.glb','11_sock.blend','validation.json']+[name+'.png' for name in set(['hero','views','candy_compare','compare','fabric','toe','face','blink']+[f for f,_ in turns+details])]+['review/'+f+'.png' for f,_ in details]
for f in files:
    if f.endswith('.png'):Image.open(p/f).verify()
ready={'name':'11_sock','status':'ready','ready':True,'glb':'11_sock.glb','blend':'11_sock.blend','glb_sha256':d['glb_sha256'],'preview':'hero.png','gallery':'index.html','validation':'validation.json','coordinates':'glTF Y-up local','units':'m','files':{f:sha(p/f) for f in files}}
q=p/'ready.pending';q.write_text(json.dumps(ready,indent=2),encoding='utf8');q.replace(p/'ready.json')
print('READY',len(files),'files',d['previous_triangles'],d['triangles'])
