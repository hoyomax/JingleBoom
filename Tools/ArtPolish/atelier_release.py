"""Contact sheets and a self-contained local review index for all eleven revisions."""
from PIL import Image,ImageDraw,ImageFont
from atelier_check import *
import re
from zipfile import ZipFile,ZIP_STORED
titles=['','圣诞树','雪人礼帽','驯鹿','姜饼人','拐杖糖','冰晶帽','铃铛贝雷帽','弹簧礼盒','苹果糖','圣诞球','圣诞袜','烟囱']
notes=['',
'重建两支弯糖杖，用卷毛和短绒包住白边。三颗挂球分开导出，灯串坐标沿用原布局。',
'修圆雪人的轮廓与树枝，重新织出格纹帽带，保留嘴部七圈环线和哑光黑内壁。',
'整理鹿角绒面、嘴边和下巴的毛色，修圆金球并增加金属顶帽。红鼻子仍可独立驱动。',
'重新弯制手里的糖杖，修整脸颊糖霜，用立体糖针和波浪挤花装饰下沿，保留咬痕。',
'沿糖体重新铺红白条纹，理顺蝴蝶结、糖浆和小糖果人的弯头，保留悬挂结构。',
'用针织纹和卷绒分开帽身、白边和绒球。保留双层冰晶、透明冰棱及 0 至 40°C 温度计。',
'强化羊毛纹理和黄铜反光，磨圆铃口与吊环，保留两套眼睛和两组内锤。',
'沿原接点重建钢丝弹簧，调整金箔带、礼盒盖和撕开处的纸面颜色，保留盒盖与彩带。',
'让糖壳高光更连贯，补上圆角牙齿，保留嘴边拉丝、木棍、绿结及虫子的表情。',
'重新制作圆形挂环和金属收口，修整红釉上的螺旋金线，保留裂缝和交叉绷带。',
'已验收的 V6 参考款。',
'加强砖面和灰缝，修圆积雪和靴子，补出裤脚翻边的卷毛与短绒。']
featured=['','detail','detail','face','detail','hero','detail','face','detail','face','detail','coal','detail']
ink='#10232d';pale='#edeee8';mint='#95e7c2';gold='#f7c674'
def font(s):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',s)
def thumb(p,w):
    with Image.open(p) as im:return im.convert('RGB').resize((w,w),Image.Resampling.LANCZOS)
def panel(w,h,title,sub):
    board=Image.new('RGB',(w,h),ink);d=ImageDraw.Draw(board)
    d.text((23,16),title,font=font(35),fill=pale)
    d.text((w-26,26),sub,font=font(23),fill=mint,anchor='ra')
    return board,d
items=entire()
data=[];files=[];N=435;gap=14;W=4*N+5*gap
board,d=panel(W,86+3*(N+65),'圣诞礼炮    /    圣诞帽精修','11 款 V7   ·   11 号为 V6 参考')
compare,c=panel(W,86+6*(N+66),'圣诞帽    /    局部对照','每组左侧为原版，右侧为精修版')
focus,fd=panel(1410,82+3*402,'局部精修    /    选看','左为原版    ·    右为新版')
for i in range(1,13):
    j=i-1
    if i==11:folder=ROOT/'knit_v6/11_sock'
    else:folder=next(OUT.glob(f'{i:02}_*'))
    name=folder.name
    h=gap+j%4*(N+gap);y=84+j//4*(N+65)
    board.paste(thumb(folder/'hero.png',N),(h,y))
    d.text((h+3,y+N+8),f'{i:02}',font=font(25),fill=gold)
    d.text((h+53,y+N+8),titles[i]+('   ·   V6' if i==11 else ''),font=font(25),fill=pale)
    mode=featured[i]
    before=folder/('review' if i==11 else 'before')
    a=gap+j%2*(2*N+2*gap);y=81+j//2*(N+66)
    for k,base in enumerate([before,folder]):
        tile=thumb(base/(mode+'.png'),N)
        compare.paste(tile,(a+k*(N+gap//2),y))
    c.text((a+6,y+N+8),f'{i:02}    '+titles[i]+('   ·   V6 参考' if i==11 else ''),font=font(26),fill=pale)
    if i==11:continue
    info=next(r for r in items if r['name']==name)
    docdata=dict(id=f'{i:02}',label=titles[i],note=notes[i],tris=info['triangles'],mb=info['megabytes'],folder=name)
    data.append(docdata)
    thumb(folder/'hero.png',266).save(folder/'thumb.png')
    d2,dc=panel(1640,1765,f'{i:02}    {titles[i]}','前后对照    /    V7')
    for k,m in enumerate([mode,'hero' if mode!='hero' else 'face']):
        for l,p in enumerate((before,folder)):
            x=12+l*814;z=80+842*k
            d2.paste(thumb(p/(m+'.png'),802),(x,z))
            dc.text((x+3,z+803),'精修前' if l==0 else '精修后',font=font(22),fill=mint if l else pale)
    d2.save(folder/'compare.png',compress_level=3)
    if i in (1,4,10):
        z=80+[4,10,1].index(i)*402
        for k,p in enumerate((before,folder)):focus.paste(thumb(p/'detail.png',389),(18+k*396,z))
        fd.text((846,z+127),f'{i:02}   '+titles[i],font=font(35),fill=gold)
        fd.text((846,z+195),{4:'弧形糖杖与糖霜',10:'圆形吊环与金属收口',1:'卷绒白边与分离挂球'}[i],font=font(28),fill=pale)
    pack=[folder/(name+ext) for ext in ['.glb','.blend']]+[folder/x for x in ('hero.png','face.png','detail.png','rear.png','compare.png','validation.json')]
    if i==1:pack.extend([folder/'layout.json',*sorted(folder.glob('ball*.glb'))])
    if i==6:pack.append(folder/'thermo.json')
    if i==2:pack.append(folder/'mouth_loops.json')
    digest={f.name:sha(f) for f in pack}
    ready=dict(status='ready',ready=True,name=name,version='atelier_v7',glb=name+'.glb',blend=name+'.blend',preview='hero.png',comparison='compare.png',validation='validation.json',triangles=info['triangles'],glb_sha256=info['glb_sha256'],files=digest,offline_only=True)
    doc(folder/'ready.json',ready)
    files.extend([f for f in pack if f.suffix in ('.glb','.json')]);files.append(folder/'ready.json')
board.save(OUT/'Overview.png',compress_level=4)
compare.save(OUT/'Details.png',compress_level=3)
focus.save(OUT/'Highlights.png',compress_level=3)
template=Path(__file__).with_name('atelier_gallery.html').read_text(encoding='utf-8')
page=template.replace('__DATA__',json.dumps(data,ensure_ascii=False))
(OUT/'index.html').write_text(page,encoding='utf-8')
doc(OUT/'manifest.json',items)
md=['# 圣诞帽美术 V7','', '交付 01 至 10 和 12 共十一款。11 号圣诞袜保留在 knit_v6。','',
'主模型是单蒙皮、12 骨，坐标延用各自的美术源文件。01 同目录保留三颗独立挂球与 layout.json。06 的 thermo.json 上限为 40°C，36°C 目标由运行端驱动。03 红鼻仍使用 MAT_RubyNose。02 保留原嘴部环线。12 原本无眨眼。',
'','此次改了拓扑，旧版本按顶点序号记录的运动修正或碰撞表需重新映射。美术资源未替换应用资源，动态与设备性能仍需另验。', '',
'| 款式 | 原三角面 | 新三角面 | 主文件 MiB |','|---|---:|---:|---:|']
for m in items:md.append('| {} | {:,} | {:,} | {:.2f} |'.format(m['name'],m['previous_triangles'],m['triangles'],m['megabytes']))
(OUT/'HANDOFF.md').write_text('\n'.join(md),encoding='utf-8')
with ZipFile(OUT/'Hats_V7_GLB.zip','w',compression=ZIP_STORED) as z:
    for p in files+[OUT/'manifest.json',OUT/'HANDOFF.md']:z.write(p,p.relative_to(OUT).as_posix())
with ZipFile(OUT/'Hats_V7_GLB.zip') as z:assert z.testzip() is None
for n in ['Overview','Details','Highlights']:Image.open(OUT/(n+'.png')).verify()
doc(OUT/'ready.json',dict(status='ready',ready=True,models=len(data),ids=[z['id'] for z in data],index='index.html',preview='Overview.png',manifest='manifest.json',archive='Hats_V7_GLB.zip',sha256=sha(OUT/'Hats_V7_GLB.zip'),runtime_tested=False))
print('READY',len(data),flush=True)
