from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys,hashlib
root=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon'
p=root/'knit_v5/11_sock';rev=p/'review'
font='C:/Windows/Fonts/msyh.ttc'
def contact(board,rows,cols,s=530):
    gap=16;lh=56
    im=Image.new('RGB',((s+gap)*cols+gap,(s+lh+gap)*len(rows)+gap),'#101e2a')
    dr=ImageDraw.Draw(im);t=ImageFont.truetype(font,22 if s<660 else 30)
    for i,row in enumerate(rows):
        for j,(file,label) in enumerate(row):
            a,b=gap+j*(s+gap),gap+i*(s+lh+gap)
            dr.text((a+6,b+6),label,font=t,fill='#edfaf6' if j else '#c7d8dd')
            im.paste(Image.open(file).resize((s,s),Image.Resampling.LANCZOS),(a,b+lh))
    im.save(p/(board+'.png'))
turns=[('front','正面'),('left','补丁侧'),('rear','背面'),('right','袜尖侧'),('above','俯视'),('lining','帽口')]
details=[('cane','红白糖杖'),('patch','拼布补丁'),('coal','煤块破口'),('cuff','白绒帽沿'),('back','背部针织'),('lining','帽口内侧')]
contact('views',[[ (p/(x+'.png'),t) for x,t in row] for row in (turns[:3],turns[3:])],3)
def comparison(items):
    return [[(rev/(x+'.png'),t+'  /  上一版'),(p/(x+'.png'),t+'  /  本次修复')] for x,t in items]
contact('candy_compare',comparison(details[:1]),2,830)
contact('compare',comparison(details[:3]),2,680)
contact('fabric',comparison(details[3:]),2,640)
contact('toe',[[(p/'face.png','睁眼'),(p/'blink.png','闭眼')]],2)
print('CONTACTS OK')
