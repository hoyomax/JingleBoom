"""Publish an engine-sized animation bank and verify it using forward kinematics."""
import sys
sys.dont_write_bytecode=True
import json
import subprocess
import numpy as np
from model import ROOT,OUT,Hat,load_trace,rot,affine,BONES,read_glb,DT,N
from export_v3 import DEST,ZERO,BOX,TREE,sha,sock_path
from drive import FIT,grab_vertex


def model(i):
    rig=DEST/'rig'/f'{i:02}.glb'
    if rig.is_file():
        return Hat(i,rig)
    return Hat(i,sock_path() if i==11 else {1:TREE/'01_xmas_tree.glb',6:DEST/ZERO,8:DEST/BOX}.get(i))


def vertex(m):
    if m.i in (1,6) or (m.i==11 and 'knit_v4' in m.path.parts):
        return grab_vertex(m)
    return json.loads((OUT/'sources.json').read_text(encoding='utf8'))['hats'][m.i-1]['grip']


def quat(R):
    # All deltas are well inside the positive-w hemisphere.
    u,_,vh=np.linalg.svd(R)
    a=u@vh
    w=np.sqrt(1+np.trace(a,axis1=-2,axis2=-1))*.5
    assert w.min()>.18
    v=np.stack([a[...,2,1]-a[...,1,2],a[...,0,2]-a[...,2,0],a[...,1,0]-a[...,0,1]],-1)
    q=np.concatenate([v/(4*w[...,None]),w[...,None]],-1)
    assert np.allclose(np.linalg.norm(q,axis=-1),1.)
    return q


def channels(m,skin):
    global_pose=skin[:,np.argsort(m.order)].astype(float)@m.bind
    rest=m.bind.copy()
    pose=global_pose.copy()
    rest[1:]=m.inv[m.parent[1:]]@rest[1:]
    pose[:,1:]=np.linalg.inv(global_pose[:,m.parent[1:]])@pose[:,1:]
    q=quat(np.linalg.inv(rest[:,:3,:3])@pose[:,:,:3,:3])
    dp=pose[:,:,:3,3]-rest[:,:3,3]
    data=np.concatenate([dp,q],-1).astype('<f4')
    # Verify against authored node TRS, independent of inverse bind rounding.
    g,_,_=read_glb(m.path)
    nodes={g['nodes'][j]['name']:g['nodes'][j] for j in g['skins'][0]['joints']}
    rebuilt=[]
    for j,bone in enumerate(BONES):
        nd=nodes[bone]
        base=rot(nd.get('rotation',[0,0,0,1]))
        r=(base@rot(data[:,j,3:]))*nd.get('scale',[1,1,1])
        p=np.array(nd.get('translation',[0,0,0]))+data[:,j,:3]
        tr=affine(r,p)
        rebuilt.append(rebuilt[m.parent[j]]@tr if j else tr)
    error=float(abs(m.globals_to_skin(np.stack(rebuilt,axis=1))-skin).max())
    print(m.i,'FK residual',error,flush=True)
    assert error<5e-6
    return data,error


def atomic(file,data):
    stage=file.with_suffix('.part')
    with stage.open('wb') as f:
        f.write(data)
    stage.replace(file)


def save(name,array):
    array=np.asarray(array,'<f4')
    assert np.isfinite(array).all()
    temp=DEST/(name+'.tmp')
    with temp.open('wb') as f:
        np.save(f,array)
    temp.replace(DEST/(name+'.npy'))


def bank():
    trace=load_trace()
    rows=[]
    local=[]
    base=[]
    look=[]
    nose=[]
    grip=[]
    for i in range(1,13):
        m=model(i)
        path=DEST/f'pose{i:02}.npz'
        assert json.loads((DEST/f'{i:02}.json').read_text())['source_sha256']==m.sha
        z=np.load(path)
        skin,world,n=z['skin'],z['world'],z['nose']
        row,err=channels(m,skin)
        local.append(row)
        clean=row.copy()
        root=z['base'].astype(float)@m.bind[0]
        clean[:,0,:3]=root[:,:3,3]-m.bind[0,:3,3]
        clean[:,0,3:]=quat(m.inv[0,:3,:3]@root[:,:3,:3])
        base.append(clean)
        look.append(z['look'])
        nose.append(n)
        k=vertex(m)
        pin=m.deform(skin,n)[:,k]
        grip.append(pin)
        offset=np.array(FIT[i-1][:3])*.001
        scale=FIT[i-1][3]
        rows.append(dict(id=i,source=m.path.relative_to(ROOT).as_posix(),sha256=m.sha,
             offset_xyz=offset.tolist(),scale=scale,center_xyz=(-offset/scale).tolist(),
             grip_xyz=m.pos[k].tolist(),grip_vertex=int(k),slot_to_canonical=m.order.tolist(),
             parents=m.parent.tolist(),blink=m.blink,fk_max_error=err))
    assert np.shape(local)==(12,540,12,7)
    save('local',local)
    save('base',base)
    save('look',look)
    save('nose',nose)
    save('grip',grip)
    boundaries=[np.flatnonzero(trace[0,:,16]==i)[0].item() for i in (1,2,3)]
    meta=dict(hats=rows,canonical=BONES,hz=90,frames=N,grab_release_wear=boundaries,
              translation='delta parent metres',rotation='inverse(rest)*pose xyzw',
              fit='worn_xyz = target + head_rotation @ (offset_xyz + scale * gltf_xyz)',
              local_sha256=sha(DEST/'local.npy'))
    atomic(DEST/'fit.json',json.dumps(meta,indent=2,ensure_ascii=False).encode('utf8'))


def assemble():
    from record import ffmpeg
    ids=range(1,13)
    entries=[]
    for i in ids:
        assert sha(DEST/f'{i:02}.mp4')==json.loads((DEST/f'{i:02}.json').read_text())['clip_sha256']
        entries.append(f"file '{i:02}.mp4'")
    index=DEST/'join.txt'
    index.write_text('\n'.join(entries)+'\n',encoding='utf8')
    movie=DEST/'master.part.mp4'
    subprocess.run([ffmpeg(),'-v','error','-y','-f','concat','-safe','0','-i',str(index),
                  '-c','copy','-movflags','+faststart',str(movie)],check=True)
    verify=subprocess.run([ffmpeg(),'-v','error','-xerror','-progress','pipe:1','-nostats',
                  '-i',str(movie),'-f','null','-'],capture_output=True,check=True,text=True)
    assert 'frame=2160' in verify.stdout,verify.stdout[-300:]
    movie.replace(DEST/'HatMotion_72s.mp4')
    screen=np.stack([np.load(DEST/f'screen{i:02}.npy') for i in ids])
    assert screen.shape==(12,180,3) and screen[:,:,2].min()>0
    save('screen',screen)
    print('72s 2160 frames OK')


if __name__=='__main__':
    bank()
    if '--bank' not in sys.argv:
        assemble()
