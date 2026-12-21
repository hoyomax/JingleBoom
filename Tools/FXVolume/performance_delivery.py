"""Offline player, poster and reproducible PC source drop for the combined performance."""
from wear_motion import *
from feast import RETAKE
from handoff import archive
from html.parser import HTMLParser
def gallery():
    poster=Image.new('RGB',(1608,450),'#040b16')
    for j,(n,q) in enumerate([(4,118),(5,134)]):
        im=Image.open(RETAKE/f'{n:02}-{q}.png')
        im.resize((960,540),Image.Resampling.LANCZOS).save(RETAKE/f'hero_{n}.jpg',quality=96,subsampling=0)
        poster.paste(im.resize((800,450),Image.Resampling.LANCZOS),(j*808,0))
    poster.save(RETAKE/'pair.jpg',quality=97,subsampling=0)
    desc=['树尖回弹与三颗挂球','雪人点头，底部积雪贴合','鹿角轻晃与追逐灯光','姜饼弯腰与糖杖甩动','小糖人在杖尖挣扎','绒球轻弹，温度上升',
          '贝雷帽变形与双铃摇摆','盒盖弹跳与纸屑飘动','小虫从苹果上探头','金环跟随球身回摆','袜尖卷回，拖慢半拍','靴子蹬起积雪']
    cards=[]
    for i in range(12):
        s=f'{i+1:02}'
        cards.append(f'<article><a href="{s}.mp4" data-t="0"><img src="{s}-503.jpg" alt="{names[i]}"></a><h3>{s}　{names[i]} <b>{wishes[i]}</b></h3><p>{desc[i]}</p><nav><a href="{s}.mp4" data-t="0">整段</a><a href="{s}.mp4" data-t="3.18">落帽</a><a href="{s}.mp4" data-t="7.74">转头与点头</a></nav></article>')
    doc="""<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>圣诞帽的秘密 · 动作与特效合片</title><style>
    *{box-sizing:border-box}body{font:16px/1.5 "Microsoft YaHei",sans-serif;background:#070e17;color:#ffefd0;margin:0}
    main{max-width:1320px;margin:auto;padding:32px 22px 64px}h1{font:normal 38px/1.45 KaiTi,serif;margin:8px 0}h2{font-size:21px;margin:36px 0 12px}
    header{border-top:2px solid #a5283b;padding:18px 0 12px}small,b{font-weight:normal;color:#f3c573}
    p,footer{color:#b7c6cf}video{width:100%;aspect-ratio:16/9;display:block;background:#030a13;max-height:69vh}
    article{background:#111e2d}h3,article nav,article p{margin:10px 16px}article nav{padding-bottom:12px}b{float:right;font-size:15px}
    section{display:grid;gap:19px;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr))}
    nav{display:flex;gap:18px;flex-wrap:wrap;margin:10px 0}a{color:#d3e0ec;text-decoration:underline;text-decoration-thickness:1px;text-decoration-color:#485a72;text-underline-offset:4px}
    a:hover,a:focus-visible{color:#ffcb7c}img{display:block;width:100%}footer{margin-top:32px;font-size:14px}
    </style><main><header><small>XMAS SPACE　　 04　　 1080p  /  60 fps</small><h1>圣诞帽的秘密</h1>
    <nav><a href="preview.mp4" data-t="0">12 顶完整连播</a><a href="overview.mp4" data-t="0">四格速览</a><a href="motion.mp4" data-t="0">只看佩戴动作</a><a href="index.jpg">全套动作分镜</a></nav>
    <nav><a href="../Throws/V2/preview.mp4" data-t="0">两件重做道具</a><a href="../Throws/V2/04.mp4" data-t="0">姜饼砖</a><a href="../Throws/V2/05.mp4" data-t="0">圣诞火鸡</a><a href="../Throws/V2/orbit.mp4" data-t="0">爆炸绕拍</a><a href="../Throws/V2/all.mp4" data-t="0">五种道具连播</a></nav></header>
    <video id="screen" src="preview.mp4" controls playsinline preload="metadata" poster="01-315.jpg"></video>
    <p id="now">12 顶完整连播　·　每顶 10.6 秒</p>
    <h2>单独查看</h2><section>"""+''.join(cards)+"""</section>
    <footer>本地 PC 样片。影片使用项目动作数据和独立物理解算，演员为预览角色。道具在第 1.50 秒命中，四格版按左上、右上、左下、右下排列。</footer>
    <script>
    const movie=document.getElementById('screen'),now=document.getElementById('now');
    document.querySelectorAll('[data-t]').forEach(a=>a.addEventListener('click',e=>{
      if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
      e.preventDefault();
      const tile=a.closest('article');
      now.textContent=tile?tile.querySelector('h3').textContent+'　·　'+(a.textContent||'整段'):a.textContent;
      movie.removeAttribute('poster');movie.src=a.href;movie.currentTime=Number(a.dataset.t);
      movie.play().catch(()=>{});movie.scrollIntoView({block:'center',behavior:'smooth'});
    }));
    </script></main></html>"""
    class Links(HTMLParser):
        def handle_starttag(self,tag,attrs):
            for k,v in attrs:
                if k in ('src','href','poster'):assert (LIVE/v).is_file(),v
    Links().feed(doc)
    (LIVE/'select.html').write_text(doc,encoding='utf8')
def main():
    gallery()
    hat=json.loads((LIVE/'qa.json').read_text());throw=json.loads((RETAKE/'qa.json').read_text())
    assert len(hat)==15 and len(throw)==7
    assert max(x['frame_boundary'] for x in hat[:12])<1.
    files=[]
    for folder in [HERE,OUT/'deps']:
        files.extend(p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc')
    files+=list(LIVE.glob('*.npz'))+list(LIVE.glob('*.csv'))+[LIVE/'qa.json',RETAKE/'qa.json']
    archive(OUT/'FX04-Performance-source.zip',[(p,p.relative_to(ROOT)) for p in files])
    print('PASS',sum(x['frames'] for x in hat+throw),flush=True)
if __name__=='__main__':main()
