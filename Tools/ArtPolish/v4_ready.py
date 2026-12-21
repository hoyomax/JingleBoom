from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
import json,sys,hashlib
root=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon'
def board(items,dest,size):
    canvas=Image.new('RGB',(len(items)*(size+16)+16,size+90),'#101f2c')
    dw=ImageDraw.Draw(canvas)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',27)
    for k,(f,title) in enumerate(items):
        left=16+(size+16)*k;im=Image.open(f)
        dw.text((left+10,18),title,font=font,fill='#dbf5ff')
        canvas.paste(im.resize((size,size),Image.Resampling.LANCZOS),(left,70))
    canvas.save(dest)
i=int(sys.argv[1]);p=root/('ice_v4/06_frozen_ice' if i==6 else 'knit_v4/11_sock')
ref=next(root.glob(f'{i:02}_*.png'))
report=json.loads((p/'validation.json').read_text(encoding='utf8'))
assert report['roundtrip'] and report['eye_and_rig_match'] and report['skin_joints']==12
files=[p.name+'.glb',p.name+'.blend','validation.json','hero.png','compare.png']
info=dict(status='ready',ready=True,name=p.name,glb=files[0],blend=files[1],validation=files[2],reference=str(ref),comparison='compare.png',units='m',coordinates='glTF Y-up local',glb_sha256=report['glb_sha256'])
if i==6:
    board([(ref,'06   /   设计原画'),(p/'hero.png','06   /   双层冰晶  ·  0°C')],p/'compare.png',1024)
    info.update(thermo='thermo.json',preview='front.png',front_preview='front.png',front_preview_path=str(p/'front.png'),liquid='MAT_ThermoRed',start_celsius=0,target_celsius=36,full_celsius=40,target_fraction=0.9)
    files+=['thermo.json','thermo.png','front.png']
else:
    source=root/'finish_v2/11_sock'
    board([(source/'before.png','11   /   原始破口'),(source/'face.png','11   /   上版'),(p/'face.png','11   /   修复后  ·  翻边与散线')],p/'compare.png',800)
    info.update(preview='face.png',side='side.png',blink='blink.png');files+=['face.png','side.png','blink.png']
info['files']={f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in files}
assert info['files'][files[0]]==info['glb_sha256']
temp=p/'ready.pending';temp.write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8');temp.replace(p/'ready.json')
print('READY',p)
