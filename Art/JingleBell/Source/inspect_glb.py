import json,struct,pathlib,sys
f=pathlib.Path('HOYO-BooM.glb')
b=f.read_bytes()
n=struct.unpack_from('<I',b,12)[0]
d=json.loads(b[20:20+n])
print('Materials',len(d['materials']), 'images',len(d['images']),'meshes',len(d['meshes']), 'total',sum(d['accessors'][p['indices']]['count']//3 for m in d['meshes'] for p in m['primitives']))
print('PBR color / MR / tangent normal',sum('baseColorTexture' in m['pbrMetallicRoughness'] for m in d['materials']),sum('metallicRoughnessTexture' in m['pbrMetallicRoughness'] for m in d['materials']),sum('normalTexture' in m for m in d['materials']))
print('clips',len(d['animations']))
for a in d["animations"]:
    print(a.get("name"),len(a['channels']))
    for ch in a['channels']:
        t=ch['target'];sa=a["samplers"][ch["sampler"]];inp=d['accessors'][sa['input']];out=d["accessors"][sa['output']]
        print(d['nodes'][t['node']]['name'],t['path'],out['count'],inp['min'],inp['max'])
print([(x.get('name'),x.get('translation'),x.get('scale')) for x in d['nodes'] if x['name'] in ('CTRL_Lift_and_kick','SM_Parcel_placeholder','CTRL_Hatch','CTRL_Push_RED')])
