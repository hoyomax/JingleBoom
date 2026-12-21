"""Offline release for 03/04/08 based on soft. Preserve the previous review files."""
from detail_video import *
from soft_fx import fx,particles
from pack_v3 import channels,quat
import struct


def compose():
    lines=[]
    tracks=[]
    for i in range(1,13):
        folder=NEW if i in (3,4,8) else SOFT
        lines.append("file '"+('' if folder==NEW else '../')+f"{i:02}.mp4'")
        tracks.append(np.load(folder/f'screen{i:02}.npy'))
    (NEW/'join.txt').write_text('\n'.join(lines)+'\n')
    raw=NEW/'HatMotion_72s.mp4'
    subprocess.run([ffmpeg(),'-v','error','-y','-f','concat','-safe','0','-i',str(NEW/'join.txt'),
                    '-c','copy','-movflags','+faststart',str(raw)],check=True)
    fx.verify(raw,2160)
    fx.screen=np.stack(tracks)
    np.save(NEW/'screen.npy',fx.screen.astype('f'))
    fx.lights=np.load(SOFT/'lights.npy')
    fx.glow=lambda f,p:particles(f/30,fx.lights[f],p)
    fx.chimney=np.load(SOFT/'chimney.npy')
    z=np.load(SOFT/'pose12.npz')
    fx.world=z['world']@z['skin'][:,0]
    temp=NEW/'review.part.mp4'
    fx.compose(temp,raw,range(12))
    temp.replace(NEW/'XmasSpace_12.mp4')
    # Review cut with the three new changes first and both scales of each shot.
    args=[ffmpeg(),'-v','error','-y']
    filters=''
    for j,(filename,start,seconds) in enumerate([
          ('close08.mp4',0,6),('XmasSpace_12.mp4',42,6),
          ('close03.mp4',0,6),('XmasSpace_12.mp4',12,6),
          ('close04.mp4',0,6),('XmasSpace_12.mp4',18,6)]):
        args+=['-threads','2','-ss',str(start),'-t',str(seconds),'-i',str(NEW/filename)]
        filters+=f'[{j}:v]setpts=PTS-STARTPTS,setsar=1,fps=30,format=yuv420p[p{j}];'
    filters+=''.join(f'[p{j}]' for j in range(6))+'concat=n=6:v=1:a=0[out]'
    subprocess.run(args+['-filter_complex_threads','3','-filter_complex',filters,'-map','[out]','-c:v','libx264',
                        '-threads','6','-preset','veryfast','-crf','14','-movflags','+faststart',str(NEW/'highlights.mp4')],check=True)
    fx.verify(NEW/'highlights.mp4',1080)


def bank_update():
    m=Hat(8,NEW/BOX)
    z=np.load(NEW/'pose08.npz')
    local,base,grip=[np.load(SOFT/f'{name}.npy') for name in ['local','base','grip']]
    local[7],err=channels(m,z['skin'])
    base[7]=local[7]
    root=z['base'].astype(float)@m.bind[0]
    base[7,:,0,:3]=root[:,:3,3]-m.bind[0,:3,3]
    base[7,:,0,3:]=quat(m.inv[0,:3,:3]@root[:,:3,:3])
    grip[7]=m.deform(z['skin'],z['nose'])[:,vertex(m)]
    for name,arr in [('local',local),('base',base),('grip',grip)]:
        assert np.isfinite(arr).all()
        np.save(NEW/(name+'.npy'),arr.astype('<f4'))
    atomic(NEW/'motion.f32',base.astype('<f4').tobytes())
    fit=json.loads((SOFT/'fit.json').read_text(encoding='utf8'))
    for i in (3,4,8):
        row=fit['hats'][i-1]
        if i in (3,4):
            p=NEW/f'hat_{i}.glb'
            remap=np.load(NEW/f'remap{i:02}.npy')
            row['grip_vertex']=int(np.flatnonzero(remap==row['grip_vertex'])[0])
        else:
            p=NEW/BOX
            row['fk_max_error']=err
        b=Hat(i,p)
        assert np.linalg.norm(b.pos[row['grip_vertex']]-row['grip_xyz'])<1e-6
        row.update(source=p.relative_to(ROOT).as_posix(),sha256=b.sha,blink=b.blink)
    fit['local_sha256']=sha(NEW/'local.npy')
    atomic(NEW/'fit.json',json.dumps(fit,indent=2,ensure_ascii=False).encode('utf8'))
    from grip_surface import surface
    import io
    b=io.BytesIO()
    for i in range(1,13):
        path=NEW/f'hat_{i}.glb' if i in (3,4) else SOFT/f'gaze/hat_{i}.glb' if i<12 else model(i).path
        surface(i,path,b)
    atomic(NEW/'grip.bin',b.getvalue())


if __name__=='__main__':
    bank_update()
    if '--assets' not in sys.argv:compose()
