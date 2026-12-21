from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon'
p=root/'knit_v5/11_sock/review'
m=np.load(p/'mesh.npz');vs=m['vs'];tri=m['tri'];uv=m['uv'];im=np.array(Image.open(next((root/'knit_v4/11_sock').glob('*BaseColor*png'))))
a,b=(uv.mean(1)*4096).astype(int).T;color=im[4095-b,a,:3].astype(float)
c=np.array([np.median(color[(tri==i).any(1)],0) if (tri==i).any() else [0,0,0] for i in range(2696)])
x,y,z=vs[:len(c)].T;r,g,b=c.T
for k,mask in [('cane',(z>218)&(x<-29)&(y<4)),('coal',(z>76)&(z<178)&(x>-17)&(x<66)&(y<-40)&((r-g<50)|(r<110))),('patch',(z>95)&(z<182)&(x<-78)&(g>r*.66)),('stitch',(z>78)&(x>-70)&(g>r*.73)&(r>135)),('defect',(np.linalg.norm(vs[:len(c)]-[-126,13,145],axis=1)<9))]:
    with (p/(k+'.txt')).open('w') as f:
        for i in np.argsort(-z):
            if mask[i] and r[i]>0:print(i,*vs[i].round(1).tolist(),*c[i].astype(int).tolist(),file=f)
    s=np.where(mask&(r>0))[0];print(k,len(s))
def ray(origin,side,up,fwd,step,sx,sy,title):
    q=(vs[tri]-origin)@np.stack([side,up,fwd],1)
    d=np.full((2*sy+1,2*sx+1),-999.);col=np.zeros((*d.shape,3))
    for t,w in zip(q,color):
        ll,hh=np.floor(t[:,:2].min(0)/step).astype(int),np.ceil(t[:,:2].max(0)/step).astype(int)
        x,y=max(-sx,ll[0]),max(-sy,ll[1]);xx,yy=min(sx,hh[0]),min(sy,hh[1])
        if x>xx or y>yy:continue
        W=np.vstack([t[:,:2].T,[1]*3])
        if abs(np.linalg.det(W))<1e-5:continue
        for i in range(y,yy+1):
            for j in range(x,xx+1):
                bc=np.linalg.solve(W,[j*step,i*step,1]);dep=t[:,2]@bc
                if min(bc)>=-1.e-6 and dep>d[sy-i,j+sx]:d[sy-i,j+sx]=dep;col[sy-i,j+sx]=w
    print(title);print('   ',''.join('%4d'%(j*step) for j in range(-sx,sx+1)))
    for i,D in enumerate(d):
        print('%3d '%((sy-i)*step),''.join('%4d'%round(u) if u>-999 else '   -' for u in D))
    for i,D in enumerate(col):
        print('%3d '%((sy-i)*step),''.join('  '+(' #' if r-g>55 and r>140 else ' *' if max(r,g,b)<85 else ' b' if g>r else ' +' if r<160 else ' .') for r,g,b in D))
ray([-27,0,136],[.46,-.888,0],[0,0,1],[-.888,-.46,0],6,10,9,'patch')
ray([21,0,126],[1,0,0],[0,0,1],[0,-1,0],5,8,8,'coal')
