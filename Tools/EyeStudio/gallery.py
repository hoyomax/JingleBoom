"""Build an offline, one-model-per-row review with an A/B switch and slow playback."""
from pathlib import Path
import json
from html import escape
d=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon/eye_studio_v1'
names=['树梢的星星','融化雪人','困倦驯鹿','姜饼人','拐杖糖','冰雪毛帽','双铃铛','弹簧礼盒','苹果糖','圣诞球','圣诞袜','烟囱']
notes=['金色眼皮随星星一起倾斜，保留红色旋涡瞳孔。','两只眼睛略有大小差，视线落向胡萝卜尖。','上眼睑下垂，慢慢闭上，再费力地睁开。','焦糖色虹膜配合高低眉，短促地眨两次眼。','糖果小人沿用红白旋涡，眼睑呼应糖衣的颜色。','冷蓝眼缘衔接毛线眉，保留向内收的眼神。','两只铃铛各自眨眼，金色眼皮跟随各自的吊点。','上眼睑向中心压低，保留从包装盒里瞪人的神情。','苹果盯着鼻尖，小虫按自己的节奏眨眼。','琥珀色虹膜向中间靠，球面漆层保留宽高光。','从袜尖的破洞里探出一对蓝眼睛，双眨后停顿。','保留倒栽的双腿和原有剪影，调整积雪、砖面及靴子的材质响应。']
stats=json.loads((d/'manifest.json').read_text())
html="""<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>圣诞礼炮 · 眼神与眨眼</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0c141a;color:#f4ede0;font:16px/1.65 "Microsoft YaHei",sans-serif}
main,nav>div{width:min(1080px,92vw);margin:auto}header{padding:62px 0 26px}small,b{font:600 13px/1.4 Consolas,monospace;color:#f2ba77;letter-spacing:.14em}h1,h2,p{margin:0}h1{font:600 clamp(34px,5.2vw,66px)/1.6 SimSun,serif}
h2{font:600 32px/1.6 SimSun,serif;margin:9px 0}p{color:#bdd0d5}video,img{display:block;width:100%;height:auto;border-radius:8px}
nav{background:#0c141af5;position:sticky;z-index:5;top:0;border-bottom:1px solid #30404b}
nav>div,.controls,.links{display:flex;align-items:center;gap:7px;flex-wrap:wrap}nav>div{padding:12px 0;flex-wrap:nowrap;overflow:auto}
a,button,select{color:inherit;font:inherit;text-decoration:none;border:1px solid #3c4b56;border-radius:6px;background:#13212b;padding:7px 12px;cursor:pointer;white-space:nowrap;font-size:14px}button.active,a:hover,button:hover{background:#f8c37c;color:#13212b;border-color:#f8c37c}
section{display:grid;grid-template-columns:1.28fr 1fr;align-items:center;gap:34px;scroll-margin:66px;padding:42px 0;border-bottom:1px solid #30404b}
aside{min-width:0}.controls{margin:16px 0 10px}.links{margin:12px 0 0}strong{color:#ffcf92}figure{margin:0}.caps{font-size:13px;color:#99b0bc;margin:10px 0}.film{margin:20px 0 24px}.film video{background:#182f40}footer{padding:32px 0 60px;color:#9db5bb}
@media(max-width:760px){section{grid-template-columns:1fr;gap:14px}header{padding-top:25px}nav>div{gap:6px}h2{font-size:27px}}
</style>
<main id="top"><header><small>XMAS SPACE &nbsp; / &nbsp; 01  —  12</small><h1>圣诞帽的眼神与眨眼</h1><p>《圣诞礼炮》　12 款帽子 · 13 对眼睛 · 30 帧 / 秒</p></header>
<video controls autoplay muted playsinline loop src="Blink.mp4" poster="Blink.png"></video>
<p class="caps">从左至右为 01–08、苹果、小虫、圣诞球、圣诞袜。视频来自导出 GLB 的回读渲染。各窗错开播放，便于观察不同表情。</p></main>
<nav><div><a href="#top">总览</a>"""
for i in range(1,13):html+=f'<a href="#p{i}">{i:02d}</a>'
html+='</div></nav><main>'
for i,rec in enumerate(stats,1):
    tag=rec['name']
    def file(s):
        assert (d/tag/s).is_file(),str(d/tag/s)
        return tag+'/'+s
    def button(s,t,active=False):
        cls=' class="active"' if active else ''
        return f'<button data-src="{file(s)}"{cls}>{t}</button>'
    main='face.png' if i<12 else 'hero.png'
    html+=f'<section id="p{i}"><figure><a class="zoom" href="{file(main)}" target="_blank"><img class="still" loading="lazy" src="{file(main)}" alt="{names[i-1]}精修"></a><div class="controls">'
    html+=button('before.png','原版')+button(main,'精修',True)
    if i<12:html+=button('blink.png','闭眼')+button('side.png','侧面')+button('hero.png','整帽')
    if i==9:html+=button('worm_before.png','小虫原版')+button('worm.png','小虫精修')
    html+=f'</div><p class="caps">点图看大图　·　原版与精修采用相同机位和布光</p></figure><aside><small>{i:02d} / 12</small><h2>{names[i-1]}</h2><p>{notes[i-1]}</p>'
    if i!=12:
        html+='<div class="film">'
        for m in (['face','worm'] if i==9 else ['face']):
            html+=f'<video controls muted playsinline loop preload="metadata" src="{file(m+".mp4")}"></video>'
        html+='<div class="controls"><button class="active" data-speed="1">原速</button><button data-speed=".25">¼ 速</button></div></div>'
    html+=f'<p class="caps">{rec["triangles"]:,} 三角面　·　12 骨　·　{rec["megabytes"]} MiB</p><div class="links"><a href="{file(tag+".blend")}" download>Blender 工程</a><a href="{file(tag+".glb")}" download>GLB 模型</a></div></aside></section>'
html+="""
<footer>动画通过网格形态键驱动。双铃铛和苹果糖各有两套独立眼睑。烟囱没有角色面部，仅调整材质。预览未经过 PICO 头显实测。</footer></main>
<script>
document.querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>{
const card=b.closest('section');b.parentNode.querySelectorAll('button').forEach(s=>s.classList.toggle('active',s===b));
if(b.dataset.src){card.querySelector('.still').src=b.dataset.src;card.querySelector('.zoom').href=b.dataset.src}
else card.querySelectorAll('video').forEach(v=>{v.playbackRate=Number(b.dataset.speed);v.play().catch(()=>{})})
}));
const watch=new IntersectionObserver(list=>list.forEach(e=>{const v=e.target;if(e.intersectionRatio>.32){v.play().catch(()=>{})}else{v.pause()}}),{threshold:[0,.32,.75]});
document.querySelectorAll('video').forEach(v=>watch.observe(v))
</script></html>"""
(d/'index.html').write_text(html,encoding='utf-8')

