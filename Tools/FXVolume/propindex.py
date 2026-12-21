"""Assemble the 5 prop films and verify actual streams."""
from propfilms import *
from check import read_file
from reel import join
def main():
    # Keep source H264 streams, mixing only original PCM.
    files=[TD/f'{j:02}.mp4' for j in range(1,6)]
    listing=TD/'inputs.ffconcat'
    listing.write_text('ffconcat version 1.0\n'+''.join(f"file '{p.as_posix()}'\nduration 3.800000\n" for p in files),encoding='utf8')
    audio=TD/'all.wav'
    with wave.open(str(audio),'wb') as f:
        f.setparams((2,2,48000,0,'NONE','not compressed'))
        for p in files:
            with wave.open(str(p.with_suffix('.wav')),'rb') as g:f.writeframes(g.readframes(g.getnframes()))
    sp.run([ff,'-y','-v','error','-itsoffset','-0.021333333','-f','concat','-safe','0','-i',str(listing),'-i',str(audio),
        '-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','faststart',str(TD/'preview.mp4')],check=True)
    join([TD/'orbit'/p.name for p in files],2.7,TD/'orbit.mp4')
    board=Image.new('RGB',(1616,5*324+8),'#05121d')
    pen=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',24)
    sm=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
    reports=[]
    qa=Image.new('RGB',(256*7,144*5))
    for j,p in enumerate(files):
        x=8;y=j*324+8
        pen.text((x+19,y+27),f'{j+1:02}   {prop_names[j]}',font=font,anchor='lm',fill='#ffdd9e')
        pen.text((x+250,y+27),prop_titles[j],font=sm,anchor='lm',fill='#c8d8e8')
        for k,fr in enumerate([18,95,123,144]):
            w=448 if k==0 else 512
            if k==3:continue
            img=Image.open(TD/(p.stem+f'-{fr}.png'))
            img=img.resize((528,297),Image.Resampling.LANCZOS)
            board.paste(img.crop((0,18,528,279)),(x+k*536,y+53))
        rec,ims=read_file('Throws/'+p.name,COUNT,True)
        reports.append(rec)
        for i,im in enumerate(ims[:7]):qa.paste(im,(256*i,j*144))
        reports.append(read_file('Throws/orbit/'+p.name,162,False)[0])
    board.save(TD/'index.jpg',quality=96,subsampling=0)
    qa.save(TD/'decoded.jpg',quality=94)
    reports.append(read_file('Throws/preview.mp4',5*COUNT,True)[0])
    reports.append(read_file('Throws/orbit.mp4',810,False)[0])
    (TD/'qa.json').write_text(json.dumps(reports,indent=2),encoding='utf8')
    print('PASS',len(reports))
if __name__=='__main__':main()
