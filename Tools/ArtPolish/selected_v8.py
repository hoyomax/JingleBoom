"""Rebuild the selected artwork and rebind the reviewed HatMotion poses to those specific meshes."""
from pathlib import Path
import sys, shutil, json, hashlib, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'Tools'/x) for x in ('HatMotion','HatLab')]
from model import Hat,read_glb,ASSETS
from export_v3 import sha,Writer
import soft_dynamics as soft, gaze_v3 as gaze, thermo_v3 as thermo, export_v3 as gift
from pack_winter import pack,FIT
from grip_surface import surface
D=ASSETS/'selected_v8'
W=D/'_rig'
M=D/'winter'
S=ROOT/'output/HatMotionV3/soft'
old=(2,3,4,10)
titles='- 圣诞树 雪人礼帽 驯鹿 姜饼人 拐杖糖 冰晶温度计 铃铛贝雷帽 弹簧礼盒 苹果糖 圣诞球 圣诞袜 烟囱'.split()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def doc(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
def art(i):
    return next((ASSETS/('finish_v2' if i in old else 'knit_v6' if i==11 else 'atelier_v7')).glob(f'{i:02d}_*'))
def base(i):
    p=art(i)
    return D/p.name/(p.name+'.glb')
def select():
    D.mkdir(exist_ok=True)
    board=Image.new('RGB',(1552,1326),'#0c202c')
    draw=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',23)
    small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
    cards=[]
    entries=[]
    files=[]
    for i in range(1,13):
        a=art(i); name=a.name;dst=D/name;dst.mkdir(exist_ok=True)
        v=ASSETS/'atelier_v7'/name
        before=i in old
        tier='精修前' if before else '精修后'
        expected=load(v/'validation.json')['source_sha256'] if before else load(a/'ready.json')['glb_sha256']
        assert sha(a/(name+'.glb'))==expected,name
        pics=v/'before' if before else a
        extras={1:['layout.json','ball01.glb','ball02.glb','ball03.glb'],2:['mouth_loops.json'],6:['thermo.json']}.get(i,[])
        for f in [name+'.blend',name+'.glb',*extras]:
            shutil.copyfile(a/f,dst/f)
            assert sha(dst/f)==sha(a/f)
            if not f.endswith('.blend'):files.append(dst/f)
        preview=['hero','face','detail'] if i!=11 else ['hero','coal','brim','cuff']
        if not before:preview.append('rear')
        for f in preview:shutil.copyfile(pics/(f+'.png'),dst/(f+'.png'))
        x=12+385*((i-1)%4);y=10+438*((i-1)//4)
        draw.rounded_rectangle((x,y,x+371,y+425),radius=20,fill='#163445')
        img=Image.open(dst/'hero.png').convert('RGBA').resize((355,355),Image.Resampling.LANCZOS)
        board.paste(img,(x+8,y+8),img)
        draw.text((x+16,y+392),f'{i:02}   {titles[i]}',font=font,anchor='lm',fill='#fff5df')
        draw.text((x+352,y+392),tier,font=small,anchor='rm',fill='#ffd298' if before else '#80eed8')
        record=dict(name=name,id=i,title=titles[i],source=a.parent.name,tier=tier,glb_sha256=expected,blend_sha256=sha(dst/(name+'.blend')),ready=True,glb=name+'.glb',blend=name+'.blend',preview='hero.png',extras=extras)
        doc(dst/'ready.json',record);entries.append(record)
        links=' '.join(f'<a href="{name}/{f}.png">{label}</a>' for f,label in zip(preview[1:],['煤球','帽檐','破口','背面'] if i==11 else ['表情','细节','背面']))
        cards.append(f'<article><a href="{name}/hero.png"><img src="{name}/hero.png" alt="{titles[i]}"></a><h2><small class="v{int(before)}">{tier}</small>{i:02}　{titles[i]}</h2><p>{links}　<a href="{name}/{name}.glb">GLB</a>　<a href="{name}/{name}.blend">Blend</a></p></article>')
    board.save(D/'Overview.jpg',quality=95)
    doc(D/'manifest.json',entries)
    (D/'index.html').write_text("""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>圣诞帽 · 美术选版</title>
<style>body{max-width:1440px;margin:4% auto;padding:0 3%;background:#0c202c;color:#fff5df;font:16px system-ui}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:20px}article{border-radius:20px;background:#163445;padding:12px}img{width:100%;border-radius:12px}small{float:right;color:#80eed8;font-size:16px}.v1{color:#ffd298}h2,p{padding:0 6px}a{color:#b8eafa;text-decoration:none}a:hover{text-decoration:underline}</style>
<h1>圣诞帽 · 12 款美术选版</h1><p>02、03、04、10 保留精修前造型，11 采用 V6。这里展示美术原件，游戏中的雪人已另作贴合调整。</p><p><a href="Hats_Selected_GLB.zip">下载美术 GLB</a>　<a href="Overview.jpg">查看全图</a></p><main>"""+''.join(cards)+'</main></html>',encoding='utf8')
    z=D/'Hats_Selected_GLB.zip'
    with zipfile.ZipFile(z,'w') as arc:
        for f in files+[D/'manifest.json']:arc.write(f,f.relative_to(D).as_posix())
    with zipfile.ZipFile(z) as arc:assert arc.testzip() is None
    doc(D/'ready.json',dict(ready=True,artwork_only=True,models=12,selected_before=old,archive=z.name,sha256=sha(z),preview='Overview.jpg',index='index.html'))
def snowman():
    m=Hat(2,base(2));w=Writer(m.path)
    mask=m.w[:,6:].sum(1)>.5
    assert not np.ptp(mask[m.f].astype(int),axis=1).any()
    offset=0
    for p in w.g['meshes'][0]['primitives']:
        a=p['attributes'];v=w.read(a['POSITION']);pick=mask[offset:offset+len(v)]
        v[pick,1]-=.0155
        # Seat the lower snow and the top of the hat on the same pivot, retain the neck acting.
        wt=m.w[offset:offset+len(v)].copy()
        join=pick|(v[:,1]>.134)
        fade=np.clip((v[:,1]-.116)/.043,0.,1.)
        amount=np.where(pick,np.clip((.218-v[:,1])/.035,0.,1.),fade)*join
        wt*=1-amount[:,None];wt[:,5]+=amount
        jj=np.argsort(-wt,axis=1)[:,:4];weights=np.take_along_axis(wt,jj,1)
        a['POSITION']=w.add(v,where=34962)
        a['JOINTS_0']=w.add(np.argsort(m.order)[jj].astype('u1'),where=34962)
        a['WEIGHTS_0']=w.add(weights/weights.sum(1,keepdims=True),where=34962)
        offset+=len(v)
    assert offset==len(mask)
    w.save(W/'02.glb')
    b=Hat(2,W/'02.glb')
    assert np.allclose(b.pos[mask,1],m.pos[mask,1]-.0155) and np.array_equal(b.pos[~mask],m.pos[~mask])
    assert np.all(b.w[(b.pos[:,1]>.165)&(b.pos[:,1]<.182),5]>.999)
def mobile():
    W.mkdir(exist_ok=True); M.mkdir(exist_ok=True)
    gate=load(S/'soft_ready.json')
    for n,v in gate['files'].items():
        if n.endswith(('.glb','.json','.f32','.npy','.patch')):assert sha(S/n)==v,n
    assert gate['ready']
    soft.SOFT=W
    thermo.ICE=base(6).parent;thermo.DEST=W
    thermo.liquid()
    gift.DEST=W
    gift.Hat=lambda i,path=None:Hat(i,path or base(i))
    gift.gift()
    for i in [3,4,6,7]:soft.rig(i,W/thermo.ZERO if i==6 else base(i))
    snowman()
    def current(i):
        return Hat(i,{2:W/'02.glb',8:W/gift.BOX}.get(i,soft.rig_path(i) if i in [3,4,6,7] else base(i)))
    gaze.model=current
    gaze.GAZE=W/'gaze'
    gaze.generate()
    meta=load(gaze.GAZE/'meta.json')
    hats=[]
    with (M/'grip.bin').open('wb') as grip:
        for i in range(1,13):
            path=gaze.GAZE/f'hat_{i}.glb' if i<12 else base(i)
            if i in (3,4):
                extra=S/'detail_v2'
                checked=load(extra/'materials.json')[i-3]
                assert sha(path)==checked['source'],path
                path=extra/path.name
                assert sha(path)==checked['output']
                assert checked['max_pos_error_m']<1e-6
            target=M/f'hat_{i}.glb'
            item=pack(path,target)
            item.update(fit=FIT[i-1],art_sha256=sha(base(i)),source=art(i).parent.name,packed_sha256=sha(target))
            if i<12:item.update(meta[i-1])
            m=Hat(i,target)
            assert m.blink==([] if i==12 else [['Blink',4.,len(item['blink'][0])]])
            surface(i,target,grip)
            hats.append(item)
    layout=load(base(1).parent/'layout.json')
    m=Hat(1,M/'hat_1.glb')
    lamps=load(S/'light_binding.json')['lamps']
    assert len(lamps)==len(layout['lights'])==15
    for l,spec in zip(lamps,layout['lights']):
        pos=np.array(l['xyz']);assert np.allclose(spec['xyz'],pos)
        ids=np.flatnonzero(np.abs(np.linalg.norm(m.pos-pos,axis=1)-l['radius'])<.000005)
        ix=l['joints']
        assert len(ids)==6 and np.allclose(m.w[ids][:,ix],np.array(l['offsets'])[:,3],atol=1e-6)
    for b in layout['balls']:pack(base(1).parent/b['asset'],M/b['asset'],False)
    aux=load(W/'runtime.json')
    assert aux['max_celsius']==40 and aux['end_c']==36
    fear=np.load(S/'fear.npy').astype('<f4');fear[:,:,0,:].tofile(M/'fear.f32')
    detail=S/'detail_v2'
    bank=np.load(detail/'base.npy').astype('<f4')
    assert np.array_equal(np.delete(bank,7,axis=0),np.delete(np.load(S/'base.npy'),7,axis=0))
    assert bank.shape==(12,540,12,7) and np.isfinite(bank).all()
    bank.tofile(M/'motion.f32')
    assert sha(M/'motion.f32')==sha(detail/'motion.f32')
    antler=load(S/'detail_v2/antler_lights.json')
    assert len(antler)==14
    doc(M/'catalogue.json',dict(hats=hats,tree=layout,antlerLights=antler,shift=aux['shift_parent_xyz'],kicks=load(S/'kicks.json'),snowman_seat_mm=15.5))
    print('Verified 12 selected rigs, 15 lights, thermometer and grips')
if __name__=='__main__':
    if '--mobile' not in sys.argv:select()
    mobile()
