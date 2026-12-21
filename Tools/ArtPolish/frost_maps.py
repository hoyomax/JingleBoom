"""Original crystal facet finish with variable clear central panes and frost at the edges."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np,sys,json,math
root=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon'
out=root/'ice_v4/06_frozen_ice'
def frost():
    N=512;atlas=Image.new('RGBA',(3*N,3*N));rng=np.random.default_rng(671)
    for k in range(9):
        y,x=np.mgrid[:N,:N]/(N-1)
        dx=np.minimum(x,1-x);dy=np.minimum(y,1-y)
        d=np.minimum(dx,dy)
        grain=rng.normal(0,1,d.shape)
        clouds=np.zeros_like(d)
        for q in [6,14,48,93,210]:
            noise=rng.normal(0,1,(q,q)).astype('f')
            clouds+=np.asarray(Image.fromarray(noise).resize((N,N),Image.Resampling.BICUBIC))/math.sqrt(q/6)
        tone=[(50,119,148),(68,169,190),(36,115,153),(145,192,215),(84,169,192),(61,154,198),(90,194,228),(128,216,238),(135,217,239)][k]
        tint=np.empty((N,N,3));tint[:]=tone
        a=[.008,.026,.079,.125,.165,.245,.26,.08,.27][k]+np.zeros_like(d)
        def lay(c,w):
            w=np.clip(w,0,1)
            tint[:]=(1-w[:,:,None])*tint+w[:,:,None]*c
        if k<7:
            # Non-repeating angular separation, broken frost, clear face window.
            line=np.exp(-np.maximum(0,d-.012)*[300,240,190,180,135,150,165][k])
            haze=np.clip((.155-d)*6,0,1)**2*np.clip(.32+clouds*.22+grain*.25,0,1)
            flash=np.clip((x+y-.95)*1.6,0,1)*.21
            lay([184,244,251],flash+.48*haze)
            lay([234,255,255],line*.86)
            a+=line*[0,.135,.184,.21,.24,.21,.27][k]+haze*[.015,.06,.18,.33,.28,.44,.60][k]
            if k==0:tint[:]=[55,119,148];a[:]=.006
            if k>1:
                a+=.027*clouds+.025*grain
                sl=x*(.53+.04*k)+y-(.37+.15*(k%3))
                glint=(sl>0)*np.exp(-np.maximum(0,sl)*9)*np.clip(clouds*.35+.72,0,1)
                lay([230,253,255],glint*.65);a+=glint*.25
        else:
            # Vertical icicle highlight / clear glass tube, no painted liquid.
            xx=dx*2
            rim=np.exp(-xx*6.7)*.65+np.exp(-((x-.155)/.034)**2)*.48+np.exp(-((x-.94)/.018)**2)*.61
            ice=np.maximum(0,.22-y)*3.9*np.clip(.85+clouds*.43+grain*.25,0,1)
            a+=rim*.78+ice*(.43 if k==8 else .04)
            if k==7:a*=.45 if False else .41
            lay([235,252,255],rim*1.45+ice*.8)
        im=Image.fromarray(np.dstack((tint,a.clip(.003,.95)*255)).astype('uint8'))
        d=ImageDraw.Draw(im)
        if k in (2,3,4,6):
            for j in range(10):
                u,v=int(rng.uniform(42,470)),int(rng.uniform(32,144))
                r=int(rng.choice([2,3,4,7,11]))
                d.ellipse([u-r,v-r,u+r,v+r],fill=(103,174,202,23),outline=(185,246,255,95),width=1)
                d.arc([u-r,v-r,u+r,v+r],206,300,(255,255,255,196),max(1,r//4))
        if k in (2,5):
            d.line([(15,296),(156,235),(192,237),(209,198),(267,138)],fill=(238,255,255,111),width=2)
            d.line([(192,237),(246,253),(295,287)],fill=(202,252,255,100),width=1)
        atlas.paste(im,((k%3)*N,(k//3)*N))
    atlas.save(out/'T_Prism.png')
def dial():
    S=38
    def px(x,h):return round((x-3.25)*S),round((118-h)*S)
    im=Image.new('RGBA',px(13.75,19),(189,227,245,50));draw=ImageDraw.Draw(im)
    dark='#082a48';red='#ab1224'
    for t in range(0,41,2):
        z=27+2.1*t
        major=t in (0,36,40)
        w=.94 if major else .61 if t%10==0 else .40
        draw.rounded_rectangle((px(3.36,z+w/2),px(6.22 if major else 8 if t%10==0 else 5.34,z-w/2)),radius=.12*S,fill=red if t==36 else dark)
        if major:
            label=str(t);font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',round(S*6.28))
            u,v=px(9.71,z);a,b,c,d=draw.textbbox((0,0),label,font=font)
            draw.rounded_rectangle((px(6.1,z+3.1),px(13.69,z-3.15)),radius=1.64*S,fill=(240,252,255,211))
            draw.text((u-(a+c)*.5,v-(b+d)*.5),label,font=font,fill=red if t==36 else dark)
    im.resize((243,2280),Image.Resampling.LANCZOS).save(out/'T_Readout.png')
if __name__=='__main__':frost();dial()
