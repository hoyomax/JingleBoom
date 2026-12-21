"""Present the two versions under matched lighting and camera framing."""
from PIL import Image,ImageDraw,ImageFont
from pile_verify import out,verify,sha,doc
report=verify()
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',30)
def pair(name,before,after,stacked=False):
    tiles=[Image.open(folder/(name+'.png')).convert('RGB') for folder in [out/'review',out]]
    assert tiles[0].size==tiles[1].size
    w,h=tiles[0].size;g=12
    sheet=Image.new('RGB',(w if stacked else w*2+g,2*(h+64)+g if stacked else h+64),'#0f202b')
    text=ImageDraw.Draw(sheet)
    for i,(im,label) in enumerate(zip(tiles,[before,after])):
        x,y=(0,i*(h+64+g)) if stacked else (i*(w+g),0)
        sheet.paste(im,(x,y+64))
        text.text((x+16,y+10),('V5     ' if not i else 'V6     ')+label,
            fill='#c1d2df' if i==0 else '#86e9c7',font=font)
    sheet.save(out/(name+'_compare.png'))
pair('coal','煤块与包边','圆润煤块与弧形包边')
pair('brim','原白绒帽沿','卷绒纹理与边缘短绒',True)
pair('cuff','白绒细节','白绒细节')
page="""<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8">
<meta name=viewport content="width=device-width, initial-scale=1"><title>11 圣诞袜帽 · 材质与造型</title>
<style>body{background:#0e1e29;color:#e5ecef;font:16px/1.65 system-ui;margin:24px auto;padding:0 18px;max-width:1130px}
a{color:#8bead1;margin-right:18px}h1{font-size:26px}p{color:#b9ccd5}
button{border:0;background:#253c4e;color:white;font:inherit;padding:6px 14px;border-radius:8px;cursor:pointer;margin:2px}
button[aria-pressed=true]{background:#94e6cc;color:#0b2e24}figure{margin:14px auto 0;width:fit-content;position:relative}
img{max-width:100%;display:block;max-height:66vh}#old{position:absolute;inset:0;width:100%;height:100%;clip-path:inset(0 50% 0 0)}
#edge{position:absolute;left:50%;width:1px;background:#fff;top:0;bottom:0}label{display:flex;align-items:center;gap:18px;white-space:nowrap;margin:12px auto}
input{flex:1;accent-color:#89ddc2;min-width:0}nav{display:flex;flex-wrap:wrap;gap:5px}</style>
<h1>11　圣诞袜帽　/　煤块与白绒帽沿</h1>
<nav><button data-k="coal">煤块包边</button><button data-k="brim">整圈白绒</button>
<button data-k="cuff">绒毛近景</button><button data-k="hero">整帽</button></nav>
<figure><img id="now" alt="V6"><img id="old" alt="V5"><span id="edge"></span></figure>
<label>V5 旧版<input type="range" id="seam" value="50" aria-label="前后对比">V6 新版</label>
<p>拖动滑杆查看同机位的 Blender 渲染。滑到最左侧可看完整新版。</p>
<a href="hero.png">整帽大图</a><a href="rear.png">背面</a><a href="lining.png">帽口</a><a href="coal_compare.png">煤块对比</a>
<a href="brim_compare.png">白绒对比</a><a href="11_sock.glb">GLB</a><a href="11_sock.blend">Blender 工程</a>
<script>const buttons=document.querySelectorAll('button');
for(const btn of buttons)btn.onclick=()=>{for(const b of buttons)b.setAttribute('aria-pressed',b===btn);
const url=btn.dataset.k+'.png';document.querySelector('#now').src=url;document.querySelector('#old').src='review/'+url};
buttons[0].click();
document.querySelector('#seam').oninput=e=>{const x=e.target.value;
document.querySelector('#old').style.clipPath='inset(0 '+(100-x)+'% 0 0)';document.querySelector('#edge').style.left=x+'%'};
</script></html>"""
(out/'index.html').write_text(page,encoding='utf-8')
files=['11_sock.glb','11_sock.blend','hero.png','brim.png','coal.png','cuff.png','rear.png','lining.png','brim_compare.png','coal_compare.png','cuff_compare.png','index.html','validation.json']
for file in files:
    if file.endswith('.png'):Image.open(out/file).verify()
doc(out/'ready.json',dict(name='11_sock',version='knit_v6',status='ready',ready=True,
    glb='11_sock.glb',blend='11_sock.blend',preview='hero.png',comparison='index.html',
    validation='validation.json',glb_sha256=report['glb_sha256'],triangles=report['triangles'],
    offline_only=True,files={f:sha(out/f) for f in files}))
print('READY',out)
