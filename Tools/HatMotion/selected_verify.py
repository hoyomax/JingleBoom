"""Cross-check final assets, bulb positions, selected topology, grab tables and APK bytes."""
from selected_release import *
from model import BONES
from contact import intersects
import hashlib,re,zipfile
import xml.etree.ElementTree as ET
from datetime import datetime


def lamps():
    fx=(ROOT/'app/src/main/java/com/hoyomax/xmasspace/spatial/WinterFx.kt').read_text(encoding='utf8')
    catalog=json.loads((WIN/'catalogue.json').read_text())
    out=[]
    for i,key in ((1,'bulbSkin'),(3,'deerSkin')):
        values=fx.split('val '+key+' = floatArrayOf(')[1].split(')')[0]
        b=np.array([float(t.strip()[:-1]) for t in values.split(',')],dtype='f').reshape(-1,4,5)
        lamps=catalog['tree']['lights'] if i==1 else catalog['antlerLights']
        assert len(lamps)==len(b)==(15 if i==1 else 14)
        m=Hat(i,active(i))
        z=np.load(SOFT/f'pose{i:02}.npz')
        S=z['skin'][:,np.argsort(m.order)]
        v=m.deform(z['skin'],z['nose'])
        err=[]
        for c,d in zip(b,lamps):
            dist=np.linalg.norm(m.pos-np.array(d['xyz']),axis=1)
            ix=abs(dist-d['radius'])<.000005 if i==1 else (dist<.009)&(m.mat=='MAT_AntlerBulbs')
            assert ix.sum()>=6
            pos=np.einsum('fbij,bj->fi',(S@m.bind)[:,c[:,0].astype(int),:3,:],c[:,1:])
            err.append(float(np.linalg.norm(v[:,ix].mean(1)-pos,axis=1).max()*1000))
        assert max(err)<.001
        out.append(dict(hat=i,count=len(err),peak_mm=max(err)))
    return out


def trim():
    m=Hat(1,active(1))
    z=np.load(SOFT/'pose01.npz')
    v=m.deform(z['skin'])
    cs=components(m)
    faces=m.f[np.char.startswith(m.mat[m.f[:,0]],'M_01_Tinsel')]
    wire=m.f[np.concatenate([k for k in cs if len(k)==736])]
    out=[]
    for b in range(3):
        T=z['skin'][:,0]@np.load(OUT8/'ornaments.npy')[:,b]
        g,r,_=read_glb(WIN/f'ball{b+1:02}.glb')
        p=g['meshes'][0]['primitives'][0]
        pts=r(p['attributes']['POSITION'])
        ball=r(p['indices']).astype(int).reshape(-1,3)+len(m.pos)
        q=pts@T[:,:3,:3].transpose(0,2,1)+T[:,None,:3,3]
        def check(geo):return [j for j in range(N) if intersects(np.vstack([v[j],q[j]]),geo,ball)]
        out.append(dict(ball=b+1,trim=check(faces),wire=check(wire)))
    return out


def release():
    files={p.name:sha(PATCH/p.name if (PATCH/p.name).exists() else p) for p in WIN.iterdir() if p.is_file()}
    assert len(files)==19
    app=[k for k,val in files.items() if not (APP/k).is_file() or sha(APP/k)!=val]
    cmp=blocks((SEL/'winter/grip.bin').read_bytes())
    changed=[i+1 for i,(a,b) in enumerate(zip(cmp,blocks((PATCH/'grip.bin').read_bytes()))) if a!=b]
    assert changed==[4]
    meta=json.loads((PATCH/'catalogue.json').read_text())
    assert meta['snowman_seat_mm']==15.5
    for i in range(1,13):
        g,r,digest=read_glb(active(i))
        assert digest==meta['hats'][i-1]['packed_sha256']
        if i!=4:assert sha(active(i))==sha(SEL/f'winter/hat_{i}.glb')
        assert {g['nodes'][j]['name'] for j in g['skins'][0]['joints']}==set(BONES)
        if i<12:
            names=g['meshes'][0]['extras']['targetNames']
            assert names[-4:]==['LookLeft','LookRight','LookUp','LookDown']
            assert np.shape(meta['hats'][i-1]['blink'])==(120,len(names))
        if i==4:
            assert len([m for m in g['materials'] if m.get('alphaMode')=='BLEND' and m['name'].startswith('MAT_Gel_')])==3
            assert sum('KHR_materials_diffuse_transmission' in m.get('extensions',{}) for m in g['materials'])==2
    apk=ROOT/'Builds/JingleBoom.apk'
    mismatch=[]
    if apk.is_file():
        with zipfile.ZipFile(apk) as z:
            for k,d in files.items():
                if hashlib.sha256(z.read('assets/winter/'+k)).hexdigest()!=d:mismatch.append(k)
    suites=[ET.parse(p).getroot() for p in (ROOT/'app/build-local/test-results/testReleaseUnitTest').glob('TEST-*.xml')]
    checks={k:sum(int(s.get(k,'0')) for s in suites) for k in ['tests','failures','errors','skipped']}
    audit=[json.loads((OUT8/f'audit_{j}.json').read_text()) for j in range(1,13)]
    for i,x in enumerate(audit,1):
        assert x['sha']==files[f'hat_{i}.glb']
        print(i,len(x['face']),x['open_frames'],{k:len(v) for k,v in {**x['missed'],**x['crossing']}.items()})
    grip=native(PATCH/'grip.bin')
    result=dict(created=datetime.now().isoformat(timespec='seconds'),staged_files=files,app_mismatch=app,
                apk_mismatch=mismatch if apk.is_file() else None,apk_sha256=sha(apk) if apk.is_file() else None,unit=checks,
                native=grip,clock_secondary_peak_min=clock_test(),lamps=lamps(),trim=trim(),
                contacts_changed=changed,audit=audit,headset_tested=False)
    print('result',app,mismatch,checks,grip,result['lamps'],result['trim'],flush=True)
    atomic(OUT8/'verification.json',json.dumps(result,ensure_ascii=False,indent=2).encode())
    if '--movies' in sys.argv:
        from soft_fx import fx
        a=np.load(OUT8/'loop_brightness.npy')
        assert a.shape==(630,29,5)
        assert np.allclose(a[42:,:15,0],a[:-42,:15,0]) and np.allclose(a[45:,15:,0],a[:-45,15:,0])
        assert np.min(a[:,:,0].max(0))>.99 and np.max(a[:,:,0].min(0))<.046
        movies={'ginger_detail.mp4':180,'loop_lights.mp4':630,'XmasSpace_12.mp4':2160}
        for name,n in movies.items():
            fx.verify(OUT8/name,n)
        result['movies']={k:sha(OUT8/k) for k in movies}
        payload=OUT8/'payload/winter'
        payload.mkdir(parents=True,exist_ok=True)
        for k,d in files.items():
            src=PATCH/k if (PATCH/k).exists() else WIN/k
            if not (payload/k).exists() or sha(payload/k)!=d:shutil.copyfile(src,payload/k)
            assert sha(payload/k)==d
        result['ready']=True
        result['payload']='payload/winter'
        atomic(OUT8/'ready.json',json.dumps(result,indent=2,ensure_ascii=False).encode())
    if '--require-app' in sys.argv:assert not app and not mismatch and apk.is_file()


if __name__=='__main__':release()
