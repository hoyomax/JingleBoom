"""Lossless joining of the already encoded camera streams. Check every video with ffprobe and full decode."""
from wear_film import *
import reel
from check import read_file
from PIL import ImageFont
def play(folder,files,key,sec,audio=True):
    reel.work=folder
    reel.join(files,sec,folder/(key+'.mp4'),[str(p.with_suffix('')) for p in files] if audio else False)
def hats():
    files=[LIVE/f'{n:02}.mp4' for n in range(1,13)]
    play(LIVE,files,'preview',10.6)
    reel.OUT=LIVE;reel.work=LIVE
    groups=[reel.group(j) for j in range(3)]
    reel.join(groups,10.6,LIVE/'overview.mp4',[str(x.with_suffix('')) for x in files[::4]])
    # Extract the after-swing in a dedicated simultaneous 4-up cut, with no effects covering the head.
    reel.run(['-i',LIVE/'overview.mp4','-vf',"select='between(n,479,635)+between(n,1115,1271)+between(n,1751,1907)',setpts=N/(60*TB)",'-an','-c:v','h264_nvenc','-preset','p6','-rc','constqp','-qp','14','-pix_fmt','yuv420p','-movflags','faststart',LIVE/'motion.mp4'])
    stats=[];check=[]
    board=Image.new('RGB',(4*416+5*10,12*233+13*10),'#060e17')
    for j,path in enumerate(files):
        data,_=read_file('Full/'+path.name,LEN,True)
        with (LIVE/(path.stem+'-movement.csv')).open() as f:
            a=np.array([list(map(float,x)) for x in list(csv.reader(f))[1:]])
        data.update(peak_after_8s_mm=float(a[a[:,0]>=480,2].max()),frame_boundary=float(a[:,3].max()))
        check.append(data)
        for k,fr in enumerate([156,315,503,537]):
            im=Image.open(LIVE/f'{path.stem}-{fr}.jpg')
            board.paste(im.resize((416,233),Image.Resampling.LANCZOS),(10+426*k,10+243*j))
    board.save(LIVE/'index.jpg',quality=95)
    board.resize((900,1515),Image.Resampling.LANCZOS).save(LIVE/'index-small.jpg',quality=95)
    for name,count,aud in [('preview',7632,True),('overview',1908,True),('motion',471,False)]:
        check.append(read_file('Full/'+name+'.mp4',count,aud)[0])
    (LIVE/'qa.json').write_text(json.dumps(check,indent=2))
    print('PASS',len(check),sum(d['frames'] for d in check))
if __name__=='__main__':hats()
