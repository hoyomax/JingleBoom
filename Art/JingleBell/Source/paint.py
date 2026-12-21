"""Jingle Bell // deterministic UV trim sheets and hand-drawn graphics."""
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps
from pathlib import Path
from math import *
import numpy as np, random as rng
OUT=Path(__file__).resolve().parents[1]/"Textures"
rng.seed(101); gen=np.random.default_rng(99)
def img(a):
    return Image.fromarray(np.uint8(np.clip(a,0,255)))
def save(a,name):
    img(a).save(OUT/(name+'.png'),compress_level=3)
def font(n):
    return ImageFont.truetype('C:/Windows/Fonts/ARLRDBD.TTF',n)
def snow(d,x,y,r,c):
    def p(a,s,b=0):
        return (x+r*(cos(a)*s-sin(a)*b),y+r*(sin(a)*s+cos(a)*b))
    for j in range(6):
        a=pi/6+j*pi/3
        for s,b,e,f in [(0,0,.92,0),(.45,0,.71,.23),(.45,0,.71,-.23)]:
            w=round(.142*r)
            d.line([p(a,s,b),p(a,e,f)],fill=c,width=w)
            u,v=p(a,e,f)
            d.ellipse((u-w*.45,v-w*.45,u+w*.45,v+w*.45),fill=c)
# One-colour pad printing in tangent space, including the brand's asymmetric hand lettering
def logo():
    art=Image.new('L',(1500,1130));d=ImageDraw.Draw(art)
    title='HOYO-BooM'
    d.text((750,121),title,255,font=font(248),anchor='mm',stroke_width=4,stroke_fill=255)
    def sweep(*knots):
        for a,b in zip(knots,knots[1:]):
            for i in range(45):
                t=i/44;x,y,r=[p*(1-t)+q*t for p,q in zip(a,b)]
                x+=270;y+=208
                d.ellipse((x-r,y-r,x+r,y+r),255)
    sweep((104,145,72),(102,208,80),(173,449,66),(196,500,52))
    sweep((162,328,48),(349,326,49))
    sweep((407,206,59),(391,304,57),(348,485,35))
    sweep((660,252,51),(673,309,47),(718,409,42),(665,517,40))
    sweep((723,401,40),(842,314,43))
    for x,y in [(504,447),(826,513)]:
        x+=270;y+=208
        d.ellipse((x-81,y-81,x+81,y+81),255)
        d.ellipse((x-34,y-34,x+34,y+34),0)
    sweep((217,806,48),(205,745,48),(231,614,44),(293,722,33),(387,614,41),(388,685,44),(352,817,50))
    sweep((495,811,38),(509,708,42),(549,622,37),(602,680,38),(635,805,38))
    sweep((506,744,22),(609,744,23))
    sweep((719,666,36),(843,803,36));sweep((842,666,37),(730,804,37))
    art.save(OUT/'HOYO-BooM.png')
    return art
def stamps(ink,name,size):
    W,H=size
    if name in ('Bore','Frost'):
        # Use the slant length of the frustum for the horizontal axis, not the atlas aspect.
        inside=name=='Bore'
        du_dx=1/2.077 if inside else .21/hypot(.37,.071)
        radius=.812 if inside else 1.010
        half_size=.147 if inside else .165
        sx,sy=round(2*half_size*du_dx*W),round(2*half_size*H/(tau*radius))
        art=Image.new('L',(512,512));snow(ImageDraw.Draw(art),256,256,248,255)
        art=art.resize((sx,sy),Image.Resampling.LANCZOS)
        for j in range(12):
            a=tau*(j+.4)/12
            if a>pi:a-=tau
            ink.paste(art,(round(W*(.132 if inside else .458)-sx*.5),round(H*(.5-a/tau)-sy*.5)))
    if name=='Receiver':
        master=logo()
        for i in (1,-1):
            art=master.resize((520,245),Image.Resampling.LANCZOS)
            if i>0:art=art.transpose(Image.Transpose.ROTATE_180)
            ink.paste(art,(int(.149*W),int(H*(.5-i*1.639/tau)-122)))


def sheet(name,size,base,m,r,edges=[],kind='metal',wear=1):
    W,H=size
    v=np.linspace(pi,-pi,H,dtype=np.float32)[:,None]
    u=np.linspace(0,1,W,dtype=np.float32)[None,:]
    def noise(n,k=1):
        g=gen.normal(size=(max(2,H//n),max(2,int(W*k/n)))).astype(np.float32)
        return np.array(Image.fromarray(g).resize(size,Image.Resampling.BICUBIC))
    cloudy,spots,grain,fine=noise(63),noise(12),noise(3),noise(1)
    brush=noise(19,17)
    dirt=cloudy*.5+spots*.32+grain*.17+fine*.12
    ink=Image.new('L',size);d=ImageDraw.Draw(ink)
    stamps(ink,name,size)
    if name=='Peppermint':
        ink=img(255*((u*11.0-v*3.25)%1<.50))
    if name=='CandyRing':
        ink=img(255*((u*1.65-v*14/tau)%1<.51))
    letters=np.array(ink.filter(ImageFilter.GaussianBlur(.62)),dtype='f')/255.
    line=Image.new('L',size);d=ImageDraw.Draw(line)
    for j in range(W*H//5300):
        x,y=rng.randrange(W),rng.randrange(H)
        a=rng.uniform(-3,3);s=rng.uniform(.004,.026)*H
        d.line((x,y,x+s*cos(a),y+s*sin(a)),rng.randrange(43,220),rng.choice([1,1,2]))
    scratch=np.array(line.filter(ImageFilter.GaussianBlur(.47)),dtype='f')/255
    edge=0;stain=0
    for pos,wide in edges:
        edge=np.maximum(edge,np.exp(-((u-pos)/wide)**2))
        stain=np.maximum(stain,np.exp(-((u-pos)/(wide*4))**2))
    mask=(.37*cloudy+.3*spots+.22*grain+.12*fine+.55*scratch)*wear
    chip=np.clip((mask+edge*1.26-1.63)*6,0,1)
    scuff=np.clip((mask+edge*1.0-1.22)*3,0,1)
    patina=np.clip((dirt-.55)*.95,0,1)
    val=1+(.045*cloudy+.046*spots+.031*grain+.024*fine+.015*brush)-.21*stain-.20*patina
    if name=='Bore': val*=.44+.58*np.exp(-(u-.08)**2/.03)
    if name=='Frost': val*=1-.53*np.exp(-((u-.018)/.05)**2)-.18*np.exp(-((u-.59)/.04)**2)-.22*np.exp(-((u-.918)/.018)**2)
    if name=='Receiver': val*=1-.14*(u<.163)-.21*np.exp(-((u-.89)/.027)**2)-.24*np.exp(-((u-.69)/.07)**2-((abs(v)-1.71)/.43)**2)
    col=np.array(base,'f')*val[:,:,None]
    def mix(rgb,amt):col[:]+= (np.array(rgb,dtype='f')-col)*amt[:,:,None]
    dark=name=='Frost'
    paint=letters*(1-np.clip((dirt-1.05)*1.5,0,1))
    mix([60,29,24] if dark else [251,244,227],paint)
    mix([72,48,38] if kind=='metal' else [79,60,48],scuff*.65)
    mix([157,139,116] if kind=='metal' else [153,146,136],chip*.94)
    mix([210,191,160],scratch*.47)
    rr=r+.034*cloudy+.035*grain+.034*fine+.022*brush+.14*patina+.21*paint+.19*scuff-.30*chip
    mm=np.clip(m+(.04-m)*paint+.7*chip+.28*scratch,0,1)
    height=.032*grain+.008*brush+.012*fine-.82*chip-.25*scuff-.27*scratch+paint*(0 if name in ('Bore','Frost','Receiver') else .2)
    dy,dx=np.gradient(height)
    normals=np.stack([-dx,dy,np.ones_like(dx)],axis=-1)
    normals/=np.linalg.norm(normals,axis=-1,keepdims=True)
    save(col,name+'_Color')
    save(255*np.stack([np.ones_like(rr),np.clip(rr,.14,.92),mm],axis=-1),name+'_ORM')
    save((normals*.5+.5)*255,name+'_Normal')
    print(name,flush=True)
sheet('Frost',(1536,2048),(170,45,41),.24,.356,[(.081,.016),(.21,.018),(.249,.015),(.6,.01),(.93,.009),(.97,.011)],'paint',1.05)
sheet('Bore',(1024,2048),(115,45,37),.51,.47,[(.04,.03)],'paint',.94)
sheet('Receiver',(1536,2048),(176,49,42),.23,.36,[(.035,.008),(.15,.008),(.9,.014),(.96,.012)],'paint',.95)
sheet('Peppermint',(1024,1024),(184,43,35),.14,.37,[(.032,.014),(.973,.016)],'paint',.85)
sheet('CandyRing',(256,1024),(174,44,37),.2,.36,[(.12,.04),(.91,.04)],'paint',.86)
sheet('Gilt',(1024,1024),(212,167,107),.91,.344,[(.05,.037),(.92,.04)],wear=1.04)
sheet('Fir',(1024,1024),(41,117,76),.38,.32,[(.045,.018),(.967,.021)],'paint',1.0)
sheet('Steel',(768,768),(154,148,140),.91,.363,[(.04,.022),(.93,.021)],wear=1.04)
sheet('Garnet',(1024,1024),(173,44,39),.27,.33,[(.044,.018),(.941,.019)],'paint',1)
# Barometer dial
D=1600
Y,X=np.mgrid[:D,:D]
dist=np.hypot(X-D/2,Y-D/2)/(D/2)
t=np.clip(1-.35*dist**8+gen.normal(0,.024,(D,D))-.06*dist,.52,1.05)
dial=img(t[:,:,None]*np.array([252,244,217]))
d=ImageDraw.Draw(dial)
black=(52,38,29);red=(169,41,35)
def dialpt(a,r):
    a=radians(a)
    return 800+800*r*sin(a),800-800*r*cos(a)
def arc(r,a,b,w,c):
    d.line([dialpt(a+(b-a)*i/179,r) for i in range(180)],fill=c,width=w)
for rr in [.967,.936,.902]:arc(rr,-180,180,5,black)
arc(.816,-132,132,10,black)
arc(.751,58,132,82,red)
arc(.692,-132,-48,14,(66,112,82))
for i in range(61):
    a=-132+4.4*i
    d.line([dialpt(a,.84),dialpt(a,.67 if i%5==0 else .766)],fill=black,width=14 if i%5==0 else 6)
    if i%10==0:d.text(dialpt(a,.551),str(i//10),black,font=font(111),anchor='mm')
d.text((800,1055),'BAR',black,font=font(75),anchor='mm')
d.text((800,1175),'NORTH POLE',black,font=font(49),anchor='mm')
snow(d,800,500,75,red)
arc(.857,-142,142,4,black)
dial.resize((768,768),Image.Resampling.LANCZOS).save(OUT/'Dial.png')
