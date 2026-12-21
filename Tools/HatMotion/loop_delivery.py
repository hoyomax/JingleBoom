"""Read back GLBs, validate independent loops and stage the exact four-file handoff."""
from loop_review import *
from loop_pieces import blocks,sha,native
import shutil,zipfile
def verify():
    new=json.loads((PATCH/'catalogue.json').read_text())
    base=json.loads((BASE/'catalogue.json').read_text())
    data=dict(applied_to_app={},hat={},videos={},grip=native(PATCH/'grip.bin'),device_tested=False)
    for i in (5,8):
        m=Hat(i,PATCH/f'hat_{i}.glb')
        g,read,digest=read_glb(m.path)
        row=new['hats'][i-1]
        assert digest==row['packed_sha256']
        mesh=g['meshes'][0]
        keys=mesh['extras']['targetNames']
        assert keys[-4:]==['LookLeft','LookRight','LookUp','LookDown'] and row['indices']==[12,13,14,15]
        assert all(len(p['targets'])==16 for p in mesh['primitives'])
        sampler=g['animations'][0]['samplers'][0]
        t=read(sampler['input'])
        values=read(sampler['output']).reshape(len(t),16)
        assert t[0]==0 and t[-1]==4 and np.array_equal(values[0],values[-1])
        a=values[:-1:1 if i==5 else 3]
        assert np.array_equal(a,np.asarray(row['blink'],'f')) and values.min()>=0 and values.max()<=1
        old=np.asarray(base['hats'][i-1]['blink'],'f')
        assert np.array_equal(old[:,:3],a[:,:3]) and np.array_equal(old[:,-4:],a[:,-4:])
        assert np.all(np.linalg.norm(np.diff(np.vstack([a,a[0]])[:,3:12],axis=0),axis=1)>1e-4)
        for kind in (['throw','still','tap'] if i==8 else ['throw','still']):
            qa=json.loads((WORK/f'{i}_{kind}.json').read_text())
            assert all(not v for k,v in qa.items() if type(v)==list)
            if i==8:assert qa['max_length_change_mm']<.001
        data['hat'][i]={'morph_names':keys,'unchanged_blink':True,'loop_seconds':4,'frames':len(a)}
        base['hats'][i-1]=row
    assert base==new
    assert [i+1 for i,(a,b) in enumerate(zip(blocks((BASE/'grip.bin').read_bytes()),blocks((PATCH/'grip.bin').read_bytes()))) if a!=b]==[5,8]
    for name,n in [('candy',240),('paper',180),('details',420),('play',360),('review',780)]:
        file=WORK/(name+'.mp4')
        data['videos'][name]=dict(frames=fx.verify(file,n),sha256=sha(file))
    payload=WORK/'payload/winter'
    payload.mkdir(parents=True,exist_ok=True)
    data['files']={}
    for orig in BASE.iterdir():
        src=PATCH/orig.name if (PATCH/orig.name).exists() else orig
        dst=payload/orig.name
        shutil.copyfile(src,dst)
        assert sha(src)==sha(dst)
        data['files'][orig.name]=sha(dst)
        if src.parent==PATCH:data['applied_to_app'][src.name]=sha(APP/src.name)==sha(dst)
    assert len(data['files'])==19
    if (WORK/'face/check.json').exists():
        face=json.loads((WORK/'face/check.json').read_text())
        assert face['after']['sha256']==sha(PATCH/'hat_5.glb')
        assert face['after']['affected_vertices']==0
        data['face']=face
        clip=WORK/'face/comparison.mp4'
        data['videos']['face']=dict(frames=fx.verify(clip,120),sha256=sha(clip))
    with zipfile.ZipFile(WORK/'winter_05_08.zip','w',zipfile.ZIP_DEFLATED) as z:
        for src in PATCH.iterdir():z.write(src,'winter/'+src.name)
    atomic(WORK/'ready.json',json.dumps(data,indent=2).encode())
    print(data['grip'],data['applied_to_app'],flush=True)
if __name__=='__main__':verify()

