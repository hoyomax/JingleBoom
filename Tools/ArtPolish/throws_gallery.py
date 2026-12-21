from throws_pbr import OUT,IDS
from PIL import Image,ImageDraw,ImageFont
board=Image.new("RGB",(1416,1024),'#091b25')
draw=ImageDraw.Draw(board)
font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',28)
for i,key in enumerate(IDS):
    x=16+i%3*466
    y=16+i//3*500
    draw.rounded_rectangle((x,y,x+450,y+486),radius=25,fill='#163143')
    im=Image.open(OUT/(key+'.png')).convert('RGBA').resize((438,438),Image.Resampling.LANCZOS)
    board.paste(im,(x+6,y+2),im)
    draw.text((x+225,y+450),['雪球','金猪存钱罐','冰冻闹钟','姜饼砖','幸运煤球','圣诞火鸡'][i],font=font,fill='#f8ebcc',anchor='mm')
board.save(OUT/'Lineup.jpg',quality=96)
