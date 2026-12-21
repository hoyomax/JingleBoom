"""Build a standalone chapter viewer using the exact motion audit and release assets."""
from pathlib import Path
import json,html,hashlib

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output'/'HatLab'
SRC=ROOT/'output'/'HatMotion'
hats=json.loads((SRC/'sources.json').read_text(encoding='utf8'))['hats']
names='圣诞树星星帽 融雪人礼帽 驯鹿毛绒帽 姜饼人糖霜帽 拐杖糖蝴蝶结帽 冰雪冰晶帽 铃铛贝雷帽 弹簧礼盒帽 苹果糖帽 圣诞球帽 圣诞袜帽 圣诞烟囱帽'.split()
controls=[]
for i,m in enumerate(hats):
    p=ROOT/m['path']
    assert hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256'], f'Refresh animation for {p}'
    ref='../'+p.relative_to(ROOT/'output').as_posix()
    image="face.png" if (p.parent/'face.png').exists() else 'hero.png'
    controls.append(f'''<button data-at="{i*6}" data-ref="{html.escape(ref)}"><img alt="" src="{ref.rsplit('/',1)[0]}/{image}"><span>{names[i]}</span><small>{i*6//60:02d}:{i*6%60:02d}</small></button>''')
body='''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>圣诞帽 · 动作回放</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1500px;background:#081925;color:#f2f8fb;font:16px/1.5 "Microsoft YaHei",sans-serif;padding:3vh 3vw}
header,footer,aside{display:flex;gap:1.2em;align-items:center;flex-wrap:wrap}
header{justify-content:space-between}h1{font-size:clamp(18px,2.5vw,29px);margin:.35em 0}
small,p,header span{font-size:14px;color:#9dbbc8}main{display:grid;grid-template-columns:1fr 300px;gap:20px;margin-top:22px}
section{min-width:0}video{width:100%;border-radius:14px;display:block;aspect-ratio:16/9;background:#000}
nav{display:grid;gap:5px;align-content:start;overflow-y:auto;max-height:78vh;padding-right:6px;scrollbar-color:#406173 transparent}
button,select{display:flex;align-items:center;gap:12px;color:inherit;padding:6px 12px;background:#112b3c;border-radius:10px;border:1px solid transparent;cursor:pointer;font:inherit}
button{font-size:15px}button small{margin-left:auto;font-variant-numeric:tabular-nums}
button img{height:40px;width:43px;object-fit:cover;border-radius:6px}
button:hover{background:#224558}button[aria-current=true]{border-color:#fac376;background:#2d3e42;color:#ffd596}
aside{margin-top:20px}aside button{font-size:14px}label{display:flex;gap:.4em;align-items:center;font-size:14px}
a{color:#94dcdb;text-underline-offset:4px;font-size:14px}footer{border-top:1px solid #254050;margin-top:20px;padding-top:12px}
#num{color:#ffd596;font-weight:bold}#which{font-size:19px}
@media(max-width:950px){main{grid-template-columns:1fr}nav{max-height:none;grid-template-columns:repeat(auto-fit,minmax(205px,1fr))}}
</style>
<header><h1>圣诞礼炮 · 圣诞帽动作回放</h1><span>离线物理测试　/　12 款　/　72 秒</span></header>
<main><section>
<video id="v" controls playsinline preload="metadata" src="XmasSpace_12_Hats.mp4"></video>
<aside><span id="num"></span><strong id="which"></strong><label><input id="loop" type="checkbox">单款循环</label>
<select id="speed" aria-label="速度"><option value="1">正常速度</option><option value=".5">0.5 倍速</option><option value=".25">0.25 倍速</option></select></aside>
<aside><button data-t=".55">捏取</button><button data-t="1.4">甩投</button><button data-t="1.95">落头</button><button data-t="2.65">左右晃动</button></aside>
<p>每款 6 秒。手势和测试人物由程序驱动，帽子使用游戏模拟轨迹及离线骨骼校正。真人头显追踪需单独验证。</p>
<footer><a id="mesh">当前模型 GLB</a><a id="face">查看模型细节</a><a href="../HatMotion/QA.md">穿模检查记录</a><a href="XmasSpace_12_Hats.mp4">完整视频</a></footer>
</section><nav>'''+''.join(controls)+'''</nav></main>
<script>
const $=s=>document.querySelector(s),video=$('video'),cards=[...document.querySelectorAll('nav button')];
let active=-1;
function select(i){
 if(i===active)return;
 active=i;
 cards.forEach((b,j)=>b.setAttribute('aria-current',j===i));
 $('#num').textContent=String(i+1).padStart(2,'0')+' / 12';
 $('#which').textContent=cards[i].querySelector('span').textContent;
 $('#mesh').href=cards[i].dataset.ref;
 $('#face').href=cards[i].querySelector('img').src;
}
function jump(t){video.currentTime=t;video.play()}
cards.forEach((b,i)=>b.onclick=()=>{select(i);jump(i*6)});
document.querySelectorAll('[data-t]').forEach(b=>b.onclick=()=>jump(active*6+Number(b.dataset.t)));
$('#speed').onchange=e=>video.playbackRate=Number(e.target.value);
video.onseeking=()=>select(Math.min(11,Math.floor(video.currentTime/6)));
function tick(){
 if(!video.seeking&&$('#loop').checked&&video.currentTime>=(active+1)*6-.01)jump(active*6);
 else if(!video.seeking&&!$('#loop').checked)select(Math.min(11,Math.floor(video.currentTime/6)));
 requestAnimationFrame(tick)
}
select(0);tick()
</script></html>'''
(OUT/'index.html').write_text(body,encoding='utf8')

