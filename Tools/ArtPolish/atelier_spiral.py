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

t=uv.mean(1).astype(int);a=color[t[:,1]%H,t[:,0]%W].astype('f');X,Y,Z=pos.mean(1).T
r,g,b=a.T
for z in np.arange(0,211,10):
 m=(r>126)&(g>88)&(b<g*.7)&(abs(Z-z)<5)
 vals=np.rint(np.degrees(np.arctan2(X[m],-Y[m]))).astype(int)
 print(z,len(vals),np.sort(vals)[::max(1,len(vals)//18)])
