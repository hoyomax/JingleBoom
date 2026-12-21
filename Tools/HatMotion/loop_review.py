"""Check and render the actual, reloaded runtime GLBs rather than the source mesh."""
from selected_video import *
from contact import intersects
from loop_pieces import BASE,WORK,PATCH,components,islands,APP
from spring_v3 import transforms
import loop_pieces
from soft_fx import fx

def skin_for(i,kind='throw',old=False):
    m=Hat(i,(BASE if old else PATCH)/f'hat_{i}.glb')
    sk=np.load((NEW if i==8 else SOFT)/f'pose{i:02}.npz')['skin']
    if kind=='tap' and i==8:sk=m.globals_to_skin(transforms(m,taps())@m.bind)
    if kind=='still':sk=np.broadcast_to(np.eye(4),(N,12,4,4)).copy()
    return m,sk

def audit(i,kind,old=False):
    m,sk=skin_for(i,kind,old)
    vs=islands(m)
    faces=[m.f[k] for k in components(m)]
    q=m.deform(sk)
    inv=np.linalg.inv(sk[:,0])
    q=(q@inv[:,:3,:3].transpose(0,2,1)+inv[:,None,:3,3])*1000.
    # Cull far-off surfaces once per audit, then run exact triangle checks.
    if i==8:
        for k in (0,2,3):
            f=faces[k]
            src=m.pos[f]*1000.
            if k==0:faces[k]=f[src[:,:,1].max(1)>105]

    if i==5:
        faces[0]=faces[0][(m.pos[faces[0],0].max(1)>.027)&(m.pos[faces[0],1].max(1)>.068)]
    cache={}
    def bounds(idx):
        key=tuple(idx)
        if key not in cache:
            f=np.vstack([faces[j] for j in idx])
            v=q[:,np.unique(f)]
            cache[key]=f,v.min(1),v.max(1)
        return cache[key]
    def crosses(a,b):
        fa,la,ha=bounds(a)
        fb,lb,hb=bounds(b)
        frames=np.flatnonzero(np.all((ha>=lb)&(la<=hb),1))
        return [int(j) for j in frames if intersects(q[j],fa,fb)]
    info={}
    if i==8:
        errors=[]
        for j,idx in enumerate(vs[9:]):
            x=m.pos[idx]*1000
            d=np.linalg.norm(x[:,None,:]-x[None,:,:],axis=-1)
            a=q[:,idx]
            dist=np.linalg.norm(a[:,:,None,:]-a[:,None,:,:],axis=-1)
            errors.append(float(abs(d-dist).max()))
        info['max_length_change_mm']=max(errors)
        info['max_length_change_at_30hz_mm']=float(max(np.abs(np.linalg.norm(
            q[::3,idx][:,:,None]-q[::3,idx][:,None,:],axis=-1)-np.linalg.norm(
            m.pos[idx][:,None]-m.pos[idx][None,:],axis=-1)*1000).max() for idx in vs[9:]))
        print('length',info,flush=True)
        for k in range(9,29):
            for j in (0,2,3):
                hit=crosses([k],[j])
                if hit:info[f'{k}_{j}']=hit
            if k>9:
                hit=crosses([k],list(range(9,k)))
                if hit:info[f'{k}_paper']=hit
        before,_=skin_for(i,kind,True)
        for k in (0,1,2,3):
            if not old:
                assert np.all(m.w[vs[k]]==before.w[vs[k]])
    else:
        for parts,key in [([0],'mint'),([5,7,8,12],'glaze')]:
            info[key]=crosses([2],parts)
        top=faces[0]
        faces[0]=top[m.pos[top,0].max(1)>.065]
        faces[0]=faces[0][m.pos[faces[0],1].max(1)>.207]
        cache.clear()
        info['loose_top']=[int(f) for f in np.setdiff1d(np.arange(N),crosses([0],[26]))]
        info['detached']=[int(f) for f in np.setdiff1d(np.arange(N),crosses([2],[26]))]
        ids=vs[2]
        rel=np.linalg.inv(sk[:,11])
        r=m.deform(sk)[:,ids]@rel[:,:3,:3].transpose(0,2,1)+rel[:,None,:3,3]
        for name,center in [('palmL',[72,164,-10]),('palmR',[125,177,-8]),('shoeL',[85,117,-3]),('shoeR',[123,126,-1])]:
            k=np.argmin(np.linalg.norm(m.pos[ids]*1000-center,axis=1))
            a=r[:,k]*1000
            info[name]=dict(extent=np.ptp(a,axis=0).round(2).tolist(),wrap_mm=float(np.linalg.norm(a[357]-a[0])),
                           peak_mm=float(np.linalg.norm(np.diff(a[::3],axis=0),axis=1).max()))
    print(i,kind,old,{s:(len(v),v[:3]) if isinstance(v,list) else v for s,v in info.items()},flush=True)
    atomic(WORK/f'{i}_{kind}{"_before" if old else ""}.json',json.dumps(info,indent=2).encode())
    return info

def label(i):
    art=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(art)
    d.text((W-55,52),'离线动画预览',font=font(24),fill='#f3f9fd',anchor='ra',stroke_width=2,stroke_fill='#0e213368')
    return art

def take(s,i,proof=False):
    m,sk=skin_for(i,'tap' if i==8 else 'still')
    h=load_trace()[i-1]
    record.lining=lambda i:None
    # Work in local space, with the same 90 Hz deform/30 Hz expression sampling.
    identity=np.broadcast_to(np.eye(4),(N,4,4))
    suit=Costume(s,m,sk,identity,identity)
    s.prepare(i,suit,m)
    name='candy' if i==5 else 'paper'
    if not proof:enc=movie(WORK/f'{name}.mp4')
    total=240 if i==5 else 180
    frames=[0,4,8,11,16,23,29,34,42,48,57,67,77,95,103,116,119,120,149,170]
    try:
        for f in (frames if proof else range(total)):
            j=(f%120)*3 if i==5 else f*3
            t=f/30.
            if i==5:
                at=np.array([.084,.165,-.007])
                phi=.14+.14*np.sin(t*np.pi/4)
                e,vp=shot(at,[.267*np.sin(phi),.009,.267*np.cos(phi)],3.53+.18*np.sin(t*np.pi/4))
            else:
                at=np.array([.0,.204,0])
                phi=.045+.185*np.sin(t*.99)
                e,vp=shot(at,[.54*np.sin(phi),-.026,.54*np.cos(phi)],3.87)
            write(s.main['vp'],vp)
            s.main['eye'].value=tuple(e)
            buf,_=s.composite(i,j,h,suit.frame(j),e,vp,lambda:label(i),('loop',i))
            if f in frames:
                Image.frombytes('RGB',(W,H),buf).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(WORK/f'{name}{f}.jpg',quality=96,subsampling=0)
            if not proof:enc.stdin.write(buf)
    finally:
        suit.close()
        if not proof:
            enc.stdin.close()
            assert enc.wait()==0
    board=Image.new('RGB',(4*416,5*234))
    for k,f in enumerate(frames):
        board.paste(Image.open(WORK/f'{name}{f}.jpg').resize((416,234),Image.Resampling.LANCZOS),(k%4*416,k//4*234))
    board.save(WORK/f'{name}.jpg',quality=96)
    if not proof:fx.verify(WORK/f'{name}.mp4',total)

if __name__=='__main__':
    ids=[int(x) for x in sys.argv if x.isdigit()] or [5,8]
    if '--qa' in sys.argv:
        for i in ids:
            for kind in (['throw','tap','still'] if i==8 else ['throw','still']):
                audit(i,kind,'--old' in sys.argv)
    else:
        init()
        s=Studio()
        for i in ids:take(s,i,'--proof' in sys.argv)

