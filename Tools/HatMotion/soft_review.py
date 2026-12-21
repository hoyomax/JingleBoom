"""Read back the prior bank and the new one, test ornament triangles and release only locally."""
from soft_pass import *
from model import ROOT
from geometry import components
from export_v3 import TREE,read_glb,sock_path
from contact import intersects
from refresh_ice import mark
from datetime import datetime
import io


def delta(i):
    parts=[]
    hats=[]
    for folder in (SOURCE,SOFT):
        descriptor=json.loads((folder/f'{i:02}.json').read_text())
        m=Hat(i,ROOT/descriptor['source'])
        assert m.sha==descriptor['source_sha256']
        hats.append(m)
        z=np.load(folder/f'pose{i:02}.npz')
        S=z['skin']
        parts.append(m.deform(np.linalg.inv(S[:,m.order.tolist().index(0)])[:,None]@S,z['nose']))
    assert np.array_equal(hats[0].pos,hats[1].pos)
    d=np.linalg.norm(parts[1]-parts[0],axis=-1)*1e3
    assert d.max()>.1 and np.all(np.isfinite(d))
    a=json.loads((SOFT/f'audit{i:02}.json').read_text())
    assert not any(len(c['no_contact']) for c in a['confirmed'].values())
    checks=a['adjusted']
    assert not checks['face'] and not checks['exposed_frames']
    assert not any(len(c['crossings']) for c in checks['pairs'].values())
    row=dict(hat=i,previous=hats[0].sha,current=hats[1].sha,
             largest_change_mm=round(float(d.max()),2),cuff_mm=checks['peak_cuff_mm'])
    if i==1:
        for c,name in enumerate(['tree','star']):
            idx=np.unique(m.f[components(m)[c]])
            if c==0:idx=idx[m.pos[idx,1]>.22]
            row[name]=[round(float(np.ptp(v[181:,idx,0].mean(1))*1000),1) for v in parts]
    print(i,row['largest_change_mm'],flush=True)
    return row


def tinsel():
    m=model(1)
    z=np.load(SOFT/'pose01.npz')
    v=m.deform(z['skin'])
    trims=m.f[np.char.startswith(m.mat[m.f[:,0]],'M_01_Tinsel')]
    assert len(trims)>0
    rows=json.loads((SOFT/'balls.json').read_text())
    for b,row in enumerate(rows):
        T=z['skin'][:,0]@np.load(SOFT/'ornaments.npy')[:,b]
        g,r,h=read_glb(TREE/row['asset'])
        assert h==row['sha256']
        row['mesh_crossings']=[]
        for p in g['meshes'][0]['primitives']:
            pts=r(p['attributes']['POSITION'])
            faces=r(p['indices']).astype(int).reshape(-1,3)+len(m.pos)
            out=pts@T[:,:3,:3].transpose(0,2,1)+T[:,None,:3,3]
            row['mesh_crossings'].append([j for j in range(N) if intersects(np.vstack([v[j],out[j]]),trims,faces)])
        print('trim',b,[len(x) for x in row['mesh_crossings']],flush=True)
    return rows


def assets():
    base=np.load(SOFT/'base.npy').astype('<f4')
    assert np.isfinite(base).all() and base.shape==(12,540,12,7)
    assert np.max(abs(np.linalg.norm(base[:,:,:,3:],axis=3)-1))<.002
    atomic(SOFT/'motion.f32',base.tobytes())
    sys.path.insert(0,str(ROOT/'Tools/HatLab'))
    from grip_surface import surface
    data=io.BytesIO()
    for i in range(1,13):
        surface(i,SOFT/f'gaze/hat_{i}.glb' if i<12 else model(i).path,data)
    atomic(SOFT/'grip.bin',data.getvalue())
    mark(sock_path())


def write_review():
    if '--reuse' in sys.argv:
        data=json.loads((SOFT/'soft_metrics.json').read_text())
    else:
        data=dict(hats=[delta(i) for i in range(1,13)],ornaments=tinsel())
        atomic(SOFT/'soft_metrics.json',json.dumps(data,indent=2).encode())
        assets()
    from soft_fx import fx
    counts={'tree_compare.mp4':360,'tree_lights.mp4':180,'compare_12.mp4':1440,
            'XmasSpace_Soft_12.mp4':2160,'tree_orbit.mp4':252}
    for name,n in counts.items():
        fx.verify(SOFT/name,n)
    heights=np.load(SOFT/'orbit_levels.npy')
    h=data['hats']
    l=json.loads((SOFT/'light_binding.json').read_text())
    peak=max(row['cuff_mm'] for row in h)
    contacts=sum(len(c) for b in data['ornaments'] for c in b['mesh_crossings'])
    from soft_trim import check
    logs=check()
    assert [r['frame'] for r in logs]==data['ornaments'][0]['mesh_crossings'][1]
    assert len(logs)==contacts and not any(r['opaque'] for r in logs)
    tree=h[0]['tree']
    star=h[0]['star']
    doc=['# 12 款圣诞帽的柔软度和灯串复核','',
        '## 观看顺序','',
        '- [电线小灯环绕特写](tree_orbit.mp4)  ·  [捏起、甩投和戴上](tree_lights.mp4)',
        '- [绿色圣诞树半速对比](tree_compare.mp4)  ·  [12 款同机位对比](compare_12.mp4)',
        '- [72 秒完整版，含灯串、甩投特效与烟囱飞雪](XmasSpace_Soft_12.mp4)',
        '- [手靠近、追视和捏起特写](reaction.mp4)  ·  [雪人帽三个捏点](grip_test.mp4)','',
        '对比画面固定帽口并消除整体移动、旋转及缩放。两边使用同一条游戏采样轨迹、同一模型外形、同一组灯光节奏。12 款对比各截取 4 秒，主片各保留 6 秒。','',
        '## 绿色树帽','',
        f'从第 181 帧戴上起，树尖绿色部分的左右行程由 {tree[0]} 增至 {tree[1]} 毫米，星星由 {star[0]} 增至 {star[1]} 毫米。树尖取静止高度 220 毫米以上的树身顶点，星星单独按其主体取样。行程为各组顶点平均位置在模型横轴上的峰峰值。','',
        '树尖折下时，顶星仍接在树尖，双手也保持接触。第三颗挂球的包围球有 4 个采样与拉花代理面重叠，最大值 0.087 毫米。逐颗按真实球面复核全部 540 个采样，三颗球均未与拉花相交。','',
        f'第一颗金球的黄铜挂钩有 {contacts} 个采样碰到拉花的整张三角面。对每条相交线段取 129 点，按原始 2K 透明度贴图双线性取样，全部处于透明镂空处。详见 [挂钩接触记录](trim_contact.json)。移动端缩图和多级纹理过滤仍需实机复查。','',
        '## 小灯','',
        '15 颗灯沿原来的电线顺序分两路追亮。每路走一圈 2.8 秒，单灯每 1.4 秒亮一次。视频根据灯珠变形后的中心位置和相机深度缓冲判断遮挡。半速镜头中灯光随同一时钟放慢。','',
        f'原来用静止点叠光，在本次轨迹中位置最多相差 {l["max_fixed_error_mm"]:.2f} 毫米。对每颗灯改用 4 个骨骼影响后，与六个球面顶点均值的离线偏差小于 0.001 毫米。环绕特写中有 {int((heights.max(0)>.4).sum())} 颗灯的可见亮度峰值超过 40%。详见 light_binding.json 和 orbit_levels.npy。','',
        '## 逐款变化','',
        '下表和左半画面以此前 V3 动画为基准。差异是同一帧、同一顶点在两版之间最大的空间距离，单位为毫米。大小取决于附件长度和材质。QA.md 的原始值则使用原生骨骼直接驱动作为基准。','',
        '| 款式 | 主要变化 | 最大顶点差 | 佩戴帽口峰值 |','|---|---|---:|---:|']
    for i,row in enumerate(h):
        doc.append(f'| {i+1:02d} {TITLES[i][0]} | {NAMES[i]} | {row["largest_change_mm"]:.1f} | {row["cuff_mm"]:.2f} |')
    doc.extend(['','## 验收与接入','',
        f'12 款各 540 个采样，指定面部区域和头顶开口筛查均无命中，帽口偏差峰值 {peak:.2f} 毫米。已选附件对无非共面交叉。[具体测试方法和局限](QA.md)  ·  [全部数值](soft_metrics.json)','',
        '此版为离线验证，使用 V3 对应的 12 套模型和标准头椭球。未安装至头显。实机帧率、实时手部定位、真实头型、所有帧间碰撞及发光亮度尚需单独验证。','',
        '程序接入采用本目录的 base.npy 或等价的 motion.f32。03、04、06、07 更新了绑定权重，应配套打包本目录 gaze 中的游戏副本及 grip.bin。保留 06 的独立温度控制。08 继续用 GiftSpring 驱动弹簧，若要叠加丝带颤动，需在金结的校准位置上加入第 11 号骨的差值。','',
        '灯光接入补丁为 Tools/HatMotion/light_chase.patch，适配当前树帽上 15 个按序排列的灯珠。模型或布局更改后需要重新生成。仅提供补丁，未改动应用。','',
        '复现顺序为 Tools/HatMotion 下的 soft_pass.py --setup --render --audit --pack --details --report，随后按顺序执行 soft_compare.py、soft_lineup.py、soft_showcase.py、soft_fx.py --first、soft_fx.py、soft_light_patch.py 和 soft_review.py。上一级为原版输入，请保留。'])
    atomic(SOFT/'SOFT.md',('\n'.join(doc)+'\n').encode())
    names=list(counts)+[f'gaze/hat_{i}.glb' for i in range(1,12)]
    names+=list(json.loads((SOFT/'ice_v4_ready.json').read_text())['files'])
    names+=['ice_v4_ready.json','light_binding.json','orbit_levels.npy','SOFT.md','soft_metrics.json','motion.f32','grip.bin','trim_contact.json']
    gate=dict(ready=True,offline=True,created=datetime.now().isoformat(timespec='seconds'),frames=counts,
              files={k:sha(SOFT/k) for k in dict.fromkeys(names)})
    atomic(SOFT/'soft_ready.json',json.dumps(gate,indent=2).encode())
    print('verified',len(gate['files']),flush=True)


if __name__=='__main__':write_review()
