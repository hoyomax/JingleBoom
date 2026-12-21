"""Periodic boucle relief from curved yarn loops. No dependency on external images."""
from PIL import Image,ImageDraw,ImageFilter
from pathlib import Path
import numpy as np
from math import cos,sin,tau
out=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon/knit_v6/11_sock'
rng=np.random.default_rng(119)
def store(a,file):
    Image.fromarray(np.uint8(np.clip(np.round(a),0,255))).save(out/('T_'+file+'.png'),compress_level=5)
N=1536
def random_field(n):
    a=rng.standard_normal((n,n)).astype('f')
    r=2
    im=Image.fromarray(np.pad(a,r,mode='wrap')).resize((N+4*N//n,)*2,Image.Resampling.BICUBIC)
    b=np.array(im)
    return b[r*N//n:r*N//n+N,r*N//n:r*N//n+N]
def blur(a,r):
    m=np.pad(np.uint8(np.clip(a,0,255)),r*4,mode='wrap')
    return np.array(Image.fromarray(m).filter(ImageFilter.GaussianBlur(r)),dtype='f')[4*r:-4*r,4*r:-4*r]
def tile(h,L):
    # Merge the padding into the opposite edge before cropping.
    view=h[L:L+N,L:L+N]
    view[:L]=np.maximum(view[:L],h[N+L:,L:N+L])
    view[-L:]=np.maximum(view[-L:],h[:L,L:N+L])

    view[:,:L]=np.maximum(view[:,:L],h[L:N+L,N+L:])
    view[:,-L:]=np.maximum(view[:,-L:],h[L:N+L,:L])
    view[:L,:L]=np.maximum(view[:L,:L],h[-L:,-L:])
    view[-L:,-L:]=np.maximum(view[-L:,-L:],h[:L,:L])
    view[:L,-L:]=np.maximum(view[:L,-L:],h[-L:,:L])
    view[-L:,:L]=np.maximum(view[-L:,:L],h[:L,-L:])
    return view
L=156
shape=(N+2*L,)*2
rise=np.zeros(shape,'f');strands=np.zeros(shape,'f')
def stamp(arr,cx,cy,r,power,height):
    a,b=int(cx-r),int(cy-r);w,h=int(cx+r+1),int(cy+r+1)
    u=(np.arange(a,w,dtype='f')-cx)/r
    v=(np.arange(b,h,dtype='f')-cy)/r
    val=(1-u[None,:]**2-v[:,None]**2).clip(0,None)**power
    section=arr[b:h,a:w]
    np.maximum(section,val*height,out=section)
for count,scale in [(24,54),(39,24)]:
    for i in range(count):
        for j in range(count):
            cx,cy=L+N*(np.array([i,j])+rng.uniform(.06,.99,2))/count
            r=scale*rng.uniform(.65,1.22)
            stamp(rise,cx,cy,r,.53,rng.uniform(18,31)*(scale/54)**.5)
            phase=rng.uniform(0,tau)
            for k in range(5 if count==24 else 4):
                ax=cx+r*rng.uniform(-.69,.69);ay=cy+r*rng.uniform(-.68,.68)
                rot=rng.uniform(0,tau);gap=rng.uniform(0,tau)
                a0=rng.uniform(7,16);a1=a0*rng.uniform(.52,1.1)
                width=rng.uniform(3.5,7);lift=rng.uniform(3.4,10.4)
                samples=22
                for t in np.linspace(gap,gap+rng.uniform(2.8,6.4),samples):
                    dx=a0*cos(t)+3*sin(t*2+phase);dy=a1*sin(t)+2.1*cos(t*3+phase)
                    stamp(strands,ax+dx*cos(rot)-dy*sin(rot),ay+dy*cos(rot)+dx*sin(rot),width*(.93+.16*sin(3*t)),.52,lift*(.79+.2*sin(1.37*t+rot)))
big=tile(rise,L);loops=tile(strands,L)
yy,xx=np.indices((N,N),dtype='f')
def turbulence(k):
    return 3.7*random_field(64)+1.43*random_field(128)+.65*random_field(256)
X=xx+turbulence(0);Y=yy+turbulence(1)
x0=np.floor(X).astype(int);y0=np.floor(Y).astype(int)
ax=X-x0;ay=Y-y0
def sample(z):
    a=z[y0%N,x0%N]*(1-ax)+z[y0%N,(x0+1)%N]*ax
    b=z[(y0+1)%N,x0%N]*(1-ax)+z[(y0+1)%N,(x0+1)%N]*ax
    return a*(1-ay)+b*ay
coarse=sample(big);yarn=sample(loops)
fuzz=random_field(512)*.44+random_field(256)*.63+rng.standard_normal(coarse.shape).astype('f')*.19
z=coarse*.89+yarn*.85+fuzz
height=blur(z*5.7+11,1)/5.7
warm=random_field(24)*1.5
depth=height-blur(height*5.7,12)/5.7
ao=np.clip(depth*3.28,-47,12)+np.clip((coarse-17)*1.22,-24,9)
light=ao+np.clip(yarn-3,-3,6)*1.88+fuzz*4.4
color=np.stack([237+light*.79+warm,229+light*.93+warm,213+light*1.02-warm],axis=2)
store(color,'Boucle')
def normal(field,amp):
    x=(np.roll(field,1,1)-np.roll(field,-1,1))*amp
    y=(np.roll(field,-1,0)-np.roll(field,1,0))*amp
    a=np.stack((x,y,np.ones_like(x)),2)
    return 128+127*a/np.linalg.norm(a,axis=2,keepdims=True)
store(normal(height+fuzz*.54,.285),'Boucle_N')
# A small atlas of frayed wool tips with fully opaque bases. The 4 strips
# wrap around the rounded edges in narrow fans with alpha-tested edges.
W=1024;H=256
atlas=Image.new('L',(W,H));d=ImageDraw.Draw(atlas)
for b in range(4):
    start=b*H;xx=np.arange(256)
    floor=205+10*np.cos(xx*.054+b*4)+13*np.sin(xx*.126+b*.63)+37*((xx-128)/128)**4
    d.polygon([(start+int(i),int(y)) for i,y in enumerate(floor)]+[(start+255,255),(start,255)],fill=255)
    for i in range(60):
        u=int(rng.uniform(24,232))
        ang=rng.uniform(0,tau);h=rng.uniform(55,156)
        rx=rng.uniform(5,22);ry=rng.uniform(6,23);s=rng.uniform(-.196,.196)
        path=[]
        for t in np.linspace(0,1,30):
            a=t*8.98+ang
            x=u+rx*sin(a)+s*t*h;y=floor[u]+14-t*h+ry*cos(a)
            path.append((int(start+np.clip(x,1,254)),int(y)))
        d.line(path,fill=255,width=int(rng.integers(3,7)))
    for i in range(32):
        u=int(rng.uniform(35,222));a=rng.uniform(-22,22);h=rng.uniform(80,182)
        d.line([(int(start+u+a*t+5*sin(t*11+i)),int(floor[u]+7-h*t)) for t in np.linspace(0,1,19)],fill=220,width=2)
store(np.dstack((color[:H,:W],np.array(atlas))),'Wisp')
# Mineral dust and shallow, irregular charcoal fracture lines.
N=512
a=random_field(4);b=random_field(13);c=random_field(32);e=random_field(90);pore=random_field(256)
h=a*.72+b*.43+c*.22
crack=np.exp(-np.abs(h)*22)
bright=np.clip(38+a*3+b*2.7+c*2.7+e*3+pore*3.5-11*crack,16,71)
store(np.stack([bright*.9,bright*.955,bright+2],2),'Graphite')
store(normal(h*8+2*e+pore*.85-crack*2,.133),'Graphite_N')
print('wool and charcoal maps baked')
