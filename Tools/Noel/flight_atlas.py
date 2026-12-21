"""Build the 4x4 additive flight atlas. Local procedural shapes only, no baked camera frames."""
from pathlib import Path
from math import sin,cos,pi
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
N=256
out=Image.new("RGB",(4*N,4*N))
v,u=(np.mgrid[:N,:N]+.5-N/2)/(N/2)
r=np.hypot(u,v)
rng=np.random.default_rng(438)
def tile(i,a):
    if isinstance(a,np.ndarray):
        a=Image.fromarray(np.uint8(255*np.clip(a,0,1)**(1/2.2))).convert('RGB')
    out.paste(a,(i%4*N,i//4*N))
def gauss(x):return np.exp(-x*x)
# The band spans U. Leave a gutter for bilinear sampling.
tile(0,gauss(v*2.8)*.28+gauss(v*5.1)*.81+.56*gauss((abs(v)-.26)*39))
tile(1,.24*gauss(v*3)+.49*gauss(v*9)+.91*gauss(v*25))
def star(x,y):
    return .9*gauss(np.hypot(x,y)*8)+.25*gauss(np.hypot(x,y)*2.9)+.93*gauss((abs(x)*24+abs(y)*1.5))+.93*gauss((abs(x)*1.5+abs(y)*24))
dust=np.zeros_like(u)
for j in range(125):
    x,y=rng.normal(0,.32,2)
    if x*x+y*y>.69:continue
    w=rng.uniform(.009,.026)
    dust+=rng.uniform(.24,1.12)*gauss(np.hypot(u-x,v-y)/w)
    if j%14==0:dust+=.86*star((u-x)*6,(v-y)*6)
tile(2,dust)
tile(3,star(u,v))
white='#fffdf2'
for i in range(4,15):
    m=Image.new("RGB",(N,N))
    d=ImageDraw.Draw(m)
    def line(c,w=7,col=white):d.line(c,fill=col,width=w,joint='curve')
    def ball(x,y,t,col=white):d.ellipse((x-t,y-t,x+t,y+t),fill=col)
    def poly(coords,col=white):d.polygon(coords,fill=col)
    if i==4:
        for a in np.arange(6)*pi/3+pi/2:
            def xy(x,y=0):return 128+x*cos(a)-y*sin(a),128+x*sin(a)+y*cos(a)
            line([xy(0),xy(98)],8)
            for z in (46,66):line([xy(z+21,-18),xy(z),xy(z+21,18)],6)
            line([xy(34,-20),xy(34,20)],6)
    elif i==5:
        line([(33,204),(86,143),(67,136),(144,99),(123,90),(222,42)],7)
        line([(144,99),(196,113),(180,100),(224,98)],4)
        line([(86,143),(84,90),(68,102),(57,65)],4)
    elif i==6:
        c='#fc872f'
        line([(72,96),(129,125),(184,96)],35,c)
        for x in (68,188):ball(x,96,18,c)
        line([(95,191),(128,126),(161,191)],38,c)
        for x in (95,161):ball(x,191,19,c)
        ball(128,132,31,c);ball(128,73,38,c)
        for x in (115,141):ball(x,68,6)
        line([(109,81),(126,90),(146,81)],5)
        for y in (124,145):ball(128,y,5)
        for x in (82,174):line([(x-4,114),(x+4,91)],7)
    elif i==7:
        ball(128,128,87)
        for j in range(8):
            a=j*pi/4
            poly([(128+84*t*cos(a+o+t*.85),128+84*t*sin(a+o+t*.85))
                 for o in (0,.39) for t in (np.linspace(0,1,23) if not o else np.linspace(1,0,23))],'#f3172c')
        ball(128,128,10)
    elif i==8:
        poly([(129,21),(181,128),(135,224),(80,129)],'#7bdafe')
        poly([(129,21),(129,135),(80,129)])
        poly([(129,135),(181,128),(135,224)],'#3368fd')
    elif i==9:
        line([(97,167),(97,83),(181,54),(181,142)],12)
        line([(97,99),(181,70)],18)
        for x,y in [(77,168),(161,143)]:d.ellipse((x-26,y-19,x+26,y+19),fill=white)
    elif i==10:
        d.rounded_rectangle((55,100,201,205),9,fill='#ff2793')
        d.rectangle((45,85,211,113),fill='#bb54ff')
        for x in (99,157):d.ellipse((x-27,38,x+27,91),outline='#ffd43c',width=11)
        line([(128,80),(128,204)],18,'#ffda54')
        line([(44,110),(212,110)],7)
    elif i==11:
        for x in (103,153):d.ellipse((x-53,71,x+53,205),fill='#fc2814')
        line([(128,97),(144,46)],10,'#ffca33')
        poly([(128,79),(80,61),(74,33),(115,42)],'#beff21')
        line([(77,128),(82,107),(100,97)],10)
    elif i==12:
        d.ellipse((52,52,204,204),outline=white,width=8)
        d.arc((72,72,184,184),183,255,fill=white,width=11)
        d.ellipse((31,105,225,151),outline=white,width=5)
        ball(188,167,9)
    elif i==13:
        line([(144,62),(144,157),(89,185)],61,'#fa1835')
        ball(143,155,30,'#fa1835');ball(91,182,30)
        d.rounded_rectangle((96,40,192,88),10,fill=white)
        line([(114,114),(172,114)],12,'#26ff83')
    elif i==14:
        poly([(52,106),(140,67),(206,99),(119,145)],'#ffbd44')
        poly([(52,106),(119,145),(119,190),(52,152)],'#ce3613')
        poly([(119,145),(206,99),(206,145),(119,190)],'#ff6222')
    a=np.array(m)/255.
    tile(i,a**2.2+.32*(np.array(m.filter(ImageFilter.GaussianBlur(10)))/255.)**1.5)
tile(15,.52*gauss(r*3.3)+.77*gauss(r*7.2)+.22*gauss(r*2.65)*dust)
out.save(Path(__file__).resolve().parents[2]/'app/src/main/assets/volume04/flight.png',optimize=True)
