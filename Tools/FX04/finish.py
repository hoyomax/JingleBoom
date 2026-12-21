"""Mux, play through, and create boards from the final encodes."""
from render import *
from sound import score
from PIL import ImageDraw,ImageFont

def join(tag,title):
    paths=[k+'_'+tag+'.mp4' for k in codes]
    (OUT/f'{tag}.ffconcat').write_text('ffconcat version 1.0\n'+''.join("file '"+p+"'\nduration 8.200000\n" for p in paths),encoding='ascii')
    sp.run([ff,'-y','-v','error','-f','concat','-safe','1','-i',tag+'.ffconcat','-i','01B.wav','-i','02D.wav',
    '-filter_complex','[1:a][2:a]concat=n=2:v=0:a=1[sound]','-map','0:v:0','-map','[sound]','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','faststart','new_'+title],check=True,cwd=OUT)
    verify('new_'+title,N*2)
    (OUT/('new_'+title)).replace(OUT/title)

def verify(title,count):
    r=sp.check_output([ff,'-v','error','-xerror','-i',str(OUT/title),'-progress','pipe:1','-nostats','-f','null','-'],text=True)
    check=dict(line.split('=',1) for line in r.splitlines() if '=' in line)
    assert check['progress']=='end' and int(check['frame'])==count,check
    print(title,check['frame'],check['out_time'],flush=True)

def still(title,frame,width):
    h=width*9//16
    b=sp.check_output([ff,'-v','error','-ss',f'{frame/60:.6f}','-i',str(OUT/title),'-frames:v','1','-vf',f'scale={width}:{h}:flags=lanczos','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
    return Image.frombytes('RGB',(width,h),b)

def cover():
    all=Image.new('RGB',(1688,1432),'#080e19')
    for i,j in enumerate([156,219,324]):
        for s in [0,1]:
            p=still('preview.mp4',s*N+j,832)
            all.paste(p,(8+s*840,8+i*474))
    all.save(OUT/'preview.jpg',quality=95,subsampling=0)
def compare():
    im=Image.new('RGB',(1936,1534),'#0c131b')
    d=ImageDraw.Draw(im)
    for i,(name,title) in enumerate([('preview.mp4','PC  离线粒子渲染'),('baked_HQ.mp4','HQ  原分辨率烘焙回放'),('baked_preview.mp4','轻量  1080p 主层烘焙回放')]):
        d.text((i*644+24,16),title,font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',22),fill='#f7da9e')
        for k,j in enumerate([156,219,156+N,219+N]):
            im.paste(still(name,j,640),(6+i*644,62+k*366))
    im.save(OUT/'compare.jpg',quality=96,subsampling=0)

if __name__=='__main__':
    for s in [0,1]:
        if not (OUT/(codes[s]+'.wav')).exists():score(s)
    join('pc','preview.mp4')
    cover()
    join('replay','baked_preview.mp4')
    join('hq','baked_HQ.mp4')
    for sub in ['','HQ/']:
        for k in codes:verify('Baked/'+sub+k+'_layers.mp4',eventframes)
    compare()
