"""Procedural art for the lettering and the parallax snow village."""
from stage import *
from PIL import Image,ImageDraw,ImageFilter,ImageFont
def plaque(s):
    W,H=1696,522
    im=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(im)
    gold='#ffe199' if not s else '#a4faff'
    ink='#5f1023' if not s else '#21245e'
    front='#d8272b' if not s else '#2467ab'
    def gem(x,y,r,o=0):
        pts=[(x+cos(o+pi*i*.2)*r*(1 if i%2==0 else .49),y+sin(o+pi*i*.2)*r*(1 if i%2==0 else .49)) for i in range(10)]
        tones=['#fff9d9','#ef8714','#ffbf36','#ffe99c'] if not s else ['#efffff','#47accd','#78dfff','#b0f5ff']
        for j,p in enumerate(pts):d.polygon([(x,y),p,pts[(j+1)%10]],fill=tones[j%4])
        d.line(pts+[pts[0]],gold,width=4,joint='curve')
    def flake(x,y,r,o):
        for i in range(6):
            a=o+i*pi/3
            def q(u,v):return (x+r*(u*cos(a)+v*sin(a)),y+r*(u*sin(a)-v*cos(a)))
            d.line([q(0,0),q(1,0)],'#d4ffff',9)
            for k in [-1,1]:
                d.line([q(.54,0),q(.76,k*.22)],gold,8)
                d.polygon([q(.72,0),q(.9,k*.08),q(1.15,0)],fill=['#d8ffff','#66b4ff'][int(k>0)])
                d.line([q(.31,0),q(.25,.15*k)],'#fff',6)
    for sign in [-1,1]:
        for j in range(2):
            line=[]
            for i in range(102):
                u=i/101
                a=pi*(.9+u*.98)
                x=W/2+sign*(275+u*349-64*j)
                y=432+(21+j*13)*sin(a)+u*(11-48*j)
                line.append((x,y))
            d.line(line,gold,width=6-j*3,joint='curve')
        gem(W/2+sign*260,439,16,-pi*.5)
        (flake if s else gem)(W/2+sign*683,258,88,-pi*.5+sign*.24)
        gem(W/2+sign*612,112,29,-pi*.5-sign*.24)
        gem(W/2+sign*778,178,18,-pi*.5-sign*.1)
    # A hand-set arch. Draw each glyph separately so that the tails interlock.
    face=ImageFont.truetype('C:/Windows/Fonts/STHUPO.TTF',272)
    def glyph(ch):
        mask=Image.new('L',(378,382));p=ImageDraw.Draw(mask)
        x,y,r,b=p.textbbox((0,0),ch,font=face)
        p.text(((378-x-r)/2,(352-y-b)/2),ch,fill=255,font=face)
        card=Image.new('RGBA',mask.size)
        def dilate(a,n):
            for j in range(n):a=a.filter(ImageFilter.MaxFilter(5))
            return a
        outer=dilate(mask,9)
        mid=dilate(mask,7)
        rim=dilate(mask,3)
        for y0,c,m in [(27,ink,outer),(22,gold,outer),(17,ink,outer),(11,ink,outer),(5,ink,outer),(0,gold,outer),(0,front,mid),(8,ink,rim),(2,'#f48b16' if not s else '#879bd8',rim),(0,'#fffad6',dilate(mask,1))]:
            card.paste(c,(0,y0,378,382+y0),m)
        tones=[[255,255,251],[255,250,202],[255,220,101],[255,157,22],[255,210,72]] if not s else [[255,255,255],[236,255,255],[141,241,255],[85,182,255],[183,251,255]]
        rows=np.arange(382)
        color=np.stack([np.interp(rows,[59,146,180,245,296],q) for q in np.array(tones).T],-1)
        color=np.broadcast_to(color[:,None],(382,378,3)).copy()
        raised=np.asarray(mask.filter(ImageFilter.GaussianBlur(4))).astype('f')
        color-=np.clip(-np.gradient(raised,axis=0)*2,-60,68)[:,:,None]
        card.paste(Image.fromarray(np.uint8(np.clip(color,0,255))),(0,0),mask)
        return card
    for i,ch in enumerate('圣诞快乐'):
        a=[9,3,-4,-10][i]
        card=glyph(ch).rotate(a,Image.Resampling.BICUBIC)
        im.alpha_composite(card,(int(W/2-189+(i-1.5)*277),[49,2,0,48][i]))
    small=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',75)
    for j,ch in enumerate(['喜乐常伴','岁岁平安'][s]):
        x=W//2+(j-1.5)*114
        d.text((x,426),ch,font=small,fill='#fffbdd' if not s else '#e2ffff',anchor='mm',stroke_width=5,stroke_fill=ink)
    return im

def village():
    # Multiple independent strata of pine boughs, rooftops, windows and bokeh.
    rng=np.random.default_rng(655)
    W,H=3080,1600
    im=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(im)
    def dot(x,y,r,c):d.ellipse((x-r,y-r,x+r,y+r),fill=c)
    def pine(x,y,h,pal,lights=False):
        for j in range(10):
            k=j/10
            y1=y-h+k*h*.86
            r=(k+.088)*h*.28
            for sign in [-1,1]:
                end=x+r*sign
                pts=[(x,y1-h*.05),(end,y1+.225*h),(x,y1+.207*h)]
                d.polygon(pts,pal[0])
                for z in range(8):
                    u=(z+1)/9
                    bx=x+r*sign*u
                    by=y1+.19*h*u
                    d.line((x,y1+.10*h*u,bx,by),fill=pal[0],width=max(2,int(r*.108)))
                    dot(bx,by,max(2,r*.078),pal[1] if z%2 else pal[0])
            if lights:
                for n in range(int(11*k+1)):
                    u=rng.uniform(-1,1)
                    dot(x+r*u,y1+.21*h+.035*h*cos(u*2-2*j),rng.uniform(4,13),rng.choice(['#ff984b','#ffc664','#f67338','#ffe095','#f24455','#67c6ce']))
    for i in range(108):
        x=rng.uniform(0,W)
        pine(x,1250,340+rng.uniform(0,314)+184*cos(x/382),['#194367','#275474'])
    d.rectangle((0,1195,W,H),fill='#1c3559')
    for i in range(27):
        x=i*125+25;y=rng.integers(1040,1200)
        r=rng.integers(84,155)
        d.rectangle((x-r,y,x+r,y+320),rng.choice(['#362846','#171e3d','#362e4d']))
        d.rectangle((x+r*.38,y-r*1.1,x+r*.67,y),'#23213d')
        d.polygon([(x-r,y),(x,y-r),(x+r,y)],fill='#312845')
        d.line([(x-r*1.15,y),(x,y-r*1.15),(x+1.15*r,y)],fill='#6b82aa',width=20)
        dot(x,y-r*.36,16,'#ffb060')
        for k in [-1,0,1]:
            for j in range(2):
                a=x+r*.62*k;b=y+32+j*92
                d.rounded_rectangle((a-16,b,a+16,b+53),7,fill=rng.choice(['#eb7d36','#ffe692','#f19450','#533846']))
                d.line((a,b,a,b+53),'#5a3751',3);d.line((a-16,b+22,a+16,b+22),'#5a3751',3)
    for x,h in [(0,1100),(295,1000),(494,1360),(792,910),(998,621),(1440,394),(1760,432),(2248,792),(2488,1264),(2800,960),(3050,1360)]:
        pine(x,1450,h,['#072334','#123c50'],h>600)
    d.rectangle((0,1420,W,H),'#091b2c')
    for i in range(146):
        x=rng.uniform(0,W)
        y=rng.uniform(1170,1570)
        dot(x,y,rng.uniform(3,18),rng.choice(['#e77648','#ffc461','#49afd2','#ffed9c']))
    for j in range(48):
        x=j*68;y=220+145*sin(x/324.)
        if 808<x<2205:continue
        dot(x,y,11+rng.random()*9,'#ffc775')
    im=im.convert('RGBa').filter(ImageFilter.GaussianBlur(12)).convert('RGBA')
    return im
