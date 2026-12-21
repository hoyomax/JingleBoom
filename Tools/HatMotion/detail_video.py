"""Render local coloured spill, emissive antler bulbs and translucent gel with the recorded skin."""
from detail_spring import *
from soft_compare import Costume,write,ffmpeg,shot,attach,Image,ImageDraw,W,H,font,subprocess
import shaders,soft_lights
from model import head
from stage import screen_sample

LAMPS=json.loads((NEW/'antler_lights.json').read_text())
COLORS=np.array([b['color'] for b in LAMPS])**1.35
OUTFILES=NEW/'frames'
OUTFILES.mkdir(exist_ok=True)

# World-space lighting on the opaque geometry plus a small glare, depth tested separately.
DECL="""
uniform int antlers;
uniform int icing;
uniform vec4 bulb[14];
uniform vec3 power[14];
uniform sampler2D scene;
"""
LIGHT="""
    if(icing>0){
        // Warm wrapped diffuse and transmitted backlight on the syrup only.
        vec3 baseSrgb=pow(max(c.rgb,vec3(.0)),vec3(1./2.2));
        float mask=icing==2?1.:smoothstep(.51,.735,baseSrgb.b)*smoothstep(.57,.83,baseSrgb.g)
            *(1.-smoothstep(.21,.43,max(baseSrgb.r,baseSrgb.g)-baseSrgb.b));
        vec3 ns=normalize(mix(normalize(wn),n,.36));
        float wrap=clamp((dot(ns,source)+.58)/1.58,0.,1.);
        float thin=pow(1.-clamp(dot(ns,v),0.,1.),1.6);
        float back=pow(max(0.,dot(v,-normalize(source+ns*.35))),2.);
        vec3 cream=vec3(1.,.845,.69);
        vec3 scatter=cream*(.305+.52*wrap+.20*max(0.,ns.y))+
           vec3(.46,.227,.088)*(thin*.84+.65*back+.32*(1.-ao));
        float glint=pow(max(0.,dot(reflect(-v,ns),source)),39.);
        scatter+=vec3(.41,.43,.47)*(glint+.55*thin);
        L=mix(L*.98,scatter,.72*mask);
    }
    if(antlers>0){
        for(int k=0;k<14;k++){
            vec3 d=bulb[k].xyz-wp;
            float z=length(d)/max(.0001,bulb[k].w);
            if(z>1.)continue;
            vec3 inc=normalize(d);
            float falloff=pow(1.-z*z,2.)/(1.+15.*z*z);
            float facing=max(0.,dot(n,inc));
            L+=power[k]*falloff*((.21+1.68*facing)*(.24+al)+
                .55*pow(max(0.,dot(n,normalize(inc+v))),22.));
            if(z<.117)L+=power[k]*(1.35+.52*edge);
        }
    }
    if(glass>1.5){
        if(!gl_FrontFacing)discard;
        // Approximate optical thickness, tint a displaced opaque-scene tap, and light
        // the bottom rim. Tangent highlights turn with each skinned gumdrop.
        float nv=clamp(dot(n,v),0.,1.);
        float e=pow(1.-nv,1.6);
        float thickness=.18+.82*nv;
        vec2 uv=gl_FragCoord.xy/vec2(1920.,1080.);
        vec2 ray=uv-.008*vec2(n.x,n.y)*thickness;
        vec3 m=texture(scene,ray).rgb*.36;
        for(int j=0;j<8;j++){
            vec2 spin=vec2(cos(float(j)*2.39996),sin(float(j)*2.39996));
            m+=.08*texture(scene,ray+spin*vec2(.00086,.00152)*sqrt(float(j)+1.)).rgb;
        }
        vec3 bg=pow(m,vec3(2.2));
        vec3 gel=factor.rgb;
        vec3 through=bg*pow(max(gel,vec3(.03)),vec3(.55*thickness));
        vec3 soft=gel*(.245+.18*n.y+.38*max(0.,dot(-n,rim)))+sqrt(gel)*.025;
        float band=exp(-27.*pow(nv-.37,2.))*(.55-.43*n.y);
        L=through*(.32+.13*e)+soft+gel*(.059+.54*band);
        L*=1.-.22*smoothstep(.67,.93,nv);
        L+=sqrt(gel)*.08*pow(max(0.,-n.y),2.);
        float g1=pow(max(0.,dot(refl,normalize(vec3(-.55,.64,.55)))),35.);
        float g2=pow(max(0.,dot(refl,normalize(vec3(.64,.52,.49)))),60.);
        float g3=exp(-110.*(refl.y-.54)*(refl.y-.54))*smoothstep(.36,.87,refl.z);
        L+=vec3(.27,.32,.36)*e+vec3(.99,.96,.93)*(1.22*g1+1.05*g2+.18*g3);
        L=mix(L,vec3(1.),clamp(.7*g1+.46*g2,0.,.86));
        // A few trapped air bubbles fixed in material space, including a curved meniscus.
        for(int j=0;j<10;j++){
            float t=1.+float(j)+gel.g*33.;
            vec2 at=.18+.64*fract(sin(t*vec2(91.17,35.194))*1773.44);
            vec2 u=(tint.xy-at)/(.007+.008*fract(3.16*t));
            float ring=length(u);
            L*=1.-.14*exp(-11.*(ring-.68)*(ring-.68));
            L+=vec3(.32,.31,.25)*exp(-6.*dot(u-vec2(-.27,.49),u-vec2(-.27,.49)));
        }
    }
"""
def level(t):
    phase=np.r_[np.arange(7),np.arange(7)+1.54]
    travel=2*np.pi*(t/1.5-phase/7)
    return .045+.955*(.5+.5*np.cos(travel))**3


def init():
    shaders.FRAG=shaders.FRAG.replace('uniform int maps;',DECL+'uniform int maps;').replace(
        '    float v0=',LIGHT+'    float v0=').replace('glass>0.?clamp','glass>1.5?1.:glass>0.?clamp')
    soft_lights.level=level
    soft_lights.TINT=COLORS


class LampTrack:
    def __init__(self,s,suit,m):
        self.studio=s
        self.suit=suit
        idx=np.where(m.mat=='MAT_AntlerBulbs')[0]
        self.xy=[]
        for b in LAMPS:
            d=np.linalg.norm(m.pos[idx]-b['xyz'],axis=1)
            inside=idx[d<.009]
            assert len(inside)>8 and np.linalg.norm(m.pos[inside].mean(0)-b['xyz'])<1e-6
            self.xy.append(suit.local[:,inside].mean(1))
        self.xy=np.stack(self.xy,axis=1)
        self.radii=np.array([b['radius'] for b in LAMPS])


class Studio(V3Studio):
    def __init__(self):
        super().__init__()
        self.plate=self.ctx.texture((W,H),4)
        self.copy=self.ctx.framebuffer(color_attachments=[self.plate])
        self.main['scene'].value=6
        self.plate.use(6)
        self.lamps=None

    def prepare(self,i,suit,m):
        self.lamps=LampTrack(self,suit,m) if i==3 else None
        self.main['antlers'].value=int(i==3)
        if i==4:
            start=0
            for p in suit.parts:
                pts=m.pos[start:start+len(p.data)]
                name=m.mat[start]
                p.mat['icing']=2 if name=='MAT_VanillaGlaze' else 1 if name=='M_04_Gingerbread_4K' else 0
                start+=len(p.data)
                if p.transparent:
                    p.data[:,6:9]=(pts-pts.min(0))/np.ptp(pts,axis=0)
                    p.mat['glass']=2.
                    draw=p.draw
                    def gel(shadow=False,call=draw):
                        if shadow:return
                        # Copy the current plate, including any more distant gel.
                        self.ctx.copy_framebuffer(self.copy,self.ms)
                        self.ms.use()
                        self.plate.use(6)
                        call(False)
                    p.draw=gel

    def composite(self,i,j,h,objs,eye,vp,title=None,key=None):
        self.main['icing'].value=0
        if self.lamps:
            q=self.lamps.suit.world[j]
            pos=self.lamps.xy[j]@q[:3,:3].T+q[:3,3]
            rgba=np.c_[pos,np.full(len(pos),.055*np.linalg.norm(q[:3,0]))]
            self.main['bulb'].write(rgba.astype('f').tobytes())
            clock=getattr(self,'clock',j/90)
            self.main['power'].write((COLORS*level(clock)[:,None]*1.45).astype('f').tobytes())
        if i==4:
            for obj in objs:
                if obj.transparent:
                    xyz=(obj.obj@np.r_[obj.data[:,:3].mean(0),1])[:3]
                    obj.glass_order=-np.linalg.norm(xyz-eye)
        buf,_=super().composite(i,j,h,objs,eye,vp,title,key)
        if self.lamps:
            pic=np.frombuffer(buf,np.uint8).reshape(H,W,3).copy()
            tr=soft_lights.project(self.lamps,j,vp)
            self.positions=tr.copy()
            tr[:,2]*=1.15
            soft_lights.halo(pic,clock,tr)
            buf=pic.tobytes()
        return buf,vp


def movie(path,rate=30):
    cmd=[ffmpeg(),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080',
         '-r',str(rate),'-i','pipe:0','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
         '-an','-c:v','libx264','-preset','veryfast','-crf','14','-g',str(2*rate),'-threads','7',
         '-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-movflags','+faststart',str(path)]
    return subprocess.Popen(cmd,stdin=subprocess.PIPE)


def title(i):
    art=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(art)
    def label(x,y,s,k,col='#ffefdb',a='la'):
        d.text((x,y),s,font=font(k),fill=col,anchor=a,stroke_width=2,stroke_fill='#0e213390')
    label(60,58,{3:'鹿角彩灯',4:'果冻软糖'}[i],43)
    label(60,124,{3:'14 颗灯珠  ·  彩色辉光',4:'柠檬  ·  樱桃  ·  青柠'}[i],25,'#ffda8b')
    label(W-55,67,'离线物理测试',25,a='ra')
    return art


def film(s,i,detail=False,test=False):
    name=('close' if detail else '')+f'{i:02}'
    z=np.load(SOFT/f'pose{i:02}.npz')
    m=Hat(i,NEW/f'hat_{i}.glb')
    w=z['world']
    h=load_trace()[i-1]
    Hpose=head(h)
    attach(m,w,h)
    suit=Costume(s,m,z['skin'],w,z['nose'])
    T=w@z['skin'][:,0]
    s.prepare(i,suit,m)
    TITLES[i-1]=(TITLES[i-1][0],{3:'鹿角彩灯依次亮起，微光映在绒毛上',4:'三颗果冻随姜饼人一起摇晃'}[i])
    screen=[]
    lights=[]
    path=NEW/(name+'.part.mp4')
    keys=[0,20,44,67,87,120,135,162,179]
    if not test:enc=movie(path)
    try:
        for f in (keys if test else range(180)):
            j=f*3
            if detail:
                turn=np.sin(2*np.pi*f/180)
                if i==3:
                    center=np.array([0,.166,-.007])
                    delta=np.array([.55*np.sin(turn*1.18),.028,.55*np.cos(turn*1.18)])
                    focal=2.44
                else:
                    sugar=np.char.startswith(m.mat,'MAT_Gel_')
                    candy=suit.local[j,sugar].mean(0)
                    center=(np.linalg.inv(T[j])@w[j]@np.r_[candy,1])[:3]
                    center[1]-=.018
                    delta=np.array([.265*np.sin(-.34+.58*turn),.067,.265*np.cos(-.34+.58*turn)])
                    focal=3.67
                e,vp=shot(center,delta,focal)
                vp=vp@np.linalg.inv(T[j])
                eye=T[j,:3,:3]@e+T[j,:3,3]
                write(s.main['vp'],vp)
                s.main['eye'].value=tuple(eye)
                buf,vp=s.composite(i,j,h,suit.frame(j),eye,vp,lambda:title(i),('detail',i))
            else:
                buf,vp=s.draw(i,j,h,Hpose,suit)
                screen.append(screen_sample(h[j],m,w[j],vp,suit.local[j]))
            if i==3:lights.append(s.positions)
            if f in keys:
                Image.frombytes('RGB',(W,H),buf).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(
                    OUTFILES/f'{name}_{f:03d}.jpg',quality=96,subsampling=0)
            if not test:enc.stdin.write(buf)
    finally:
        if not test:
            enc.stdin.close()
            assert enc.wait()==0
        suit.close()
    if not test:
        path.replace(NEW/f'{name}.mp4')
        if not detail:np.save(NEW/f'screen{i:02}.npy',np.asarray(screen,'f'))
        if lights:np.save(NEW/f'{name}_lights.npy',np.asarray(lights,'f'))
    print('render',name,flush=True)


if __name__=='__main__':
    init()
    studio=Studio()
    for i in (3,4):
        if '3' in sys.argv or '4' in sys.argv:
            if str(i) not in sys.argv:continue
        for detail in (True,False):
            film(studio,i,detail,'--proof' in sys.argv)
