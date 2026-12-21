"""Retain the selected geometry, rig, Blink and every source texture byte.
On PICO the opaque body and mercury must populate the depth buffer before ice."""
from pile import *
import copy
f=ROOT/'output/HatMotionV3/final_v8/winter/hat_6.glb'
dest=APP.parent/'winter'
cat=json.loads((dest/'catalogue.json').read_text(encoding='utf-8-sig'))
g,r,_=read_glb(f)
raw=f.read_bytes()
old=copy.deepcopy(g)
m={x['name']:x for x in g['materials']}
# Printed marks remain visible against both a window and a dark wall.
m['MAT_ThermoReadout'].update(doubleSided=True,emissiveFactor=[.28,.30,.31],emissiveTexture={'index':7})
for name in ('MAT_ThermoRed','MAT_ThermoBulb'):
 m[name]['emissiveFactor']=[.62,.009,.004]
m['MAT_IcePrism'].update(emissiveFactor=[.055,.15,.205],emissiveTexture={'index':4})
m['MAT_IceCore']['pbrMetallicRoughness']['baseColorFactor'][3]=.105
m['MAT_IceGlint']['emissiveFactor']=[.10,.23,.29]
# Sort opaque/alpha tested first, then interior to exterior. Never reorder morph channels.
order=['MAT_ThermoReadout','MAT_ThermoGlass','MAT_IceCore','MAT_IcePrism','MAT_IceGlint']
def rank(p):
 n=g['materials'][p['material']]['name']
 return 1+order.index(n) if n in order else 0
g['meshes'][0]['primitives'].sort(key=rank)
data=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode()
data+=b' '*(-len(data)%4)
buf=raw[20+struct.unpack_from('<I',raw,12)[0]:]
glb=struct.pack('<4sIII4s',b'glTF',2,20+len(data)+len(buf),len(data),b'JSON')+data+buf
def sha(b):return hashlib.sha256(b).hexdigest()
assert g['skins']==old['skins'] and g['animations']==old['animations'] and g['images']==old['images']
assert all(p in old['meshes'][0]['primitives'] for p in g['meshes'][0]['primitives'])
# Full 40 C mark is 10/9 of the 36 C motion.
thermo=json.loads((ROOT/'output/christmas_hats_v2_cartoon/selected_v8/06_frozen_ice/thermo.json').read_text())
xyz=np.array(thermo['full_xyz'])-thermo['zero_xyz']
assert np.allclose(xyz*.9,cat['shift'],atol=1e-6)
a=next(p for p in g['meshes'][0]['primitives'] if g['materials'][p['material']]['name']=='MAT_ThermoRed')['attributes']
v=r(a['POSITION'])
weights=r(a['WEIGHTS_0'])
joints=r(a['JOINTS_0'])
j=next(i for i,u in enumerate(g['skins'][0]['joints']) if g['nodes'][u]['name']=='brim_front')
w=(weights*(joints==j)).sum(1)
assert min(w)<.01 and max(w)>.99
assert sha((dest/f.name).read_bytes()) in (sha(raw),sha(glb))
(dest/f.name).write_bytes(glb)
cat['hats'][5]['packed_sha256']=sha(glb)
(dest/'catalogue.json').write_text(json.dumps(cat,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
evidence=dict(source_sha=sha(raw),device_sha=sha(glb),unchanged_binary_chunk=sha(buf),shift36_mm=round(float(np.linalg.norm(xyz)*900),3),column_vertices=len(v),tip_vertices=int(sum(w>.99)),fixed_vertices=int(sum(w<.01)))
(OUT/'LeftDeck/Pico/ice.json').write_text(json.dumps(evidence,indent=2))
print(evidence)
