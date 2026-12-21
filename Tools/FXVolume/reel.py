"""Assemble offline screening material strictly from the completed 3-D renders."""
from produce import *
from PIL import ImageFont
import wave
from itertools import chain

labels='鎏金星屑 极光初雪 飞跃鹿迹 香草糖霜 薄荷旋涡 冰火棱镜 金铃乐章 惊喜彩爆 苹果蜜糖 琉璃星环 满袋糖果 炉火流云'.split()
stems=[f'{n:02}' for n in range(1,13)]
work=OUT/'review'
work.mkdir(exist_ok=True)
def run(args):
    sp.run([ff,'-y','-v','error','-nostdin','-xerror',*map(str,args)],check=True,cwd=OUT)

def join(paths,duration,outname,music=False):
    listing=work/(Path(outname).stem+'.ffconcat')
    listing.write_text('ffconcat version 1.0\n'+''.join(f"file '{p.as_posix()}'\nduration {duration:.6f}\n" for p in paths),encoding='utf-8')
    args=(['-itsoffset','-0.021333333'] if music else [])+['-f','concat','-safe','0','-i',listing]
    if music:
        # Append the original 48 kHz PCM masters to eliminate AAC priming at cuts.
        audio=work/(Path(outname).stem+'.wav')
        with wave.open(str(audio),'wb') as f:
            f.setparams((2,2,48000,0,'NONE','not compressed'))
            for st in (stems if music is True else music):
                with wave.open(str(OUT/'audio'/(st+'.wav')),'rb') as g:f.writeframes(g.readframes(g.getnframes()))
        args+=['-i',audio,'-map','0:v','-map','1:a','-c:a','aac','-b:a','256k']
    else:args+=['-map','0:v']
    run([*args,'-c:v','copy','-movflags','faststart',outname])

def group(j):
    # Four synchronous independent renders in reading order, no flat labels in the film.
    ids=stems[j*4:j*4+4]
    args=list(chain.from_iterable((['-threads','3','-i',s+'.mp4'] for s in ids)))
    filt=''.join(f'[{i}:v]scale=960:540:flags=lanczos[v{i}];' for i in range(4))
    filt+='[v0][v1][v2][v3]xstack=inputs=4:layout=0_0|960_0|0_540|960_540:shortest=1[v]'
    path=work/f'group{j+1}.mp4'
    run([*args,'-filter_complex_threads','6','-filter_complex',filt,'-map','[v]','-map','0:a','-c:v','h264_nvenc','-preset','p5','-rc','constqp','-qp','15','-pix_fmt','yuv420p','-g','30','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','copy','-movflags','faststart',path])
    return path

def montage():
    groups=[group(j) for j in range(3)]
    # Concatenate three groups using one choice of score per group.
    join(groups,HERO_SECONDS,'overview.mp4',stems[::4])

def sheet(phase='flight'):
    # Numbered board is a static index, separate from the animation and 3-D typography.
    col=3
    w=640; h=360; gap=14; pad=24; band=58
    width=2*pad+(col-1)*gap+col*w
    height=pad*2+4*(h+band)+3*gap
    board=Image.new('RGB',(width,height),'#060e19')
    pen=ImageDraw.Draw(board)
    title=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',25)
    tail=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
    num=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',26)
    for i,s in enumerate(stems):
        x=pad+(i%3)*(w+gap); y=pad+(i//3)*(h+band+gap)
        img=Image.open(OUT/'frames'/f'{s}-{phase}.png')
        board.paste(img.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        y+=h
        pen.rectangle((x,y,x+w-1,y+band-1),fill='#122033')
        pen.rectangle((x,y,x+6,y+band-1),fill='#'+palettes[i][0])
        pen.text((x+21,y+29),s+choices[i],fill='#ffdb86',font=num,anchor='lm')
        pen.text((x+102,y+27),names[i],fill='#faf7ec',font=title,anchor='lm')
        pen.text((x+w-20,y+28),labels[i] if phase=='flight' else wishes[i],fill='#b9cfdf',font=tail,anchor='rm')
    filename='index' if phase=='flight' else phase
    board.save(OUT/(filename+'.jpg'),quality=95,subsampling=0)
    if phase=='flight':
        board.resize((1200,round(height*1200/width)),Image.Resampling.LANCZOS).save(OUT/'poster.jpg',quality=94,subsampling=0)

def gallery():
    data=[dict(number=stems[i],choice=choices[i],name=names[i],style=labels[i],line=wishes[i],hex=palettes[i][0]) for i in range(12)]
    (OUT/'select.html').write_text((HERE/'gallery.html').read_text('utf8').replace('/* DATA */',json.dumps(data,ensure_ascii=False)),encoding='utf8')
    (OUT/'themes.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':
    def master():join([OUT/(s+'.mp4') for s in stems],HERO_SECONDS,'preview.mp4',True)
    def orbit():join([OUT/'orbit'/(s+'.mp4') for s in stems],ORBIT_FRAMES/RATE,'orbit.mp4')
    def boards():
        for p in ['flight','burst','wish']:sheet(p)
    steps=dict(boards=boards,master=master,orbit=orbit,montage=montage,gallery=gallery)
    for step in sys.argv[1:] or steps:
        log(step)
        steps[step]()
