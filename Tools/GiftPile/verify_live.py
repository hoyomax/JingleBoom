"""Check the actual release package against the art handoff and display rig."""
from pile import *
import xml.etree.ElementTree as ET, zipfile
from PIL import Image
import io
out=OUT/'LeftDeck/Pico'
pkg=ROOT/'Builds/JingleBoom.apk'
art=ROOT/'output/christmas_hats_v2_cartoon/selected_v8'
before=json.loads((art/'manifest.json').read_text(encoding='utf-8-sig'))
base=ROOT/'output/BlessingProps/throw_v1/mobile'
def digest(x):return hashlib.sha256(x).hexdigest()
rows=[]
with zipfile.ZipFile(pkg) as z:
 def checked(file):
  x=z.read('assets/'+file)
  assert x==(APP.parent/file).read_bytes(), file
  return x
 assert not any(n.startswith('assets/launcher/ring') for n in z.namelist())
 cfg=json.loads(checked('winter/catalogue.json'))
 assert len(cfg['tree']['lights'])==15 and len(cfg['antlerLights'])==14
 for i in range(18):
  hat=i<12
  name='winter/hat_%d.glb'%(i+1) if hat else 'props/'+['snow','pig','clock','coal','cookie','turkey'][i-12]+'.glb'
  data=checked(name)
  g,r,_=read_glb(APP.parent/name)
  a=[m.get('name') for m in g['materials'] if m.get('alphaMode')=='BLEND']
  blinks=[c['name'] for c in g.get('animations',[]) if c.get('name')=='Blink']
  if hat:
   row=cfg['hats'][i]
   assert row['art_sha256']==before[i]['glb_sha256']
   assert row['packed_sha256']==digest(data)
   assert row['source']==before[i]['source']
   assert len(g['skins'][0]['joints'])==12
   if i==3:assert len([x for x in a if 'MAT_Gel' in x])==3
   if i==5:assert 'MAT_IcePrism' in a
   if i!=11:assert len(row['blink'])==120 and len(row['blink'][0])==len(g['meshes'][0]['primitives'][0]['targets'])
  else:
   assert data==(base/Path(name).name).read_bytes()
   if i==14:assert a
  assert bool(blinks)==(i in [*range(11),16])
  rows.append(dict(game=name,source=before[i]['source'] if hat else 'throw_v1/mobile',hash=digest(data),translucent=a,blink=bool(blinks)))
 for f in ['winter/motion.f32','winter/grip.bin','winter/fear.f32','launcher/landing.bin','launcher/HOYO-BooM.glb','launcher/studio.hdr','deer_bloom.png']:
  checked(f)
 assert checked('launcher/HOYO-BooM.glb')==(ROOT/'Art/JingleBell/HOYO-BooM.glb').read_bytes()
v=[ET.parse(f).getroot() for f in (ROOT/'app/build-local/test-results/testReleaseUnitTest').glob('*.xml')]
tests={k:sum(int(test.get(k)) for test in v) for k in ('tests','failures','errors','skipped')}
assert tests['tests']>=96 and tests['failures']==tests['errors']==0
doc=dict(apk_sha=digest(pkg.read_bytes()),tests=tests,items=rows,original_launcher=True,tree_lights=15,reindeer_lights=14,launcher_lights=12,light_gain=1.3225)
(out/'release_check.json').write_text(json.dumps(doc,indent=2))
print(doc['apk_sha'],tests,len(rows))
