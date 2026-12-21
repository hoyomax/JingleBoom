"""Static opening miniatures. Draw single atlases with a separate pass only where optical depth matters."""
import sys,io,hashlib,json,math
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path.extend([str(root/'Tools/HatMotion'),str(root/'Tools/ArtPolish')])
from model import read_glb
from throws_pbr import read,dump,png
out=root/'output/GiftMini'
assets=root/'app/src/main/assets'
dest=assets/'opening/mini'
dest.mkdir(exist_ok=True,parents=True)
catalog=json.loads((assets/'winter/catalogue.json').read_bytes())
src=[assets/'winter'/f'hat_{i}.glb' for i in range(1,13)]+[assets/'props'/(n+'.glb') for n in 'snow pig clock coal cookie turkey'.split()]
def content(p):
    g,b=read(p)
    def fetch(t):
        v=g['bufferViews'][g['images'][g['textures'][t['index']]['source']]['bufferView']]
        return Image.open(io.BytesIO(b[v['byteOffset']:v['byteOffset']+v['byteLength']]))
    return [(g['materials'][pr['material']],fetch) for n in g['nodes'] if 'mesh' in n for pr in g['meshes'][n['mesh']]['primitives']]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def coal_eye(t):
    v,u=np.mgrid[-.5:.5:256j,-.5:.5:256j]
    def mask(x,y,r):return np.clip((r-np.hypot(u-x,v-y))*200+.5,0,1)[:,:,None]
    c=np.zeros((256,256,3))+[252,245,234]
    for x,y,r,col in [(.065,.025,.187,[66,39,25]),(.065,.025,.159,[23,17,20]),(.008,-.042,.047,[255,255,255]),(.131,.068,.021,[248,240,226])]:
        a=mask(x,y,r);c=c*(1-a)+a*col
    return Image.fromarray(c.astype('uint8'))
def regions(keys,parts,main,size):
    if len(keys)==1:return {main:(0,0,size,size)}
    sub=[k for k in keys if k!=main]
    row=152 if len(sub)<7 else 208
    slots={main:(0,0,size,size-row)}
    rows=[sub] if len(sub)<7 else [sub[:6],sub[6:]]
    for j,items in enumerate(rows):
        last=0;weights=[]
        for k in items:
            m=parts[k][0];q=m['pbrMetallicRoughness']
            weights.append((2.2 if 'Eyes' in m['name'] else 1.) if 'baseColorTexture' in q else .19)
        for k,x in zip(items,np.rint(size*np.cumsum(weights)/sum(weights)).astype(int)):
            slots[k]=(last,size-row+row*j//len(rows),x-last,row//len(rows))
            last=x
    return slots
def build(i):
    rows=dict(np.load(out/f'{i}.npz'))
    parts=content(src[i])
    if i==15:parts.append((dict(name='MAT_MiniEyes',pbrMetallicRoughness=dict(baseColorTexture=dict(index=0))),coal_eye))
    if i==0:
        for item in catalog['tree']['balls']:parts+=content(src[0].parent/item['asset'])
    keys=list(map(int,rows))
    main={13:3,14:1,15:1,16:1}.get(i,0)
    size=256 if i==12 else 512
    atlas=np.full((size,size,4),255,'uint8')
    props=np.zeros((size,size,3),'uint8');props[:]=[255,151,0]
    glow=np.zeros((size,size,3),'uint8')
    blocks=regions(keys,parts,main,size)
    shade=[[],[]];breakdown={}
    for k in keys:
        a=rows[str(k)].copy()
        m,get=parts[k];p=m['pbrMetallicRoughness'];name=m['name']
        trans=(i==5 and k in (1,3,4,5,6)) or (i==14 and k==0)
        x,y,w,h=blocks[k];pad=min(4,(w-2)//2)
        x+=pad;y+=pad;w-=pad*2;h-=pad*2
        uv=a[:,6:]
        tint=np.array(p.get('baseColorFactor',[1,1,1,1]),float)
        tint[:3]=np.maximum(0,tint[:3])**(1/2.2)
        if 'baseColorTexture' in p:
            im=get(p['baseColorTexture'])
            lo=np.floor(uv.min(0)+1.e-4)
            span=np.maximum(1,np.ceil(uv.max(0)-1.e-4)-lo).astype(int)
            ww,hh=np.maximum([1,1],np.ceil([w,h]/span).astype(int))
            sm=im.resize((int(ww),int(hh)),Image.Resampling.LANCZOS,reducing_gap=2.4).convert('RGBA')
            cell=np.tile(np.array(sm),(span[1],span[0],1))[:h,:w]
            uv[:]=np.clip((uv-lo)*[ww,hh]/[w,h],0,1)
        else:
            cell=np.full((h,w,4),255,'uint8')
            uv[:]=.5
        cell=np.rint(cell*tint).clip(0,255).astype('uint8')
        if not trans:cell[:,:,3]=255
        if 'ThermoReadout' in name:cell[:,:,3]=np.minimum(255,cell[:,:,3].astype(int)*2)
        if 'ThermoBulb' in name:cell[:]=[249,52,65,255]
        if 'ThermoBulb' in name or 'ThermoRed' in name:
            glow[y-pad:y+h+pad,x-pad:x+w+pad]=[180,36,36]
        if i==15 and 'emissiveTexture' in m:
            glow[y:y+h,x:x+w]=np.asarray(get(m['emissiveTexture']).resize((w,h),Image.Resampling.LANCZOS).convert('RGB'))
        if 'Eyes' in name and i==0:
            dark=cell[:,:,1]<188
            cell[dark,1:3]=(.55*cell[dark,1:3]).astype('uint8')
        if i==0 and k==1:
            cell[:,:,:3]=np.maximum(cell[:,:,:3],[106,74,19])
        matmap=props[y-pad:y+h+pad,x-pad:x+w+pad]
        if 'metallicRoughnessTexture' in p and i in (0,2,6,7,8,9,13,14,15,17):
            tex=get(p['metallicRoughnessTexture']).resize((w,h),Image.Resampling.BILINEAR,reducing_gap=2.2).convert('RGB')
            mask=np.asarray(tex).astype(float)
            mask[:,:,0]=255
            mask[:,:,1]=np.clip(mask[:,:,1]*p.get('roughnessFactor',1),56,210)
            mask[:,:,2]*=p.get('metallicFactor',1)*.78
            matmap[:]=np.pad(mask,((pad,pad),(pad,pad),(0,0)),mode='edge')
        elif 'Ornament' in name or 'Brass' in name or 'Steel' in name:matmap[:]=[255,65,192]
        elif 'Eyes' in name or 'RubyNose' in name:matmap[:]=[255,62,0]
        if trans:matmap[:]=[255,55,0]
        atlas[y-pad:y+h+pad,x-pad:x+w+pad]=np.pad(cell,((pad,pad),(pad,pad),(0,0)),mode='edge')
        uv[:]=([x+.5,y+.5]+uv*[w-1,h-1])/size
        shade[int(trans)].append(a)
        breakdown[str(k)+' '+name]=len(a)//3
    allxyz=np.concatenate(shade[0]+shade[1])[:,:3].astype(float)
    center=(allxyz.max(0)+allxyz.min(0))/2.
    rel=allxyz-center
    scale=min(.10497/np.linalg.norm(rel[:,[0,2]],axis=1).max(),.23495/np.ptp(rel[:,1]))
    g=dict(asset=dict(version="2.0",generator="XmasSpace GiftMini"),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name=f'Mini_{i:02d}')],
          meshes=[dict(primitives=[])],materials=[],accessors=[],bufferViews=[],textures=[dict(source=0)],images=[])
    buf=[]
    def acc(x,t,idx=False):
        arr=np.ascontiguousarray(x,dtype='<u2' if idx else '<f4')
        view=len(buf)
        g['bufferViews'].append(dict(buffer=0,target=34963 if idx else 34962))
        g['accessors'].append(dict(bufferView=view,componentType=5123 if idx else 5126,type=t,count=len(arr),
            min=arr.reshape(len(arr),-1).min(0).tolist(),max=arr.reshape(len(arr),-1).max(0).tolist()))
        buf.append(arr.tobytes());return len(g['accessors'])-1
    for j,grp in enumerate(shade):
        if not grp:continue
        v,ids=np.unique(np.vstack(grp),axis=0,return_inverse=True)
        v[:,:3]=(v[:,:3]-center)*scale
        nn=np.linalg.norm(v[:,3:6],axis=1)
        v[nn<1e-7,3:6]=[0,1,0]
        v[:,3:6]/=np.linalg.norm(v[:,3:6],axis=1,keepdims=True)
        pr=dict(indices=acc(ids.reshape(-1),'SCALAR',True),attributes=dict(POSITION=acc(v[:,:3],'VEC3'),NORMAL=acc(v[:,3:6],'VEC3'),TEXCOORD_0=acc(v[:,6:],'VEC2')),material=j)
        g['meshes'][0]['primitives'].append(pr)
        mat=dict(name='MAT_MiniIce' if j else 'MAT_Mini',pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),
                 roughnessFactor=.19 if j else {9:.31,13:.35,14:.41,15:.57,17:.4}.get(i,.57),metallicFactor=.29 if i in (9,13) else 0))
        if j:mat.update(alphaMode='BLEND')
        if i==12:mat['emissiveFactor']=[.067,.145,.22]
        if i==5 and j:mat['emissiveFactor']=[.04,.08,.11]
        if i==14 and j:mat['emissiveFactor']=[.049,.089,.12]
        g['materials'].append(mat)
    def addimg(data,name):
        if g['images']:g['textures'].append(dict(source=len(g['images'])))
        g['images'].append(dict(bufferView=len(buf),mimeType='image/png',name=name))
        g['bufferViews'].append(dict(buffer=0));buf.append(png(data))
    addimg(atlas if shade[1] else atlas[:,:,:3],'Color')
    if i in (0,2,6,7,8,9,13,14,15,17):
        addimg(np.asarray(Image.fromarray(props).resize((256,256),Image.Resampling.BILINEAR)),'Surface')
        for mat in g['materials']:mat['pbrMetallicRoughness'].update(metallicRoughnessTexture=dict(index=1),roughnessFactor=1,metallicFactor=1)
    if i==12:
        m,get=parts[0]
        tex=np.array(get(m['normalTexture']).resize((248,248),Image.Resampling.LANCZOS).convert('RGB')).astype(float)
        n=tex/127.5-1;n/=np.maximum(np.linalg.norm(n,axis=2,keepdims=True),.001)
        addimg(np.pad((n+1)*127.5,((4,4),(4,4),(0,0)),mode='edge'),'SnowGrain')
        g['materials'][0]['normalTexture']=dict(index=1,scale=1.05)
        tex=np.array(get(m['emissiveTexture']).resize((248,248),Image.Resampling.LANCZOS).convert('RGB'))
        addimg(np.pad(tex,((4,4),(4,4),(0,0)),mode='edge'),'SnowReturn')
        g['materials'][0].update(emissiveTexture=dict(index=2),emissiveFactor=[1,1,1])
    if i in (5,15):
        addimg(np.asarray(Image.fromarray(glow).resize((256,256),Image.Resampling.BILINEAR)),'Glow')
        g['materials'][0].update(emissiveTexture=dict(index=len(g['images'])-1),emissiveFactor=[.76,.43,.10])
    p=out/f'{i}.glb'
    dump(p,g,buf)
    gg,r,digest=read_glb(p)
    xyz=np.vstack([r(q['attributes']['POSITION'])for q in gg['meshes'][0]['primitives']])
    extent=np.ptp(xyz,axis=0).astype(float)
    radius=float(np.linalg.norm(xyz[:,[0,2]],axis=1).max())
    assert np.isfinite(xyz).all() and radius<=.105 and extent[1]<=.235 and abs(xyz.max(0)+xyz.min(0)).max()<1e-6
    record=dict(id=i,file=f'{i}.glb',source=src[i].relative_to(assets).as_posix(),name=src[i].stem,source_sha256=sha(src[i]),sha256=digest,
             size_xyz_m=extent.tolist(),width_m=extent[0],height_m=extent[1],depth_m=extent[2],horizontal_radius_m=radius,
             scale=scale,center_xyz_m=center.tolist(),offset_xyz_m=(-scale*center).tolist(),yaw_degrees=0,triangles=sum(breakdown.values()),materials=len(g['materials']),
             textures=[[size,size]]+[[256,256]]*(len(g['images'])-1),bytes=p.stat().st_size,parts=breakdown)
    (out/f'{i}.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
    print(i,record['triangles'],round(scale,4),np.round(extent,3),flush=True)
def ready():
    items=[json.loads((out/f'{i}.json').read_bytes())for i in range(18)]
    for item in items:
        assert item['sha256']==sha(out/item['file']) and item['source_sha256']==sha(assets/item['source'])
        assert item['triangles']<=2000
    for item in items:
        if (dest/item['file']).exists() and sha(dest/item['file'])==item['sha256']:continue
        tmp=out/'stage.tmp';tmp.write_bytes((out/item['file']).read_bytes());tmp.replace(dest/item['file'])
        assert sha(dest/item['file'])==item['sha256']
    rec=dict(ready=True,version=2,static=True,preview='front.png',units='m',up='+Y',front='+Z',path=dest.relative_to(root).as_posix(),count=18,
       transform='mini_xyz = scale * (source_xyz - center_xyz_m) = scale * source_xyz + offset_xyz_m. Source space includes node transforms.',
       order=[i['name'] for i in items],items=items,triangles=sum(i['triangles']for i in items),bytes=sum(i['bytes']for i in items))
    tmp=out/'ready.pending';tmp.write_text(json.dumps(rec,indent=2),encoding='utf-8');tmp.replace(out/'ready.json')
if __name__=='__main__':
    if '--commit' not in sys.argv:
        for i in [int(x) for x in sys.argv[1:] if not x.startswith('--')] or range(18):build(i)
    if '--stage' not in sys.argv:ready()
