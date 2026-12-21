"""Verify the 12/6 selection from Android files or directly from the final APK. No changes to app files."""
from game_art import *
import xml.etree.ElementTree as ET
import re
from html.parser import HTMLParser
class Links(HTMLParser):
    def __init__(self,base):
        super().__init__()
        self.base=base
        self.count=0
    def handle_starttag(self,name,attrs):
        for k,v in attrs:
            if k in ('href','src','poster') and not v.startswith('#'):
                assert (self.base/v).is_file(),v
                self.count+=1
def preview():
    for root in [OUT,D]:
        h=Links(root)
        h.feed((root/'index.html').read_text(encoding='utf8'))
        print(root.name,h.count,'links checked')
    seq=np.array(read(OUT/'v2/sampled.json'))
    meta=read(OUT/'v2/cookie_qa.json')
    t=np.arange(150)/30
    desired=np.array([np.interp(t,meta['timeline'],s) for s in np.array(meta['keys']).T]).T
    assert seq.shape==(150,4) and abs(seq-desired).max()<.0002,(seq.shape,abs(seq-desired).max())
    print('Three blinks, timeline interpolation error',float(abs(seq-desired).max()))
def test(package=None):
    result={}
    def payload(name):
        return package.read('assets/'+name) if package else (A/name).read_bytes()
    def check(name,source):
        raw=payload(name)
        assert raw==source.read_bytes(),name
        result[name]=hashlib.sha256(raw).hexdigest()
    for prop in read(OUT/'ready.json')['models']:
        p=OUT/'mobile'/prop['file']
        assert sha(p)==prop['sha256']
        check('props/'+p.name,p)
    official=ROOT/'output/HatMotionV3/final_v8/cane_patch'
    for p in W.glob('*'):
        if p.name in ['hat_4.glb','grip.bin','catalogue.json'] and (official/p.name).exists():
            if payload('winter/'+p.name)!=(official/p.name).read_bytes() and p.name=='catalogue.json':
                a=json.loads(payload('winter/'+p.name)); b=read(official/p.name)
                print('catalogue keys',list(a),list(b))
                assert a['hats']==b['hats'] and a['tree']==b['tree'] and a['shift']==b['shift']
                result['winter/catalogue.json']=hashlib.sha256(payload('winter/'+p.name)).hexdigest()
                continue
            p=official/p.name
        check('winter/'+p.name,p)
    names=package.namelist() if package else ['assets/'+p.relative_to(A).as_posix() for p in A.rglob('*') if p.is_file()]
    assert not [k for k in names if k.startswith(('assets/santa_hat','assets/hats/','assets/hat_color_'))]
    assert len([k for k in names if k.startswith('assets/winter/hat_') and k.endswith('.glb')])==12
    assert len([k for k in names if k.startswith('assets/props/') and k.endswith('.glb')])==6
    print(len(result),'checked files', 'APK' if package else 'in app assets')
    return result
if __name__=='__main__':
    preview()
    res=test()
    if '--apk' in sys.argv:
        apk=ROOT/'Builds/JingleBoom.apk'
        before=sha(apk)
        with zipfile.ZipFile(apk) as z:
            assert z.testzip() is None
            assert test(z)==res
        assert sha(apk)==before
        tests=[ET.parse(p).getroot() for p in (ROOT/'app/build-local/test-results/testReleaseUnitTest').glob('TEST-*.xml')]
        totals={key:sum(int(t.attrib.get(key,'0')) for t in tests) for key in ('tests','failures','errors','skipped')}
        print(before,totals)
        doc(OUT/'apk_qa.json',dict(sha256=before,assets=res,tests=totals,hardware_tested=False))
