"""Local, self-contained review page. No network or player framework."""
from gilded import *
from html.parser import HTMLParser
def build():
    cards=[]
    for j,(name,wish) in enumerate(zip(names,wishes)):
        key=f'{j+1:02}'
        cards.append(f"""<article>
        <a class="cover" href="{key}.mp4" data-start="0"><img src="{key}.jpg" alt="{name}，{wish}"><span>{key}</span></a>
        <p><strong>{name}</strong><em>{wish}</em></p>
        <div><a href="{key}.mp4" data-start="3.22">从落帽看</a><a href="{key}.png">大图</a><a href="Models/{key}.glb" download>模型 ↓</a></div></article>""")
    doc="""<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>红绳上的祝福 · XmasSpace 04</title>
    <style>
    *{box-sizing:border-box}body{margin:0;background:#080f19;color:#fbf1dc;font:16px/1.55 "Microsoft Yahei",sans-serif}
    main{max-width:1250px;margin:0 auto;padding:40px 22px 70px}
    header{border-top:2px solid #bf3336;padding-top:14px}h1{font:normal 36px/1.4 KaiTi,serif;margin:6px 0}h2{font-size:20px;margin:30px 0 16px}
    small,em{font-style:normal;color:#eac785}a{color:#c6d6e2;text-decoration:none;border-bottom:1px solid #425268;padding:5px 0}
    a:hover,a:focus-visible{color:#ffda87;border-color:currentColor}
    nav,article div{display:flex;gap:20px;flex-wrap:wrap}nav{margin:15px 0}
    section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(315px,100%),1fr));gap:18px}
    video{width:100%;max-height:69vh;background:#03070d;display:block;aspect-ratio:16/9;object-fit:contain}
    article{background:#101f30;overflow:hidden}article p{display:flex;justify-content:space-between;margin:14px 16px 4px}
    article div{padding:0 16px 18px;font-size:14px}
    .cover{padding:0;display:block;position:relative;border:none}
    .cover img{width:100%;display:block;aspect-ratio:16/9}
    .cover span{position:absolute;top:8px;left:14px;color:#fde4b4;font:14px/2 monospace}
    #shot{margin-top:12px;color:#b4c5d6}footer{margin-top:35px;color:#95a9c0;font-size:14px}
    </style><main><header><small>XMAS SPACE　 /　04　 •　 PC　 /　 60 FPS</small>
    <h1>红绳上的祝福</h1></header>
    <nav><a href="solo.mp4" data-start="0">金字特写</a><a href="overview.mp4" data-start="0">四格速览</a>
    <a href="preview.mp4" data-start="0">十二顶连播</a><a href="Models/rotation.mp4" data-start="0">轻量字模绕拍</a>
    <a href="index.jpg">全套定帧</a><a href="concept.png">金色设定稿</a><a href="Models.zip">十二套模型 ↓</a></nav>
    <video id="play" controls playsinline preload="metadata" poster="solo.png" src="solo.mp4"></video>
    <div id="shot">金字特写　 ·　 4.25 秒</div>
    <h2>十二顶帽子</h2><section>"""+''.join(cards)+"""</section>
    <h2>其他试片</h2><nav>
    <a href="../Deer/comparison.mp4" data-start="0">鹿角灯光对比</a><a href="../Deer/preview.mp4" data-start="0">鹿角柔光近景</a>
    <a href="../Lite/comparison.mp4" data-start="0">粒子轻量化对比</a>
    <a href="../Throws/preview.mp4" data-start="0">五种道具爆炸</a><a href="../Throws/orbit.mp4" data-start="0">爆炸绕拍</a>
    <a href="../Throws/index.jpg">道具定帧</a></nav>
    <footer>点击帽子图片可播放完整动画。左右对比均为左侧原版、右侧新版。字模绕拍读取导出的 GLB，使用独立的预览灯光。所有片段均为本机制作，尚未在头显上测试。</footer>
    <script>
    const player=document.getElementById("play"),title=document.getElementById("shot");
    document.querySelectorAll("a[data-start]").forEach(el=>el.addEventListener("click",e=>{
      if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
      e.preventDefault();
      const tile=el.closest("article");
      title.textContent=tile?tile.querySelector("span").textContent+"　"+tile.querySelector("strong").textContent+"　·　"+tile.querySelector("em").textContent:el.textContent;
      player.removeAttribute("poster");player.src=el.href;player.currentTime=Number(el.dataset.start);player.play().catch(()=>{});
      player.scrollIntoView({block:"center",behavior:"smooth"});
    }));
    </script></main></html>"""
    class Links(HTMLParser):
        def handle_starttag(self,tag,attrs):
            for key,v in attrs:
                if key in ('src','href','poster'):
                    assert (GD/v).is_file(),v
    Links().feed(doc)
    (GD/'select.html').write_text(doc,'utf8')
if __name__=='__main__':build()
