"""Inspect published links, packed images, GLB control data and texture handoff."""
import sys
sys.dont_write_bytecode=True
import io,re,json,hashlib,numpy as np
from PIL import Image
from boards import dst,src
from audit import parse
data=json.loads((dst/'manifest.json').read_text(encoding='utf-8'))
links=re.findall('(?:src|href)="([^"]+)"',(dst/'index.html').read_text(encoding='utf-8'))
for rel in links:
    if not rel.startswith('#'):assert (dst/rel).is_file(),rel
assert len(data)==12 and len(list(dst.glob('??_*/*.glb')))==12
rows=[]
for i,e in enumerate(data,1):
    name=e['name'];base=dst/name;p=base/f'{name}.glb'
    assert hashlib.sha256(p.read_bytes()).hexdigest()==e['glb_sha256']
    assert (base/f'{name}.blend').is_file() and e['glb_roundtrip']
    assert all(e['matches_eye_studio_v1'].values())
    m,blob=parse(p);old,_=parse(src/name/p.name)
    assert len(m['meshes'])==len(m['skins'])==1
    assert m['meshes'][0].get('weights')==old['meshes'][0].get('weights')
    for mat in old['materials']:
        export=next(v for v in m['materials'] if v['name']==mat['name'])
        if mat['name'].startswith('MAT_Mouth') or mat.get('alphaMode') or mat['name']=='MAT_PorcelainEyes':
            assert mat==export,(name,mat['name'])
    for im in m['images']:
        v=m['bufferViews'][im['bufferView']];start=8+v.get('byteOffset',0)
        image=blob[start:start+v['byteLength']]
        with Image.open(io.BytesIO(image)) as pic:pic.verify()
        if im['name'].endswith('_4K'):
            assert image==(base/'textures_4k'/(im['name']+'.png')).read_bytes()
    if i==3:
        emission=np.array(Image.open(next((base/'textures_4k').glob('*Emissive*'))))
        t=np.load(dst/'_qa/3.npz')
        uv=t['uv'].mean(1);x,y=(uv*4096).astype(int).T;ids=t['ids']
        assert emission[y[ids==0],x[ids==0]].max()==0
        assert emission[y[ids!=0],x[ids!=0]].max()>100
    for label in ['hero','before','compare','face','side']+(['blink'] if i!=12 else []):
        with Image.open(base/(label+'.png')) as pic:pic.verify()
    rows.append(f"| {name} | {e['input_triangles']:,} | {e['triangles']:,} | {e['eyes']} | {e['blendshapes']} | {e['megabytes']:.2f} |")
print('VERIFIED published assets, links, alpha modes, default poses, emissive atlas, embedded and standalone PBR textures.',len(links),'links')
size=sum(r['megabytes'] for r in data)
doc=f"""# 圣诞礼炮 · 美术交接

[逐款对比](index.html)　[全款预览](Overview.png)　[重点近景](Compare.png)　[逐款检查数据](manifest.json)

**美术文件回读通过，供 01 和 03 联调。** 本轮检查范围为 Blender 5.3.1、GLB 2.0 和离线 Cycles 渲染。未接入应用，未做头显验收。

每个编号目录内的同名 GLB 是联调输入。源文件为同名 Blender 工程，已打包材质。另附从成品 GLB 原样取出的 4K 贴图及同机位精修前后对比。原始基准为 eye_studio_v1。_qa 内的过程图不作为验收依据。

## 03 绑定与动画

- 驯鹿鼻头由唯一的 `MAT_RubyNose` 材质标识。它是原蒙皮网格中的独立闭合岛，共 314 顶点、624 三角面，局部半径为 25.1、22.8、23.65 毫米。GLB 静止姿态中心约为 (−0.053409, 0.061200, 0.107917) 米。使用原骨架蒙皮，鼻头所有点的权重相同。没有新增控制骨或动画。
- 12 款保持各自源文件的骨骼顺序、父子层级、逆绑定矩阵和原模型变换。不同款式之间按骨名匹配。修补改变了部分网格编号，请从本版 GLB 重新取得顶点索引。
- 26 只眼球和眼睑的几何、权重、UV、形态键位移、原动画采样与眼部贴图已对照源文件。雪人保留七圈各 40 点及哑光口腔。对应 JSON 按换眼后的 Blender 顶点编号重新核对。

## 01 接入与真机验收

- 每款单网格、单蒙皮、12 骨。单款 GLB 共计约 {size:.1f} MiB。保留 4K 源图，按分款加载时再确认显存和峰值。
- 原眼部精修版合计 {sum(r['input_triangles'] for r in data):,} 个三角面，交付版合计 {sum(r['triangles'] for r in data):,} 个。9 款超过约 6,000 的早期目标。本轮优先保留眼睑形态键、配饰剪影及新圆角结构。
- 请在头显核对实际材质支持、掠射角的眼缘和金属反射、糖浆与冰块的透明排序、绒毛与次表面表现。鼻头弹性、碰撞及目标人物佩戴稳定性由后续联调确认。

| 文件 | 眼部版三角面 | 成品三角面 | 眼球 | 形态键 | GLB MiB |
|---|---:|---:|---:|---:|---:|
"""+'\n'.join(rows)+'\n'
(dst/'HANDOFF.md').write_text(doc.replace('单款 GLB 共计','12 份 GLB 共计'),encoding='utf-8')
