"""Generate static review sheets and a portable local index from the final renders."""
import sys,shutil,json,hashlib
sys.dont_write_bytecode=True
from boards import *
from audit import parse
qa=dst/'_qa'
names=['圣诞树星星','雪人礼帽','驯鹿','姜饼人','拐杖糖','冰雪','贝雷帽铃铛','礼盒','苹果糖','圣诞球','圣诞袜','烟囱']
notes=[
'金星眼周金属反射连续，重建弧形可可眉毛，保留双股灯线与拉花。',
'清理眼窝残色，保留原胡萝卜、七圈嘴部拓扑和哑光黑内层。',
'收拢额头与嘴角的折面，修复绒毛和浅色口鼻交界，重建独立红鼻与弧形眉毛。',
'重建奶油眉毛和嘴边糖霜，修复脸颊白色碎片与眼下旧贴图残留。',
'收顺糖果眉毛和眼眶，校正蝴蝶结釉面反光，保留独立透明糖浆。',
'整理眼窝的冷色过渡与绒边法线，保持透明冰块及温度计独立。',
'调整铃铛眼缘、内锤和金属粗糙度，保留两组独立眼睑。',
'按内盒、撕开的包装纸和盒盖分区烘焙，贯通金带，修整金箔蝴蝶结反射。',
'修复眼周糖衣高光和牙齿边缘，保留垂糖、虫子与两组眼部形态键。',
'清理眼窝与牙缝的红色溢色，调匀金边反射，保留汗滴和创可贴。',
'去除袜尖破口的折叠尖刺与杂色，整理绿色针织边并重建红色缝线。',
'统一积雪、砖块与靴面的粗糙度，保留双腿、雪沿与烟囱的轮廓。']
def font(px,b=True):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',px)
ink='#132631';fg='#fbf3e4';accent='#ffcb75';muted='#adc5cc'
def label(d,x,y,txt,px,fill=fg,b=True):
    d.text((x,y),txt,font=font(px,b),fill=fill,anchor='lm')
def put(im,path,x,y,size):
    with Image.open(path) as tile:im.paste(tile.convert('RGB').resize((size,size),Image.Resampling.LANCZOS),(x,y))
def proof(p,idx,size):
    canvas=Image.new('RGB',(size*2+4,size+76),ink);d=ImageDraw.Draw(canvas)
    label(d,20,37,f'{idx:02d}   {names[idx-1]}    /   精修前',24,muted)
    label(d,size+24,37,'精修后',24,accent)
    put(canvas,p/'before.png',0,76,size)
    put(canvas,p/'face.png',size+4,76,size)
    return canvas
data=json.loads((qa/'glb_checks.json').read_text())
assert len(data)==12
for i,e in enumerate(data,1):
    name=e['name'];p=dst/name
    e.update(json.loads((qa/f'check_{i:02d}.json').read_text()))
    assert all(e['matches_eye_studio_v1'].values()) and e['glb_roundtrip'] and e['blender_readback']
    assert e['glb_sha256']==hashlib.sha256((p/(name+'.glb')).read_bytes()).hexdigest()
    e['notes']=notes[i-1]
    shutil.copy2(src/name/('face.png' if i!=12 else 'hero.png'),p/'before.png')
    if i==12:shutil.copy2(p/'hero.png',p/'face.png')
    proof(p,i,840).save(p/'compare.png')
    meta,blob=parse(p/(name+'.glb'))
    # Keep a separate editable copy of precisely the maps embedded in the GLB.
    maps=p/'textures_4k';maps.mkdir(exist_ok=True)
    e['maps']=[]
    for tex in meta['images']:
        if not tex['name'].endswith('_4K'):continue
        v=meta['bufferViews'][tex['bufferView']];start=8+v.get('byteOffset',0)
        f=maps/(tex['name']+'.png');f.write_bytes(blob[start:start+v['byteLength']])
        with Image.open(f) as pic:assert pic.size==(4096,4096)
        e['maps'].append(str(f.relative_to(p)).replace(chr(92),'/'))
    (p/'finish.json').write_text(json.dumps(e,indent=2,ensure_ascii=False),encoding='utf-8')
(dst/'manifest.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
# A compact two-up comparison of each of the four reported problem areas.
focus=Image.new('RGB',(1868,1110),ink);d=ImageDraw.Draw(focus)
label(d,22,36,'圣诞礼炮    /    重点部位复查',27)
label(d,1390,36,'相同灯光与机位      ·      Blender Cycles',21,muted,False)
for j,i in enumerate([3,4,8,11]):
    pic=proof(dst/data[i-1]['name'],i,450);focus.paste(pic,(18+(j%2)*930,46+(j//2)*528))
focus.save(dst/'Compare.png')
overall=Image.new('RGB',(1808,1588),ink);d=ImageDraw.Draw(overall)
label(d,24,43,'圣诞礼炮    /    圣诞帽美术精修',30)
label(d,1513,43,'FINISH    /    02',22,accent)
for j,e in enumerate(data):
    x=18+j%4*446;y=88+j//4*498
    put(overall,dst/e['name']/'hero.png',x,y,434)
    label(d,x+6,y+462,f'{j+1:02d}',21,accent)
    label(d,x+54,y+462,names[j],22)
    label(d,x+294,y+462,f"{e['triangles']:,} 三角面",16,muted,False)
overall.save(dst/'Overview.png')
html="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>圣诞礼炮 · 圣诞帽精修对比</title><style>
body{background:#11232e;color:#faf1df;margin:auto;max-width:1440px;padding:2.8vw;font-family:system-ui,"Microsoft YaHei",sans-serif}
main{margin-top:32px}nav{display:grid;grid-template-columns:repeat(auto-fit,minmax(185px,1fr));gap:12px}
nav img{width:100%;display:block;margin-bottom:6px}a{color:#ffd08a;text-decoration:none}a:hover{text-decoration:underline}p{color:#cadadf;line-height:1.7}
section{border-top:1px solid #48616e;margin-top:46px;padding-top:12px}small{color:#b2c6cd;font-weight:400;font-size:.66em}
div{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px}figure{margin:0}figure img{width:100%;display:block}figcaption{padding:7px 0;color:#b2c6cd}span{font-size:14px;margin:0 12px}
@media(max-width:720px){nav{grid-template-columns:repeat(3,1fr)}div{grid-template-columns:1fr 1fr}figure:last-of-type{grid-column:1/3}span{display:block;margin:8px 0}}
</style><main id="top"><small>ART   /   FINISH V2</small><h1>圣诞礼炮 · 圣诞帽</h1>
<p>选择款式查看精修前后与侧面。对比基准为 Eye Studio V1 的静止姿态，采用相同的 Blender Cycles 灯光与机位。透明、反光和动态效果仍需头显确认。</p>
<p><a href="Compare.png">四款重点对比</a>　<a href="Overview.png">全款预览</a>　<a href="manifest.json">验收数据</a></p><nav>"""
cards=''
for j,e in enumerate(data):
    i=j+1;n=e['name'];name=names[j]
    html+=f'<a href="#h{i}"><img src="{n}/hero.png" alt="{name}">{i:02d}　{name}</a>'
    cards+=f'<section id="h{i}"><h2>{i:02d}　{name}　<small>{e["triangles"]:,} 三角面　·　{e["megabytes"]:.1f} MiB</small></h2><p>{notes[j]}</p><div>'
    for file,label_ in [('before','精修前'),('face','精修后'),('side','侧视')]:
        cards+=f'<figure><a href="{n}/{file}.png"><img loading="lazy" src="{n}/{file}.png" alt="{name}{label_}"></a><figcaption>{label_}</figcaption></figure>'
    cards+=f'</div><p><a href="{n}/{n}.glb" download>GLB</a>　 <a href="{n}/{n}.blend" download>Blender 工程</a>　 <a href="{n}/compare.png">原尺寸对比</a>　 <a href="{n}/hero.png">全貌</a>　'
    if i!=12:cards+=f'<a href="{n}/blink.png">原眨眼姿态</a>　'
    if i==9:cards+=f'<a href="{n}/worm.png">虫子近景</a>　'
    cards+=f'<a href="#top">回到总览 ↑</a></p></section>'
(dst/'index.html').write_text(html+'</nav>'+cards+'</main></html>',encoding='utf-8')
print('Published',len(data),'assets',sum(r['input_triangles'] for r in data),'to',sum(r['triangles'] for r in data),'tris',sum(r['megabytes'] for r in data),'MiB')
