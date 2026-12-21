from pathlib import Path
import base64,json
P=Path(__file__).resolve().parent
D=P.parents[1]/"output/GiftPile/LeftDeck"
def read(p):return p.read_text(encoding='utf-8-sig')
intro="""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>圣诞礼物工坊 · 左手双层轮盘</title>
<style>
*{box-sizing:border-box}body{margin:0;height:100vh;color:#f0fcfb;background:radial-gradient(ellipse 73% 89% at 48% 43%,#1d5066,#0b2a40 56%,#061723);overflow:hidden;font:15px/1.55 "Microsoft YaHei UI",sans-serif;user-select:none}
canvas{position:absolute;inset:0;width:100vw;height:100vh;touch-action:none;cursor:crosshair}
header,footer{position:absolute;display:flex;align-items:center;pointer-events:none;left:3.3vw;right:3.3vw;justify-content:space-between}
header{top:4.2vh;left:49%;letter-spacing:.12em;font-size:clamp(12px,1.65vw,23px);text-shadow:0 1px 12px #031023}
small{color:#c7dbe3;display:block;font-size:.56em;letter-spacing:.19em}
#state{color:#ffe1a6;font-size:.77em;letter-spacing:.06em}
footer{bottom:3.8vh;gap:14px;font-size:clamp(10px,1.02vw,16px)}
button{background:#092a3bbd;border:1px solid #d5fff943;color:inherit;padding:8px 15px;border-radius:24px;margin-left:6px;cursor:pointer;font:inherit}
button:hover,#play{background:#a1f1e5;color:#092534}
nav{white-space:nowrap;pointer-events:auto}#help{color:#d7eef4;text-shadow:0 1px 5px #092430}#help b{color:#f6d895}
</style></head><body><canvas></canvas>
<header><div>圣诞礼物工坊<small>双层轮盘 · 离线交互预演 · HOYO-BooM</small></div><div id="state">载入中</div></header>
<footer><span><span id="help" hidden><b>横移</b> 拨轮　<b>按住左键</b> 捏取　<b>滚轮</b> 转动物品　<b>松开</b> 回架或装填　<b>点击</b> 发射钮　<b>Shift</b> 瞄准</span></span><nav><button id="sound">打开原声</button><button id="demo">重播</button><button id="pause">暂停</button><button id="play">亲手试试</button></nav></footer>
<script>const DATA={track:"""
sounds={w.stem[3:]:base64.b64encode(w.read_bytes()).decode() for w in (P.parents[1]/'app/src/main/res/raw').glob('jb_*.wav')}
(D/'ChristmasDeck.html').write_text(intro+read(D/'track.json')+',geom:'+read(D/'geometry.json')+'};\n'+read(P/'deck.js')+'\n'+("const SOURCE='"+base64.b64encode((P.parents[1]/'app/src/main/assets/launcher/HOYO-BooM.glb').read_bytes()).decode()+"';\n")+read(P/'deck_player.js').replace('/*PBR*/',read(P/'deck_pbr.glsl')).replace('/*ORIGINAL*/',read(P/'deck_gltf.js'))+'\nconst soundData='+json.dumps(sounds)+';\n'+read(P/'deck_events.js')+'\n</script></body></html>',encoding='utf8')

