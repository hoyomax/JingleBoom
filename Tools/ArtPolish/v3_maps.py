"""Thermometer scale in millimetres, and isolated atlas swatches for the new props."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np,sys
root=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon'
def thermo():
    name='06_frozen_ice';out=root/'thermo_v3'/name
    for f in (root/'finish_v2'/name/'textures_4k').glob('*.png'):
        a=np.array(Image.open(f).convert('RGB'))
        clear=[0,0,0] if 'Emissive' in f.name else [128,128,255] if 'Normal' in f.name else [255,180,0] if 'ORM' in f.name else [223,238,249]
        # The retained beanie occupies only the lower-left 3/4 x 3/4 UV tile.
        a[:1024]=clear;a[:,3072:]=clear
        if 'BaseColor' in f.name:
            r,g,b=a.transpose(2,0,1)
            old=(r>1.14*g)&(r>1.08*b)&(r>50)
            a[old]=[220,232,242]
        Image.fromarray(a).save(out/f.name.replace('T_06','T_Dial06'),compress_level=3)
    S=32;left=-8.5;right=18;top=127;bottom=7
    def pos(x,z):return (round((x-left)*S),round((top-z)*S))
    im=Image.new('RGB',pos(right,bottom),'#f7fbff');d=ImageDraw.Draw(im)
    def rect(x,z,X,Z,rad,c):
        d.rounded_rectangle((pos(x,Z),pos(X,z)),radius=int(rad*S),fill=c)
    navy='#112c4a';blue='#116091';red='#bb1324'
    rect(-5.55,12,5.25,117,5.2,'#a5bdd4')
    rect(-5.12,12.45,4.81,116.55,4.7,'#dcecf5')
    rect(-3.91,12.85,3.91,116.25,3.86,'#b7d6e6')
    rect(-3.47,13,3.47,115.81,3.27,'#ecf6f7')
    for n in range(0,37,2):
        z=27+(111-27)*n/36
        major=n in (0,36);mid=n%6==0
        ink=red if n==36 else blue if n==0 else navy
        width=1.16 if major else .78 if mid else .46
        rect(3.92 if major else 5.25,z-width/2,7.4 if major else 11 if mid else 8.03,z+width/2,.13,ink)
    def label(x,z,s,size,color):
        font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',round(size*S))
        a,b,x1,y1=d.textbbox((0,0),s,font=font)
        h,k=pos(x,z)
        d.text((h-(x1+a)*.5,k-(y1+b)*.5),s,font=font,fill=color)
    label(11.8,27,'0',11.4,blue)
    label(12.24,111,'36',8.35,red)
    label(5,121.2,'°C',7.8,navy)
    im.resize((424,1920),Image.Resampling.LANCZOS).save(out/'T_06_Dial.png')
if __name__=='__main__':
    if '6' in sys.argv:thermo()
