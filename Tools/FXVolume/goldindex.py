"""Current screening cut, index and verification for the red-cord title version."""
from goldfilm import *
import reel,check
from PIL import ImageFont
def make():
    order=reel.stems
    reel.work=GD
    reel.OUT=GD
    reel.join([GD/(s+'.mp4') for s in order],8.2,GD/'preview.mp4',[str(GD/s) for s in order])
    # Use original PCM for the combined reels. Windows absolute stems override the relative directory.
    groups=[reel.group(j) for j in range(3)]
    reel.join(groups,8.2,GD/'overview.mp4',[str(GD/s) for s in order[::4]])
    w,h,bar=640,360,52
    sheet=Image.new('RGB',(3*w+4*12,4*(h+bar)+5*12),'#050f1d')
    face=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',22)
    label=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
    draw=ImageDraw.Draw(sheet)
    for j,s in enumerate(order):
        im=Image.open(GD/(s+'.png'))
        im=im.resize((w,h),Image.Resampling.LANCZOS)
        im.save(GD/(s+'.jpg'),quality=96,subsampling=0)
        x=12+(j%3)*(w+12);y=12+(j//3)*(h+bar+12)
        sheet.paste(im,(x,y))
        y+=h
        draw.rectangle((x,y,x+w-1,y+bar-1),fill='#111e2f')
        draw.text((x+19,y+23),s+'   '+reel.names[j],font=face,anchor='lm',fill='#f9e8be')
        draw.text((x+w-20,y+23),reel.wishes[j],font=label,anchor='rm',fill='#bfcedb')
    sheet.save(GD/'index.jpg',quality=95,subsampling=0)
    sheet.resize((1296,1138),Image.Resampling.LANCZOS).save(GD/'board.jpg',quality=93)
def verify():
    results=[]
    qa=Image.new('RGB',(256*5,144*12))
    for j,s in enumerate(reel.stems):
        report,frames=check.read_file('Gold/'+s+'.mp4',492,True)
        results.append(report)
        for x,im in enumerate(frames[6:11]):qa.paste(im,(x*256,j*144))
    qa.save(GD/'decoded.jpg',quality=95)
    for f,n,a in [('Gold/solo',255,True),('Gold/overview',1476,True),('Gold/preview',5904,True),('Deer/preview',180,False)]:
        results.append(check.read_file(f+'.mp4',n,a)[0])
    sp.run([ff,'-v','error','-nostdin','-xerror','-i',str(OUT/'Deer/comparison.mp4'),'-f','null','-'],check=True)
    (GD/'qa.json').write_text(json.dumps(results,indent=2),'utf8')
    print('PASS',len(results),sum(j['frames'] for j in results),flush=True)
if __name__=='__main__':make();verify()
