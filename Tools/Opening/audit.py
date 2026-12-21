"""Inspect real GLB primitives, images and repeated sources. Run in the XmasSpace tree."""
from pathlib import Path
from PIL import Image
from io import BytesIO
from collections import defaultdict
import hashlib, csv,json,struct
base=Path(__file__).resolve().parents[2]
assets=base/'app/src/main/assets'
out=base/'output/OpeningQA'
out.mkdir(exist_ok=True,parents=True)
def inspect(p):
    key=p.relative_to(assets).as_posix()
    raw=p.read_bytes()
    n=struct.unpack_from('<I',raw,12)[0]
    g=json.loads(raw[20:20+n])
    binary=memoryview(raw)[28+n:]
    prim=[]
    def node(i):
        v=g['nodes'][i]
        if 'mesh' in v: prim.extend(g['meshes'][v['mesh']]['primitives'])
        for child in v.get('children',[]):node(child)
    for root in g['scenes'][g.get('scene',0)]['nodes']:node(root)
    tri=0
    for x in prim:
        n=g['accessors'][x.get('indices',x['attributes']['POSITION'])]['count']
        mode=x.get('mode',4)
        tri+=n//3 if mode==4 else max(0,n-2) if mode in (5,6) else 0
    textures=[]
    for i,m in enumerate(g.get('images',[])):
        if 'bufferView' in m:
            v=g['bufferViews'][m['bufferView']];offset=v.get('byteOffset',0)
            img=bytes(binary[offset:offset+v['byteLength']])
        else:
            uri=m['uri']
            if uri.startswith('data:'):
                import base64
                img=base64.b64decode(uri.split(',')[1])
            else:img=(p.parent/uri).read_bytes()
        with Image.open(BytesIO(img)) as im:
            w,h=im.size
            textures.append(dict(index=i,width=w,height=h,format=im.format,sha=hashlib.sha256(img).hexdigest(),size=len(img)))
    return dict(path=key,tri=tri,primitives=len(prim),materials=len(g.get('materials',[])),images=textures,bytes=len(raw),sha=hashlib.sha256(raw).hexdigest())
def summary(a):
    ts={t['sha']:t for t in a['images']}
    spec=defaultdict(int)
    for t in ts.values():spec[(t['width'],t['height'])]+=1
    specs=' + '.join(f'{w}×{h}'+(f' ×{v}' if v>1 else '') for (w,h),v in spec.items()) or '—'
    return (a['path'],a['tri'],a['primitives'],a['materials'],specs,round(sum(t["width"]*t["height"]*4 for t in ts.values())/1048576,2),round(a['bytes']/1048576,3))
def inventory():
    items=[inspect(p) for p in sorted(assets.rglob('*.glb'))]
    (out/'models.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')
    png=[]
    for p in sorted(assets.rglob('*.png')):
        with Image.open(p) as im:
            png.append((p.relative_to(assets).as_posix(),im.width,im.height,round(p.stat().st_size/1048576,3)))
    for name,header,rows in [('models',['文件','三角面','图元组','材质','内嵌贴图（按单模型去重）','RGBA8 基层 MiB','文件 MiB'],[summary(a) for a in items]),('textures',['外部文件','宽','高','文件 MiB'],png)]:
        with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            csv.writer(f).writerows([header]+rows)
    return items
if __name__=='__main__':
    for i in inventory():print(*summary(i))
