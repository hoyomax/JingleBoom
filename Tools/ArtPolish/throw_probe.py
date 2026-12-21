import sys,io
from throws_pbr import *
sys.path.insert(0,str(ROOT/'Tools/HatMotion'))
from model import read_glb,rot
from PIL import ImageDraw,ImageFont
orig=OUT/'source_mobile'
orig.mkdir(exist_ok=True)
import shutil
for k in ['clock','cookie']:
    if not (orig/(k+'.glb')).exists():shutil.copyfile(OUT/'mobile'/(k+'.glb'),orig/(k+'.glb'))
def geometry(path,idx):
    g,r,h=read_glb(path)
    a=g['meshes'][idx]['primitives'][0]
    attr=a['attributes']
    return r(attr['POSITION']).astype(float)*1000,r(a['indices']).reshape(-1,3),r(attr['TEXCOORD_0']),r(attr['NORMAL'])
def raster(v,f,uv,step=.2):
    d=np.full((1001,1001),-120.,dtype='f')
    atlas=np.zeros((1001,1001,2),'f')
    xy=(v[:,:2]+[100,0])/step
    for ix in f:
        t=xy[ix]
        x,y=t.min(0).astype(int).clip(0,1000)
        x1,y1=t.max(0).astype(int).clip(0,1000)
        if x>838 or x1<180 or y>744 or y1<160:continue
        yy,xx=np.mgrid[y:y1+1,x:x1+1]
        a,b=t[1:]-t[0]
        det=a[0]*b[1]-a[1]*b[0]
        if abs(det)<1.e-8:continue
        qx=xx-t[0,0];qy=yy-t[0,1]
        u=(qx*b[1]-qy*b[0])/det
        w=(qy*a[0]-qx*a[1])/det
        mask=(u>=0)&(w>=0)&(u+w<=1)
        z=v[ix,2]
        depth=z[0]+(z[1]-z[0])*u+(z[2]-z[0])*w
        mask&=d[yy,xx]<depth
        d[yy[mask],xx[mask]]=depth[mask]
        atlas[yy[mask],xx[mask]]=uv[ix[0]]+u[mask,None]*(uv[ix[1]]-uv[ix[0]])+w[mask,None]*(uv[ix[2]]-uv[ix[0]])
    return d,atlas
def view(k):
    p=orig/(k+'.glb')
    v,f,uv,n=geometry(p,1)
    d,atlas=raster(v,f,uv)
    np.savez(OUT/'working'/(k+'_depth.npz'),d=d,uv=atlas)
    g,b=read(p);i=g['textures'][g['materials'][1]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']
    view=g['bufferViews'][g['images'][i]['bufferView']];o=view.get('byteOffset',0)
    tex=np.asarray(Image.open(io.BytesIO(b[o:o+view['byteLength']])).convert('RGB'))
    rgb=tex[((atlas[:,:,1]%1)*len(tex)).astype(int)%len(tex),((atlas[:,:,0]%1)*len(tex)).astype(int)%len(tex)]
    im=Image.fromarray(rgb[::-1]).crop((200,270,800,810)).resize((1080,972))
    draw=ImageDraw.Draw(im,'RGBA')
    for x in range(-60,60,5):
        draw.line([9*(x+60),0,9*(x+60),972],fill=(110,251,245,75))
        draw.text((9*(x+60),4),str(x),fill='cyan')
    for y in range(40,146,5):
        draw.line([0,9*(146-y),1080,9*(146-y)],fill=(110,251,245,75))
        draw.text((5,9*(146-y)),str(y),fill='cyan')
    im.save(OUT/'working'/(k+'_grid.png'))
if __name__=='__main__':view('cookie')
