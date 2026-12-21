"""PC originals, hardware-friendly two-layer bakes and decoded bake playback."""
from composite import *
import time,subprocess as sp, shutil, json
from PIL import ImageDraw,ImageFont

ff=shutil.which("ffmpeg") or str(next((Path(os.environ['LOCALAPPDATA'])/'Programs/Flova/resources/bundled-tools/win32-x64/ffmpeg').glob('*/ffmpeg.exe')))
N=492
eventframes=448
codes=['01B','02D']
baked=OUT/'Baked'
baked.mkdir(exist_ok=True)

def clock(t):
    # Extra 600 ms of screen time to savor the state that matches the V9 art.
    x=np.clip((t-1.89)/1.4,0.,1.)
    return t-.6*(x*x*(3-2*x))
def command(w,h,out,qp):
    return [ff,'-hide_banner','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','60','-i','pipe:0',
        '-filter_threads','6','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-an',
        '-c:v','h264_nvenc','-preset','p6','-rc','constqp','-qp',str(qp),'-g','30','-bf','2',
        '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','faststart',str(out)]

PACK="""#version 330
uniform sampler2D back,front;
out vec4 C;
void main(){
 vec2 p=vec2(gl_FragCoord.x,1360.-gl_FragCoord.y);
 if(p.y<1080.)C=texture(back,vec2(p.x/1920.,1.-p.y/1080.));
 else{
   float y=(p.y-1080.)+270.*step(960.,p.x);
   C=texture(front,vec2(mod(p.x,960.)/960.,1.-y/540.));
   if(p.y>1350.)C=vec4(0.);
 }
}
"""
UNPACK="""#version 330
uniform sampler2D data;
uniform int front;
in vec2 st;
out vec4 C;
void main(){
 vec2 p=vec2(st.x,1.-st.y);
 if(front==0)C=texture(data,vec2(p.x,min(1079.5,p.y*1080.)/1360.));
 else{
  float h=step(.5,p.y);
  C=texture(data,vec2((h+clamp(p.x,.000521,.999479))*.5,(1080.+clamp(p.y*540.-270.*h,.5,269.5))/1360.));
 }
}
"""
def plotter(film,src):
    c=film.c
    pg=c.program(vertex_shader=QUAD,fragment_shader=src)
    return pg,c.vertex_array(pg,[])

def process(s,mobile=False,height=1440,full=False):
    name=codes[s]
    film=Film(s,height,4)
    start=time.perf_counter()
    c=film.c
    BW,BH=(2560,1800) if full else (1920,1360)
    baseh=BW*9//16
    folder=baked/'HQ' if full else baked
    folder.mkdir(exist_ok=True)
    vfile=folder/(name+'_layers.mp4')
    def resize(src):
        if not full:return src
        for old,new in [('1360.', '1800.'),('1920.','2560.'),('1079.5','1439.5'),('1080.','1440.'),('960.','1280.'),('270.','360.'),('540.','720.'),('1350.','1800.'),('269.5','359.5'),('.000521','.000391'),('.999479','.999609')]:
            src=src.replace(old,new)
        return src
    if mobile:
        reader=sp.Popen([ff,'-v','error','-xerror','-i',str(vfile),'-filter_threads','5','-vf','scale=in_color_matrix=bt709:in_range=tv,format=rgb24','-f','rawvideo','pipe:1'],stdout=sp.PIPE)
        raw=c.texture((BW,BH),3);raw.repeat_x=raw.repeat_y=False
        pg,renderer=plotter(film,resize(UNPACK))
    else:
        event=sp.Popen(command(BW,BH,vfile,12 if full else 14),stdin=sp.PIPE)
        pack=c.framebuffer([c.texture((BW,BH),4)])
        pg,renderer=plotter(film,resize(PACK))
        film.front.color_attachments[0].build_mipmaps()
        film.bake.color_attachments[0].build_mipmaps()
        shutil.copyfile(OUT/f'title{s}.png',folder/f'{name}_title.png')
    replay='_hq' if full else '_replay'
    clip=OUT/(name+(replay+'.mp4' if mobile else '_pc.mp4'))
    writer=sp.Popen(command(*film.size,clip,15),stdin=sp.PIPE) if mobile or not full else None
    keys=[];stats=[]
    picks={42:'charge',156:'flight',219:'bloom',324:'wish'}
    for k in range(N):
        t=float(clock(k/fps))
        film.scene.draw(t,film.o)
        c.copy_framebuffer(film.hero,film.o)
        if not mobile:
            film.behind(t);film.overlay(t)
            if k<eventframes:
                pack.use()
                for n,(key,buf) in enumerate([('back',film.bake),('front',film.front)]):
                    tx=buf.color_attachments[0];tx.build_mipmaps();tx.use(n);pg[key].value=n
                renderer.render(vertices=3)
                event.stdin.write(pack.read(components=3))
            cx,cy,_=tracks[s](t) if t<hit else [*project(camera(t)[1],points(film.scene.H,[0,.154,0])),0]
            keys.append([k,round(t,6),round(float(cx),6),round(float(cy),6),*[round(float(a),6) for a in board(t)]])
        else:
            if k<eventframes:
                frame=reader.stdout.read(BW*BH*3)
                assert len(frame)==BW*BH*3,k
                raw.write(frame);raw.use(0)
                for n,dest in enumerate([film.bake,film.front]):
                    dest.use();pg['front'].value=n;renderer.render(vertices=3)
            else:
                film.bake.clear();film.front.clear()
        film.overlay(t,True)
        eye=cam(t)
        film.screen(2,film.final,dict(scene=film.hero,spark=film.bake,front=film.front,title=film.title,forest=film.town),t=t,ice=float(s),poster=board(t),
            drift=((eye[0]-.23)*.114,-eye[1]*.28),exposure=1.-.444*bell(t,2.1,.74)-.24*bell(t,1.4,.181))
        result=film.final.read(components=3)
        if writer:writer.stdin.write(result)
        if k in picks:
            name0=name+'_'+picks[k]
            pic=Image.frombytes('RGB',film.size,result).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            if not mobile:
                pic.save(OUT/(name0+'.png'),compress_level=2)
            else:
                pic.save(OUT/(name0+replay+'.jpg'),quality=97,subsampling=0)
                a=np.asarray(Image.open(OUT/(name0+'.png')),dtype='f')
                d=np.abs(a-np.asarray(pic,dtype='f'))
                stats.append(dict(event=picks[k],frame=k,MAE_8bit=float(d.mean()),p99=float(np.percentile(d,99)),PSNR_dB=float(10*np.log10(255**2/max(.000001,(d*d).mean())))))
        if k%60==0:print(name,k,'playback' if mobile else 'PC',round(time.perf_counter()-start,1),c.error,flush=True)
    if writer:
        writer.stdin.close()
        assert writer.wait()==0
    if mobile:
        assert reader.stdout.read()==b'' and reader.wait()==0
        (folder/f'{name}_measurement.json').write_text(json.dumps(stats,indent=2))
        print(stats,flush=True)
    else:
        event.stdin.close();assert event.wait()==0
        (folder/f'{name}.json').write_text(json.dumps(dict(name=name,fps=60,frames=N,fxFrames=eventframes,
            resolution=[BW,BH],back=[0,0,BW,baseh],frontTop=[0,baseh,BW//2,baseh//4],frontBottom=[BW//2,baseh,BW//2,baseh//4],
            titleSize=[1696,522],blend='screen',impactFrame=204,columns=['frame','simTime','hatX','hatY','titleX','titleY','titleWidth','titleOpacity'],keys=keys),indent=1))
    c.release()
    print(name,'done',round(time.perf_counter()-start,2),flush=True)

if __name__=='__main__':
    for mode in sys.argv[1:] or ['pc','replay','bakeHQ','playHQ']:
        for s in range(2):
            if os.environ.get('FX04_ONLY','') in ('',codes[s]):
                process(s,mode in ('replay','playHQ'),full=mode.endswith('HQ'))
