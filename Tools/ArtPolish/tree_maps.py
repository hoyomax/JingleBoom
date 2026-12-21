"""Rescale only the individual light swatches. Preserve the other atlas regions."""
from pathlib import Path
from PIL import Image
import numpy as np,json
root=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon'
name='01_xmas_tree';out=root/'thermo_v3'/name
uv=[(.7602,.4731),(.8281,.4731),(.6922,.4731),(.8961,.4731),(.9641,.4731),(.7839,.3882),(.8723,.3882),(.9539,.3882),(.7856,.3882)]
data={}
for f in (root/'finish_v2'/name/'textures_4k').glob('*.png'):
    obj=Image.open(f);a=np.array(obj)
    key=f.stem.split('_')[-2];print(key,obj.mode)
    if key=='Normal':continue
    for k,(u,v) in enumerate(uv):
        x,y=int(u*obj.width),int((1-v)*obj.height)
        pixel=a[y,x,:3].astype(float) if k!=8 else np.array(data['5'][key])*255
        data.setdefault(str(k),{'uv':[u,v]})[key]=[round(z/255,6) for z in pixel]
        if key=='ORM':continue
        if k<5:
            # Palette islands have 278px pitch, lights have point UVs.
            box=a[y-91:y+91,x-110:x+110,:3]
            box[:]=np.rint(box.astype(float)*(.76 if key=='BaseColor' else .235)).astype('uint8')
        else:
            a[y-64:y+64,x-79:x+79,:3]=[27,52,37] if key=='BaseColor' else [0,0,0]
    if key!='ORM':Image.fromarray(a).save(out/f.name.replace('T_01','T_Low01'),compress_level=3)
print(data)
(out/'swatches.json').write_text(json.dumps(data,indent=2),encoding='utf8')
