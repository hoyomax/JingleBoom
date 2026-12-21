"""Verify entire encoded streams, duration and exact order. Draw contact sheets from actual decodes."""
from reel import *
probe=shutil.which('ffprobe') or str(Path(ff).with_name('ffprobe.exe'))

def read_file(path,count,audio):
    info=json.loads(sp.check_output([probe,'-v','error','-show_streams','-of','json',str(OUT/path)]))['streams']
    video=next(x for x in info if x['codec_type']=='video')
    assert [video['width'],video['height']]==[1920,1080] and video['avg_frame_rate']=='60/1',path
    assert int(video['nb_frames'])==count and abs(float(video['duration'])-count/RATE)<.001,path
    assert bool([1 for x in info if x['codec_type']=='audio'])==audio,path
    for stream in info:
        assert abs(float(stream['start_time']))<.002 and abs(float(stream['duration'])-count/RATE)<.003,(path,stream)
    args=[ff,'-v','error','-nostdin','-xerror','-threads','6','-i',str(OUT/path),
        '-map','0:v:0','-filter_threads','3','-vf','scale=256:144:flags=fast_bilinear','-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','pipe:1']
    if audio:args+=['-map','0:a:0','-af','astats=metadata=0:reset=0','-f','null','-']
    w,h=256,144
    cuts=[36,76,120,159,185,214,224,278,333,410,478] if count==492 else [8,62,111,151,192,221,256,281,310]
    frames=[]
    lum=[];jump=[];prev=None
    with sp.Popen(args,stdout=sp.PIPE) as proc:
        for i in range(count):
            data=proc.stdout.read(w*h*3)
            assert len(data)==w*h*3,(path,i)
            x=np.frombuffer(data,dtype=np.uint8).reshape(h,w,3)[::3,::3,:].astype('f')
            lum.append(float(x.mean()))
            if prev is not None:jump.append(float(np.mean(abs(x-prev))))
            prev=x
            if i in cuts:frames.append(Image.frombytes('RGB',(w,h),data))
        assert not proc.stdout.read(1) and proc.wait()==0,path
    assert min(lum)>5 and max(lum)<175 and max(jump)>.1,path
    report=dict(file=path,frames=count,seconds=count/60,audio=audio,low=round(min(lum),2),high=round(max(lum),2),peak_delta=round(max(jump),2))
    print(report,flush=True)
    return report,frames

def run_all():
    results=[]
    for kind,count in [('',492),('orbit/',324)]:
        tile=Image.new('RGB',((11 if count==492 else 9)*256,12*144))
        for j,s in enumerate(stems):
            row,frames=read_file(kind+s+'.mp4',count,count==492)
            results.append(row)
            for k,img in enumerate(frames):tile.paste(img,(k*256,j*144))
        prefix='orbit' if kind else 'main'
        tile.save(work/f'{prefix}-decoded.jpg',quality=95)
        for i in range(2):
            im=tile.crop((0,i*864,tile.width,i*864+864))
            im.resize((im.width*3//5,im.height*3//5),Image.Resampling.LANCZOS).save(work/f'{prefix}{i}.jpg',quality=94)
    for file,num,snd in [('02-close',360,False),('overview',1476,True),('preview',5904,True),('orbit',3888,False)]:
        row,_=read_file(file+'.mp4',num,snd)
        results.append(row)
    assert len(results)==28
    (work/'decoded.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),'utf-8')
    print('PASS',len(results),sum(x['frames'] for x in results),flush=True)

if __name__=='__main__':run_all()
