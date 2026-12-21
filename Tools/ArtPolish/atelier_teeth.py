"""Bake continuous object-space PBR corrections back into the original 4K UV layout."""
import sys,io,struct,json,numpy as np
from pathlib import Path
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon'
qa=root/'atelier_v7/_qa'
i=int(sys.argv[1]);f=np.load(qa/f'geo{i}.npz');xyz=f['xyz'];pos=f['pos'];ids=f['ids']
file=next((root/{1:'thermo_v3',6:'ice_v4'}.get(i,'finish_v2')).glob(f'{i:02d}_*/??_*.glb'))
b=file.read_bytes();s=struct.unpack_from('<I',b,12)[0]+20;m=json.loads(b[20:s])
maps={}
for name in ('BaseColor','Normal','ORM'):
    im=next(z for z in m['images'] if name+'_4K' in z['name'])
    v=m['bufferViews'][im['bufferView']];a=s+8+v.get('byteOffset',0)
    maps[name]=(f'{i}_{name}.png',np.array(Image.open(io.BytesIO(b[a:a+v['byteLength']])).convert('RGB')))
_,color=maps['BaseColor'];_,norm=maps['Normal'];_,orm=maps['ORM']
H,W=color.shape[:2];uv=f['uv']*np.array([W,H],'f')

j=ids==0;theta=np.arctan2(pos[:,:,0],-pos[:,:,1]);p=xyz.mean(1);x,z,d=p.T
t=uv.mean(1).astype(int);c=color[t[:,1]%H,t[:,0]%W].astype('f');r,g,b=c.T
for t in np.arange(-65,-31,3):
 sel=(abs(z-t)<2)&(abs(x)<33)&(d>-34)&(g>88)
 if sel.sum(): print(t,np.rint(p[sel][:,[0,2]]).astype(int).tolist()[:9])
