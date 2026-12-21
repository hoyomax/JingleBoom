"""Release report for current assets and runtime replay. Run after building."""
from audit import *
import numpy as np,zipfile,xml.etree.ElementTree as et
items=inventory()
models={i["path"]:i for i in items}
apk=base/'Builds/JingleBoom.apk'
unused=[]
active=[]
with zipfile.ZipFile(apk) as z:
    for p in sorted(assets.rglob('*')):
        if not p.is_file():continue
        key=p.relative_to(assets).as_posix()
        name='assets/'+key
        if key.startswith(('blessings/','snowball_')):
            assert name not in z.namelist(),name
            unused.append(key)
        else:
            assert p.read_bytes()==z.read(name),key
            active.append(key)
    assert {k[7:] for k in z.namelist() if k.endswith('.glb')}==set(models)
sha=hashlib.sha256(apk.read_bytes()).hexdigest()
tests=[et.parse(p).getroot() for p in (base/'app/build-local/test-results/testReleaseUnitTest').glob('TEST-*.xml')]
passed=sum(int(t.attrib['tests']) for t in tests)
assert tests and not any(int(t.attrib[k]) for t in tests for k in ('failures','errors','skipped'))
hats=['圣诞树','雪人','驯鹿','姜饼人','拐杖糖','冰晶温度计','铃铛贝雷','弹簧礼盒','苹果糖','圣诞球','圣诞袜','圣诞烟囱']
props=['雪球','小猪','闹钟','煤块','饼干','火鸡']
names=hats+props
specs=[models[f'winter/hat_{i+1}.glb'] for i in range(12)]+[models['props/'+n+'.glb'] for n in ['snow','pig','clock','coal','cookie','turkey']]
mini=[models[f'opening/mini/{i}.glb'] for i in range(18)]
vfx=[models[f'volume04/{i}.glb'] for i in range(18)]
shell=[models['opening/'+s+'.glb'] for s in ['body','lid','tray']]
balls=[models['winter/ball%02d.glb'%i] for i in (1,2,3)]
def tris(a):return sum(i['tri'] for i in a)
def cost(a):
    m={t['sha']:t for i in a for t in i['images']}
    return sum(t['width']*t['height']*4 for t in m.values())/2**20
def desc(i):return summary(i)[4]
fx=list(csv.DictReader((out/'effects.csv').open()))
assert len(fx)==18 and sum(int(row['dropped']) for row in fx)==0
L=[]
def line(*s):L.extend(s)
def table(keys,rows):
    L.append('')
    for row in [keys,['---']*len(keys),*rows]:L.append('| '+' | '.join(map(str,row))+' |')
    L.append('')
line('# XmasSpace  ·  礼篮开场与真人追踪性能检查','',
    '## 对性能的判断','',
    '优先查多顶帽子同时播放祝福时的绘制、透明叠加和动态顶点上传，其次查切换帽型时的加载与解码。现有数据还不能区分 GPU 填充、着色、图元和带宽的各自耗时。不要按全库面数推算帧率。','',
    '旧版真机可比记录中，4 目标开启特效时应用 61.6 FPS，关闭时 80.9 FPS。5 目标开启 72.0，关闭 79.7。后续固定样式、优化特效的 4 目标负载为 74.2 FPS，距项目参考线 85 FPS 仍有差距。最后一轮只有开启组，平均视觉更新约 16.7 Hz，有真人时样本平均年龄约 128 ms，样本年龄不等同于端到端显示延迟。现场至多一位真人，其他是模拟目标，样式切换、温度、旧版缺字都会影响结果。单帽录屏帧率不代表设备渲染帧率。详见[历史记录](../LiveFit/Volume31-QA.md)。','',
    '充电期间没有安装、重启或改设置。以下是电脑离线数据。新包的真人稳定性、头显 GPU 时间和热稳态余量还需要真机采样。','',
    '## 资源构成','',
    '统计 GLB 默认场景的三角面和 primitive 数量。一个图元组可能对应多个渲染通道。贴图按内嵌图像字节去重，内存栏仅按 RGBA8 基层估算，不含 mip、系统压缩和驱动缓存。不同分组的内存不能直接相加当作设备常驻。')
table(['分组','GLB 数','三角面','图元组','RGBA8 估算 MiB'],[
    [n,len(a),f'{tris(a):,}',sum(i['primitives'] for i in a),f'{cost(a):.2f}']
    for n,a in [('篮身、盖子和内托',shell),('开场18件',mini),('开场合计',shell+mini),('正式帽子',specs[:12]),('正式右侧道具',specs[12:]),('近端交互区共6件',[specs[i] for i in (0,1,11,12,13,17)]),('树帽挂球',balls),('04 祝福字形和道具特效',vfx),('全部资产库',items)]])
line(f'开场采用以佩戴尺寸为基准、受压后变形的轻量模型，比同时画 18 个正式模型减少 {(1-tris(mini)/tris(specs))*100:.1f}% 的道具三角面。网格细节精简与实物尺寸独立。轮盘交接后逐个释放篮体、盖子与内托，沿远侧弧线继续显示 12 个轻量模型，近侧 6 件切换为正式模型。运行期仍会预加载首批正式模型，不假设开场模型是唯一内存占用。','',
    '## 正式模型与开场模型','',
    '贴图栏中的末尾倍数为对应分辨率的数量。')
table(['物件','正式面数','正式贴图','开场面数','开场贴图'],[
    [n,a['tri'],desc(a),b['tri'],desc(b)] for n,a,b in zip(names,specs,mini)])
table(['其它模型','面数','贴图'],[[n,a['tri'],desc(a)] for n,a in zip(['篮身','盖子','内托','挂球 1','挂球 2','挂球 3'],shell+balls)])
line('## 特效逐项','',
    '04 的 18 个动画 GLB 使用几何和顶点颜色，没有内嵌贴图。下表用 Release 的 VolumeWorld 以 90 Hz 逐件回放 560 帧。后面三栏为动态表面与发光三角面同帧和的阶段峰值，未计入左栏的 GLB、独立灯饰和遮罩。特效数量会随同屏并发自适应。')
table(['对应物件','特效 GLB 面数','捏起','飞行','命中'],[[n,a['tri'],r['held'],r['flight'],r['impact']] for n,a,r in zip(names,vfx,fx)])
table(['按运行时生成的物件','三角面上限或采样峰值','说明'],[
    ['礼篮金星','288','24 颗错时闪烁，9 颗近地、15 颗沿口，复用现有两组表面，无新贴图'],
    ['树帽灯','4,500','15 灯 × 3 层 × 100 面，独立于挂球'],
    ['驯鹿灯','56','14 灯 × 2 层 × 2 面，柔光贴图 128×128'],
    ['烟囱踢雪','1,296','最多 36 片 × 36 面'],
    ['头部深度遮罩','1,040 / 人','15 圈，40 段，非颜色贴图'],
    ['演示圈','64 / 目标','仅演示标记开启时显示']])
line('动态网格两块容量为 5,200 和 1,360 面。未用尾部是退化面，表面为空时隐藏。两块都提交时顶点写入总量为 314,880 字节/帧，90 Hz 时相当于每秒约 28.34 MB 的 CPU 缓冲写入。此数不代表真实显存带宽或 GPU 时间。[电脑并发测试](../LiveFit/opening-final-probe.log) 的 5 帽及 6 帽加 4 道具均无写入拒绝。','',
    )
data=json.loads((assets/'opening/pile.json').read_text(encoding='utf-8-sig'))
poses=np.fromfile(out/'dense.bin','>f4').reshape(-1,21,10)
assert poses.shape==(720,21,10)
assert np.isfinite(poses).all() and np.allclose(poses[0,:2,7:],.75)
assert len(data['trayY'])==96 and len(data["frames"])==96
assert np.max(abs(poses[-1,:2,7:]))<.001
docked=[i for i in range(18) if poses[-1,i+2,7]>.002]
assert docked==list(range(18)),docked
motion=json.loads((out/'metrics.json').read_text())
visibility=json.loads((out/'visibility.json').read_text())
turns=visibility['all_frames']
assert turns['samples']==432 and turns['shared_frames']==0
pile=json.loads((out.parent/'GiftPile/ready.json').read_text(encoding='utf-8-sig'))
assert abs(pile['current']['above_rim_rest_m']-motion['heap_rise_at_contact_m'])<.001
gap=[pile['lid_gap_mm'][str(i)] for i in range(17,20)]
rear=[model for i,model in enumerate(mini) if i not in (0,1,11,12,13,17)]
line('## 开场与实物摆放','',
    '直径按篮身主轴计算，1.60 米的网格整体乘 0.75，得到约 1.20 米，高约 0.85 米。外侧铃铛和挂件超出篮身。盖子与篮身共用尺寸比例，内托和内容物按自己的米制位置与尺寸播放。篮心落在起始视线前方 1.23 米。','',
    '合盖时内托下沉，18 件道具受压。第 17 帧篮底碰地，堆顶和盖子同时向上运动。第 42 帧约 1.40 秒时，盖子第一次碰地，同帧开始抽出最上面一件。此后约每 94 毫秒轮到下一件，约 4.38 秒完成交接。逐件从压缩形态松开，柔软和硬质物件的回弹幅度有区别。开场只做预计算的位姿与尺度插值、微弹和目标跟随，头显不需要解整堆刚体与布料碰撞。','',
    '末帧验证左 12 右 6 全部可见。拨动任一侧可将远侧物件带到近侧的 3 个交互挂位。回放使用 C++ 轮盘输出和 Release 动画代码，头部固定在高 1.60 米的正前方。下文及目录内的碰撞记录只针对该基准视角，不能保证玩家突然转身或移动时任意两件物品的所有瞬间都不接触。','',
    '[ImageGen 参考构图](Heap-reference.png) · [三维模型摆放](studio041.jpg) · [电脑动态回放](opening.mp4) · [首帧到交接的碰撞采样记录](dense_contacts.json)','')
assert not json.loads((out/'dense_contacts.json').read_text())
line('本次正面 90 Hz 回放从起始到 4.53 秒共测了 408 个采样点。用实际网格三角形检查了内容物彼此、内容物与托盘、篮身、盖子，以及盖子与篮身。未检出相交。按篮底与盖底最低顶点测得的地面最大数值误差低于 0.03 毫米。','',
    f"合盖时堆顶约 {motion['closed_top_m']:.3f} 米。开盖头 1/30 秒堆顶抬起 {pile['current']['rise_17_18_mm']/10:.2f} 厘米。第 17 至 19 帧，顶部与盖内侧的竖直间隙在 {min(gap):.2f} 至 {max(gap):.2f} 毫米之间。弹开后最高约 {motion['peak_before_departure_m']:.2f} 米。盖子落地时堆顶离地约 {motion['heap_at_contact_m']:.2f} 米，比篮沿高 {motion['heap_rise_at_contact_m']*100:.1f} 厘米。压缩采用烘焙的三轴缩放和弹性变化，未逐根模拟纤维或实时求解布料。",'',
    f"轮盘左侧 12 顶帽子，右侧 6 件道具。初始近侧 6 件使用正式网格，远侧 12 件合计 {tris(rear):,} 个三角面。按原生模拟输出，各转动 12 格。电脑预览俯视 13°、垂直视场 82°、1280×720 像素。逐件按轻量模型的真实三角形写入屏幕轮廓，在 {turns['samples']} 个采样时刻内，18 件均有轮廓，触及画面边界或互相重叠的帧数为 0。未覆盖头显双目、任意转头或近处正式模型的动态挂饰。",'',
    '[初始轮盘](frame147.jpg) · [轮廓检查](visibility.json) · [轮盘范围](carousel.json)','',
    '[三倍慢放](opening-slow.mp4) · [尺寸与时间](metrics.json)','',
    '## 核对记录','',
    f'- APK 大小 {apk.stat().st_size/2**20:.2f} MiB，逐字节比对通过 {len(active)} 个工程资产，包含 {len(items)} 个 GLB。共通过 {passed} 项 Android JVM 单元测试。',
    f'- 保留在源目录、排除出安装包的旧素材有 {len(unused)} 个，包括 9 张 4096×2048 祝福图集、元数据和 3 张独立雪球贴图。源文件合计 {sum((assets/k).stat().st_size for k in unused)/2**20:.2f} MiB。去掉未加载图集主要节省包体。',
    '- 飞出测试与动效几何使用 Release Kotlin 代码。18 个挂位都使用 C++ 模拟输出。视频为电脑单眼参考渲染，末段展示的是轻量模型抵达挂位，应用中近侧六件交接为正式网格。背景和照明为检查视图。视频没有真人、设备透视、设备渲染耗时或眼动数据。',
    '- 头显复测采用相同距离、光照和动作，先测无帽，再做 1 / 4 / 5 帽、特效开关对照。分开记录冷启动、稳定佩戴和同时命中，统计应用与合成帧率、帧耗时分位数、真人样本年龄、跟踪丢失和热状态。若多人效果影响跟踪，优先削减透明叠层和粒子峰值，保留识别频率。',
    f'- SHA-256 `{sha}`','',
    '[模型表](models.csv) · [内嵌图像和哈希](models.json) · [外部图源，含归档](textures.csv) · [动态面数](effects.csv) · [物理烘焙](../GiftPile/ready.json) · [礼篮检查](../GiftDrop/ready.json)')
(out/'验收报告.md').write_text('\n'.join(L)+'\n',encoding='utf-8')
print(passed,len(items),len(active),len(unused),tris(shell),tris(mini),tris(items),round(apk.stat().st_size/2**20,2),sha)
