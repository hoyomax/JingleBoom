"""Final game copies and a self-contained GLB review archive."""
from game_art import *
from throw_probe import geometry,rot
from contact import intersects
from PIL import ImageDraw,ImageFont
work=OUT/'v2'
g,r,h=read_glb(work/'cookie.glb')
body,fi,_,_=geometry(work/'cookie.glb',1)
candy,ti,_,_=geometry(work/'cookie.glb',0)
p=g['nodes'][0]
for factor in [1.,1.015]:
    tc=(candy*np.asarray(p['scale'])*factor)@rot(p['rotation']).T+np.array(p['translation'])*1000
    assert not intersects(np.vstack([body,tc]),fi,ti.astype(int)+len(body))
blink=g['animations'][0]
assert blink['name']=='Blink' and g['nodes'][blink['channels'][0]['target']['node']]['name']=='GingerBlink'
ch=blink['samplers'][0]
qa=read(work/'cookie_qa.json')
assert np.allclose(r(ch['input']),qa['timeline']) and np.allclose(r(ch['output']).reshape(-1,4),qa['keys'])
assert len(g['meshes'][2]['primitives'][0]['targets'])==4
for k in ('cookie','clock'):
    sync(work/(k+'.glb'),OUT/'mobile'/(k+'.glb'))
data=prop_data()
report=dict(ready=True,version=2,models=data,preview='Lineup_v2.jpg',units='m',up='+Y',front='+Z',origin='bounding box centre',
    snow_diameter=.098,other_max_extent=.118,blink=dict(node='GingerBlink',clip='Blink',seconds=5,keys='v2/cookie_qa.json'))
for x in data:print(x['file'],x['sha256'],x['triangles'])
board=Image.new('RGB',(1464,1056),'#0c1e2b')
draw=ImageDraw.Draw(board)
font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',27)
for i,rec in enumerate(data):
    k=Path(rec['file']).stem
    src=work if k in ('clock','cookie') else OUT
    x=16+i%3*482;y=16+i//3*520
    draw.rounded_rectangle((x,y,x+466,y+502),radius=24,fill='#0e394c')
    im=Image.open(src/(k+'.png')).convert('RGBA').resize((448,448),Image.Resampling.LANCZOS)
    board.paste(im,(x+9,y+6),im)
    draw.text((x+233,y+467),rec['title'],font=font,fill='#fff1d9',anchor='mm')
board.save(OUT/'Lineup_v2.jpg',quality=96)
doc(OUT/'ready.json',report)
with zipfile.ZipFile(OUT/'Throws_v2.zip','w') as z:
    for rec in data:z.write(OUT/'mobile'/rec['file'],'props/'+rec['file'])
    for file in ['Lineup_v2.jpg','ready.json','v2/cookie_qa.json']:z.write(OUT/file,file)
with zipfile.ZipFile(OUT/'Throws_v2.zip') as z:assert z.testzip() is None
print('All six verified, Blink timings match GLB; no candy collision.')
