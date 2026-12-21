"""Assemble three offline deliveries and verify each archive and its linked assets."""
from goldscreen import *
from portable import PACK
from antlers import DEER
from zipfile import ZipFile,ZIP_DEFLATED
from hashlib import sha256
def archive(path,items):
    with ZipFile(path,'w',ZIP_DEFLATED,compresslevel=2) as f:
        for p,q in items:
            assert p.is_file(),str(p)
            f.write(p,str(q))
    with ZipFile(path) as f:
        assert f.testzip() is None
        print(path.name,len(f.namelist()),path.stat().st_size,flush=True)
def make():
    assert len(json.loads((GD/'qa.json').read_text()))==16
    assert len(json.loads((TD/'qa.json').read_text()))==12
    rows=json.loads((PACK/'qa.json').read_text())['models']
    assert len(rows)==12
    for item in rows:
        p=PACK/('%02d.glb'%item['n'])
        assert sha256(p.read_bytes()).hexdigest()==item['sha256']
    models=sorted(PACK.glob('*.glb'))+[PACK/f for f in ['manifest.json','qa.json','review.jpg']]
    assets=[DEER/'deer_bloom.png',DEER/'soft.patch']
    archive(GD/'Models.zip',[(p,p.name) for p in models+[HERE/'GOLD.md']])
    archive(DEER/'Deer.zip',[(p,p.name) for p in assets+[HERE/'GOLD.md']])
    build()
    files=[]
    for folder in (HERE,OUT/'deps'):
        files.extend(p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc')
    files+=models+assets+[GD/'concept.png',GD/'prompt.md',GD/'qa.json',TD/'qa.json',OUT/'Lite/timing.csv',OUT/'Lite/counts.csv']
    files+=list((OUT/'Type').rglob('*.md'))+list((OUT/'Type').rglob('*.png'))
    archive(OUT/'FX04-Gold-source.zip',[(p,p.relative_to(ROOT)) for p in files])
if __name__=='__main__':make()
