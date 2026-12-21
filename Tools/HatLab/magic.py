"""Replay the native grip / flight / contact event clock on the projected animation.
Contact arcs are deliberately gone before the wearer starts the large head swings.
"""
from pathlib import Path
import sys, os, subprocess, hashlib, json
import numpy as np
from math import cos,sin,pi
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output'/'HatLab'
ANIM=ROOT/'output'/'HatMotion'
sys.path.insert(0,str(OUT/'_work'/'lib'))
import moderngl as gl

ff=str(next((Path(os.environ['LOCALAPPDATA'])/'Programs/Flova/resources/bundled-tools/win32-x64/ffmpeg').glob('*/ffmpeg.exe')))
W,H=1920,1080
gold=(1.,.53,.118)
mint=(.19,.86,1.)
snow=(1.,.93,.71)
rng=np.random.default_rng(731)
seeds=rng.random((12,90,5))

def emit(track,i,f):
    """Each 180-frame shot: pinch pulse 15..25, wake 38..63, rim fan 61..80."""
    data=[]
    def sprite(x,y,r,c,intensity,star=0.,angle=0.,stretch=1.):
        if intensity>.002:
            data.append((x,y,r,stretch,angle,*c,intensity,star))
    x,y,r=map(float,track[f])
    r=min(225,max(64,r))
    if 15<=f<=28:
        v=(f-15)/13
        for j in range(18):
            a=2*pi*j/18+.32*v
            z=r*(1.04+.30*v)
            sprite(x+z*cos(a),y+z*sin(a)*.78,11+(j%4)*4,mint if j%3 else gold,
                   sin(pi*v)**2*.90,1,a*.12)
    if 37<=f<=65:
        # Sample sub-frame emitter positions to form two continuous filaments.
        for k in range(150):
            u=k/149
            born=f-u*11
            n=int(born)
            if n<36 or n>=60:continue
            px,py,pr=track[n]+(track[n+1]-track[n])*(born-n)
            pr=min(220,max(65,pr))
            for b in (-1,1):
                a=born*.38+b*1.57
                dx=pr*(.34*cos(a)-.49)
                dy=pr*(.8+.33*sin(a)) + 38*u*u
                strength=min(1,(born-36)/7)*min(1,(60-born)/3)*(1-u)**1.7
                c=gold if b>0 else mint
                sprite(px+dx,py+dy,31-9*u,c,.072*strength)
                sprite(px+dx,py+dy,7-4*u,c,.47*strength)
        for j,(a,b,c,d,e) in enumerate(seeds[i]):
            born=37+int(22*a)
            v=(f-born)/(5+9*b)
            if not 0<v<1:continue
            px,py,pr=track[born]
            pr=min(210,max(60,pr))
            px-=pr*(.56+.38*v)+(c-.5)*118
            py+=pr*(.65+.83*(d-.5))+70*v*v
            sprite(px,py,4+17*e,gold if j%3 else snow,sin(v*pi)**.65,1 if j%3==0 else 0,d+v)
    if 61<=f<=82:
        u=(f-61)/21
        ring=r*(1+1.12*(1-(1-u)**3))
        if u<.50:
            for j in range(180):
                a=j*pi/90
                w=(.18+.82*abs(cos(a)))**2
                sprite(x+ring*cos(a),y+ring*.235*sin(a)-36*u,12,gold,.49*w*(1-2*u)**1.25)
        for j,(a,b,c,d,e) in enumerate(seeds[i]):
            a=2*pi*(j+.33*a)/90
            v=(u-.11*c)/(.46+.42*d)
            if not 0<v<1:continue
            dist=r*(1.03+v*(.67+1.41*b))
            px=x+dist*cos(a)
            py=y+dist*.27*sin(a)-v*(52+148*e)+v*v*111
            power=sin(pi*v**.68)**1.3*(.27+.73*abs(cos(a)))
            sprite(px,py,6+24*c,snow if j%4==0 else (mint if j%3==0 else gold),power,1 if j%4==0 else 0,a*.13+v)
    return np.array(data,dtype='f4')

class Fx:
    def __init__(self):
        self.ctx=ctx=gl.create_standalone_context(require=330)
        self.fbo=ctx.simple_framebuffer((W,H),components=3)
        self.fbo.use()
        p=ctx.program(vertex_shader="""#version 330
        in vec2 center; in vec3 size; in vec3 light; in vec2 gain;
        out vec2 uv; out vec3 col; out float spike;
        void main(){
            vec2 p=vec2((gl_VertexID&1)*2-1,((gl_VertexID>>1)&1)*2-1);
            float c=cos(size.z),s=sin(size.z);
            vec2 xy=center+mat2(c,s,-s,c)*(p*size.x*vec2(size.y,1));
            gl_Position=vec4(xy/vec2(960,540)-1,0,1);
            uv=p; col=light*gain.x; spike=gain.y;
        }""",fragment_shader="""#version 330
        in vec2 uv; in vec3 col; in float spike;out vec4 frag;
        void main(){
            vec2 q=abs(uv);float r=length(q);
            float rays=pow(max(0.,1.-r),2.)*exp(-min(q.x,q.y)*42.);
            float e=.26*exp(-r*r*5.)+.95*exp(-r*r*41.)+spike*2.7*rays;
            frag=vec4(col*e,1);
        }""")
        self.buf=ctx.buffer(reserve=4096*40,dynamic=True)
        self.vao=ctx.vertex_array(p,[(self.buf,'2f 3f 3f 2f /i','center','size','light','gain')])
        ctx.enable(gl.BLEND)
        ctx.blend_func=gl.ONE,gl.ONE_MINUS_SRC_COLOR
    def draw(self,data):
        self.fbo.clear()
        if len(data):
            self.buf.write(data)
            self.vao.render(mode=gl.TRIANGLE_STRIP,vertices=4,instances=len(data))
        return self.fbo.read(components=3,alignment=1)

def main():
    fx=Fx()
    if '--check' in sys.argv:
        path=OUT/'_work'/'fx.jpg'
        track=np.zeros((180,3))
        track[:,0]=np.linspace(125,3400,180)
        track[:,1]=600+240*np.cos(np.arange(180)*.071)
        track[:,2]=132
        frame=fx.draw(emit(track,0,51))
        subprocess.run([ff,'-loglevel','error','-y','-f','rawvideo','-s','1920x1080','-pix_fmt','rgb24','-i','pipe:0','-vf','scale=800:-2','-frames:v','1',str(path)],input=frame,check=True)
        return
    manifest=json.loads((ANIM/'reel.json').read_text(encoding='utf8'))
    def digest(p):
        with p.open('rb') as stream:
            return hashlib.file_digest(stream,'sha256').hexdigest()
    assert manifest['dimensions']==[W,H] and manifest['fps']==30 and manifest['decoded_frames']==2160
    for name,expected in manifest['sha256'].items():
        if digest(ANIM/name)!=expected:
            raise RuntimeError('Motion assets changed since check_reel.py: '+name)
    sources=json.loads((ANIM/'sources.json').read_text(encoding='utf8'))
    for hat in sources['hats']:
        if digest(ROOT/hat['path'])!=hat['sha256']:
            raise RuntimeError('Refresh the motion recording after art changes')
    track=np.load(ANIM/'screen.npy')
    assert track.shape==(12,180,3) and np.isfinite(track).all()
    # Cache all emitters before encoding. The source video is unmodified.
    cache=[[emit(h,i,f) for f in range(180)] for i,h in enumerate(track)]
    temp=OUT/'magic.tmp.mp4'
    cmd=[ff,'-v','error','-y','-threads','4','-i',str(ANIM/'HatMotion_72s.mp4'),
         '-f','rawvideo','-s','1920x1080','-pix_fmt','rgb24','-framerate','30','-i','pipe:0',
         '-filter_complex_threads','5','-filter_complex',
         '[0:v]format=gbrp[base];[1:v]format=gbrp[fx];[base][fx]blend=all_mode=screen:shortest=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
         '-an','-c:v','libx264','-crf','16','-preset','veryfast','-threads','8','-g','60',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(temp)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    empty=bytes(W*H*3)
    try:
        for k,shot in enumerate(cache):
            for data in shot:
                proc.stdin.write(fx.draw(data) if len(data) else empty)
            print('FX',k+1,flush=True)
    finally:
        proc.stdin.close()
    if proc.wait():raise RuntimeError('encode failed')
    decoded=subprocess.check_output([ff,'-loglevel','error','-xerror','-threads','5','-i',str(temp),
        '-an','-progress','pipe:1','-nostats','-f','null','-'],text=True)
    assert 'frame=2160' in decoded and 'out_time_us=72000000' in decoded and 'progress=end' in decoded
    final=OUT/'XmasSpace_12_Hats.mp4'
    temp.replace(final)
    record={'file':final.name,'sha256':digest(final),'frames':2160,'seconds':72,
            'fps':30,'width':W,'height':H,'inputs':manifest['sha256'],
            'art':[hat['sha256'] for hat in sources['hats']]}
    (OUT/'release.json').write_text(json.dumps(record,indent=2),encoding='utf8')
if __name__=='__main__':main()

