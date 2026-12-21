from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
p=Path(__file__).resolve().parents[1]
files=[p/k for k in ['HOYO-BooM.blend','HOYO-BooM.glb','HOYO-BooM.png','HOYO-BooM.mp4','HOYO-BooM.wav','Bow.png','Fire.png','Cutaway.png','使用说明.md']]
files+=list((p/'Textures').glob('*.png'))
files+=[p/'Source'/k for k in ('build.py','test.py','motion.py','bow.py','decor.py','delivery.py','studio.py','paint.py','readback.py','inspect_glb.py','sound.py')]
files+=[p/'Check'/k for k in ['validation.json','roundtrip.json']]
bundle=p/'HOYO-BooM_Package.zip'
with ZipFile(bundle,'w',ZIP_STORED) as z:
    for f in files:z.write(f,'HOYO-BooM/'+f.relative_to(p).as_posix())
with ZipFile(bundle) as z:
    assert z.testzip()==None
    print(len(z.namelist()),'files /',round(bundle.stat().st_size/1e6,1),'MB / all CRCs verified')

