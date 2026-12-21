"""Lay out a local four-way comparison. The source WebPs are copied byte-for-byte."""
from pathlib import Path
import hashlib,json,shutil,sys,base64
from PIL import Image, ImageDraw, ImageFont
here=Path(__file__).resolve().parent
out=here.parents[1]/'output/FX04'
images=out/'V9'
images.mkdir(parents=True,exist_ok=True)
jobs="""9d0d8179-d290-402d-a04c-cc3c74f73712
26e86bf1-b356-4b7b-b3cd-1c8d317e61ee
089dd351-453b-45c8-9e34-05078d943ea0
4e4833ee-c830-4de3-af1a-34445da9e0ef
0f8cde44-618c-4894-ac17-b5307f84010a
b7e16044-6eb3-4938-be7c-8d3490517356
3f6a8c64-8e64-48ed-b452-8ce3bdc6a887
70cb1d7f-2851-4844-9ce2-1cdbcd22c927
845ee0b0-0f79-4624-bcd0-8a994a3010de
2cf5c1d3-d4f6-409d-a1e0-ff094e96df10
a93b04d6-d54f-47d8-a984-11e6ef0a5092
995a45d5-98f6-4bdd-b4ca-6ca4300c83ba""".split()
names='圣诞树 雪人 驯鹿 姜饼人 拐杖糖 冰晶温度计 铃铛贝雷 弹簧礼盒 苹果糖 圣诞球 圣诞袜 圣诞烟囱'.split()
titles='鎏金星愿 极光初雪 飞跃鹿迹 香草糖霜 薄荷旋涡 冰火棱镜 金铃乐章 惊喜彩爆 苹果蜜糖 琉璃星环 满载糖果 炉火冲天'.split()
alpha='ABCD'
for fn in sys.argv[1:]:
    for entry in json.loads(Path(fn).read_text(encoding='utf8'))['assets']:
        job=entry['url'].split('/')[3]
        i=jobs.index(job)+1
        letter=alpha[int(entry['name'][2])]
        shutil.copyfile(entry['path'],images/f'{i:02}{letter}.webp')
records=[]
seen=set()
for i,j in enumerate(jobs):
    pics=[]
    for n,ch in enumerate(alpha):
        file=images/f'{i+1:02}{ch}.webp'
        stamp=hashlib.sha256(file.read_bytes()).hexdigest()
        assert stamp not in seen
        seen.add(stamp)
        with Image.open(file) as im:
            im.load()
            assert im.width>1000 and im.height>=640
        pics.append(dict(id=file.stem,url=f'https://www.midjourney.com/jobs/{j}?index={n}',file='V9/'+file.name))
    records.append(dict(name=names[i],title=titles[i],pics=pics))
print(len(seen),'unique valid previews')
(out/'V9.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
font=lambda size:ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',size)
def board(indexes,w,cols,filename):
    h=int(w*640/1141)
    row=h*(4//cols)+88
    im=Image.new('RGB',((w+14)*cols+48,row*len(indexes)+30),'#081119')
    d=ImageDraw.Draw(im)
    for y,i in enumerate(indexes):
        top=20+y*row
        d.text((30,top),f'{i+1:02}   {names[i]}',font=font(29),fill='#ffe3a8')
        d.text((im.width-36,top+4),titles[i]+'    /    V9',font=font(22),fill='#afc4ce',anchor='ra')
        for k,a in enumerate(alpha):
            x=30+(k%cols)*(w+14)
            b=top+53+(k//cols)*(h+12)
            with Image.open(images/f'{i+1:02}{a}.webp') as p:
                im.paste(p.resize((w,h),Image.Resampling.LANCZOS),(x,b))
            d.rounded_rectangle((x+10,b+10,x+63,b+45),radius=9,fill='#111927',outline='#7f8484')
            d.text((x+36,b+26),a,anchor='mm',font=font(22),fill='#fff6de')
    im.save(out/filename, quality=94,subsampling=0)
for i in range(12):board([i],792,2,f'V9/{i+1:02}.jpg')
for i in range(3):board(range(i*4,i*4+4),440,4,f'sheet{i+1}.jpg')
board([0,1],370,4,'first8.jpg')
choice='BDDBADBCBDBD'
approved=[dict(name=x['name'],title=x['title'],**x['pics'][alpha.index(s)]) for x,s in zip(records,choice,strict=True)]
(out/'chosen.json').write_text(json.dumps(approved,ensure_ascii=False,indent=2),encoding='utf8')
grid=Image.new('RGB',(1596,1416),'#080f19')
pen=ImageDraw.Draw(grid)
for k,item in enumerate(approved):
    left=20+k%3*524
    top=20+k//3*348
    with Image.open(out/item['file']) as p:
        grid.paste(p.resize((508,285),Image.Resampling.LANCZOS),(left,top))
    pen.text((left+2,top+294),item['id']+'　'+item['name'],font=font(23),fill='#ffe3a8')
    pen.text((left+505,top+297),item['title'],font=font(19),fill='#acc2d9',anchor='ra')
grid.save(out/'chosen.jpg',quality=96,subsampling=0)
if (here/'select.html').exists():
    page=(here/'select.html').read_text(encoding='utf8').replace('Array(12).fill(null)',str([alpha.index(c) for c in choice])).replace('sets-1','sets-2')
    for row in records:
        for pic in row['pics']:
            pic['src']='data:image/webp;base64,'+base64.b64encode((out/pic['file']).read_bytes()).decode('ascii')
    (out/'select.html').write_text(page.replace('/*RECORDS*/',json.dumps(records,ensure_ascii=False)),encoding='utf8')
