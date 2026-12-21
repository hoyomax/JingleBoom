from pathlib import Path
import csv,wave,hashlib,zipfile,html
root=Path(__file__).resolve().parents[2]
out=root/'Builds/Noel-C-20261221'
raw=root/'app/src/main/res/raw'
cues=[
('noel_idlejet','喷射器','缓降和悬停时循环，跟随轮盘运动变速'),
('noel_crank','齿轮传动','转动时循环，转速影响音量和音高'),
('noel_coast','惯性滑转','松手后转入惯性滑行'),
('noel_detent','逐格卡嗒','跨格时触发，快速旋转时最短间隔 65 毫秒'),
('noel_bellhit','节拍铃声','经过每第三格时叠加，最短间隔 210 毫秒'),
('noel_jingle','停轮对齐','自动对齐或惯性制动完成'),
('noel_press','长按确认','按键压入，开始灌注'),
('noel_jelly','果冻充能','填充时以 1.04 倍速播放，离开填充阶段停止'),
('noel_port','出货口开启','进入出货阶段'),
('noel_releasepuff','礼物弹出','出货瞬间与开口声叠加'),
('noel_win','满格解锁','满格时锁舌回弹，黄铜余响随出货声衰减'),
('jb_lift','磁吸提炮','从地面吸起礼物枪'),
('jb_bell','枪身铃声','后盖触地、快速挥动或瞄准反馈'),
('jb_press','机械按钮','吸起启动或按下已就绪的扳机'),
('jb_open','打开弹仓','第一次入手后 0.32 秒及发射后自动开盖'),
('jb_stop','开盖限位','开始开盖后 0.392 秒'),
('jb_draw','吸附礼物','远距捏取或捏住礼物靠近弹仓'),
('jb_snap','回弹与扣动','落地回弹、远抓到手及按扳机后 0.195 秒'),
('jb_seat','枪身触地','开场下落约 0.73 秒时炮口先触地'),
('jb_close','合盖','入仓松手后 0.445 秒'),
('jb_lock','锁止','枪体挂接或入仓松手后 0.708 秒'),
('jb_boom','发射','发射指令执行，所有弹种共用')]
labels='圣诞树 雪人 驯鹿 姜饼人 拐杖糖 冰晶温度计 铃铛贝雷 弹簧礼盒 苹果糖 圣诞球 圣诞袜 圣诞烟囱 雪球 金猪存钱罐 冰冻闹钟 幸运煤球 姜饼砖 圣诞火鸡'.split()
for i,label in enumerate(labels,1):
    cues.append((f'gift_{i:02}_take',label+' · 拿起','捏住时触发，隔空抓取在抵达手中时触发'))
    cues.append((f'gift_{i:02}_seat',label+' · 落入炮膛','在装弹口成功松手后 0.198 秒触发'))
cues.append(('gift_wish','魔法展开','祝福文字展开时播放 0.94 秒无旋律的魔法声，每次只响一次。雪球除外。'))
assert {p.stem for p in raw.glob('*.wav')}=={c[0] for c in cues}
hashes=set()
for apk in (out/'JingleBoom-C.apk',out.parent/'JingleBoom.apk'):
    with zipfile.ZipFile(apk) as z:
        sizes={f.stat().st_size for f in raw.glob('*.wav')}
        hashes={hashlib.sha256(z.read(k)).digest() for k in z.infolist() if k.file_size in sizes}
        for key,*_ in cues:
            assert hashlib.sha256((raw/(key+'.wav')).read_bytes()).digest() in hashes,key
cards=''
with (out/'音效清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['编号','模块','音效','触发时机','源文件','原速秒数','采样率 Hz','声道','位深','相对位置'])
    for n,(key,name,action) in enumerate(cues,1):
        with wave.open(str(raw/(key+'.wav')),'rb') as cue:
            hz=cue.getframerate()
            length='%.3f'%(cue.getnframes()/hz)
            channels=cue.getnchannels()
            bits=cue.getsampwidth()*8
        assert (hz,channels,bits)==(48000,1,16)
        kind='轮盘' if key.startswith('noel_') else '礼物枪' if key.startswith('jb_') else '祝福' if key=='gift_wish' else '拿起' if key.endswith('_take') else '入膛'
        audio='../../app/src/main/res/raw/'+key+'.wav'
        writer.writerow([n,kind,name,action,key+'.wav',length,hz,channels,bits,audio])
        cards+=f'<article data-group="{kind}"><b>{n:02}</b><div><strong>{name}</strong>　<span>{length} 秒</span><p>{action}</p><a href="{audio}">{key}.wav</a></div><audio controls preload="none" src="{audio}"></audio></article>\n'
wishes='圣诞快乐 岁岁平安 一路顺风 甜甜蜜蜜 好事成双 好运升温 喜乐常伴 惊喜连连 平安喜乐 心愿成真 福气满满 红红火火 — 金猪纳福 时来运转 旺火生财 甜到心头 大吉大利'.split()
buttons=[2,1,3,6,7,8,5,9,10,11,12,13,14,15,4,16,17,18]
def card(i):
    thumb=f'Trails/{i+1:02}.png'
    themed=i>12
    fx=[2,11,1,6,4][i-13] if themed else i
    wish=f'Trails/wish{i+1:02}.png'
    title=f'{labels[i]} · {wishes[i]}'
    content=f'<a href="{wish}">{title} ↗</a>' if themed else title
    return f'<section><strong>{content}</strong><p>按键 {buttons[i]:02}　/　尾流 {fx+1:02}　{labels[fx]}</p><a href="{thumb}"><img src="{thumb}" alt="{title}"></a></section>'
page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NOEL C · 音效与尾流</title>
<style>
*{box-sizing:border-box}body{background:#0b1826;color:#f5f2e8;font:16px/1.55 "Microsoft YaHei UI",sans-serif;margin:0}
main{max-width:1240px;margin:auto;padding:40px 4% 90px}h1,h2{line-height:1.3;margin:32px 0 15px}h2{margin-top:64px}h1{font-size:clamp(30px,4vw,50px)}
small,b,a{color:#ffce82}p,span{color:#aac3d4;margin:5px 0}a{text-underline-offset:5px}article{display:grid;grid-template-columns:44px 1fr minmax(240px,32%);border-top:1px solid #284454;align-items:center;padding:17px 0}
article a{font:14px monospace}article[hidden]{display:none}strong{font-size:19px}audio,img,video{width:100%}button{cursor:pointer;color:inherit;font:inherit;background:#163347;border:0;border-radius:24px;margin:18px 8px 20px 0;padding:7px 18px}button[aria-pressed=true]{background:#ffce82;color:#071c2e}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:24px}section{padding:16px;background:#0c1c2c;border-top:1px solid #284454}video{margin:18px 0}nav a{margin-right:20px}nav{line-height:2.2}
@media(max-width:740px){article{grid-template-columns:34px 1fr}audio{grid-column:2;margin-top:13px}.grid{grid-template-columns:1fr}}
</style><main><small>XMASSPACE　 /　 NOEL C</small><h1>59 个空间音效与 18 件礼物</h1>
<nav><a href="../../../演示/NOEL-C-18件礼物分段试听.html">分段试听 18 件礼物</a><a href="../../../演示/AI音效/生成与切割.html">AI 音效生成与切割</a><a href="#sounds">音效试听</a><a href="#gifts">5 句专属祝福</a><a href="#hats">12 款多层尾流</a><a href="../../../演示/NOEL-C-糖浆灌注与彩灯.mp4">糖浆、彩灯与金沙</a><a href="../../../演示/NOEL-C-原版与新版音效对照.mp4">两版音效对照</a><a href="../../../演示/NOEL-C-完整游玩与惯性制动.mp4">全流程模拟</a></nav>
<h2 id="sounds">音效试听</h2><p>来自两版安装包的 WAV 原声，48 kHz、16 位、单声道声源。此页可单听素材，游戏内由 PICO 按空间位置渲染，转头和移动会改变听感。发射共用一声炮响，当前没有分帽子的独立飞行音轨。</p>
<a href="音效清单.csv">下载 CSV 清单</a><br>
<button aria-pressed="true" data-filter="">全部 59</button><button aria-pressed="false" data-filter="轮盘">轮盘 11</button><button aria-pressed="false" data-filter="礼物枪">礼物枪 11</button><button aria-pressed="false" data-filter="拿起">拿起 18</button><button aria-pressed="false" data-filter="入膛">入膛 18</button><button aria-pressed="false" data-filter="祝福">祝福 1</button>"""+cards+"""
<h2 id="gifts">5 句专属祝福</h2><p>首次发射时加载对应字模。红绳展开，四个金字依次出现并回摆。点击道具名称查看佩戴定帧，点击尾流查看大图。雪球保持碰撞效果。</p>
<video controls muted playsinline preload="metadata" src="../../../演示/NOEL-C-五款头戴祝福.mp4"></video><a href="GiftWishes.png">五款并排对照</a>
<div class="grid">"""+''.join(card(i) for i in range(13,18))+"""</div>
<h2 id="hats">12 款多层尾流</h2><p>沿用 Full 版主题。游戏为光带、光晕、粒子和专属图案生成顶点与贴图坐标，以下为 Blender 离线渲染。实际头显亮度可能不同。</p>
<p><a href="../../../演示/NOEL-C-十二款多层尾流.mp4">十二款慢放</a>　·　<a href="HatTrails.png">十二款总览</a>　·　<a href="../../../ArtSource/output/FXVolume/Full/index.jpg">Full 版参考</a>　·　<a href="尾流开销.csv">离线开销</a></p><div class="grid">"""+''.join(card(i) for i in range(12))+"""</div></main>
<script>
const all=s=>Array.from(document.querySelectorAll(s))
for(const p of all('audio,video'))p.onplay=()=>all('audio,video').forEach(q=>{if(q!==p)q.pause()})
for(const b of all('button'))b.onclick=()=>{all('button').forEach(t=>t.setAttribute('aria-pressed',String(t===b)));for(const r of all('article')){r.hidden=!!b.dataset.filter&&r.dataset.group!==b.dataset.filter;if(r.hidden)r.querySelector('audio').pause()}}
</script></html>"""
(out/'音效与尾流.html').write_text(page,encoding='utf-8')
print('Verified 59 WAVs in both APKs, 17 previews, 5 dedicated wishes')
