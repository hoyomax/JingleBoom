"""Orient the meniscus using thermometer geometry, not screen space."""
import json
import numpy as np
from model import Hat,N,DT,affine,OUT
from export_v3 import ICE as OLD_ICE,ZERO,DEST,Writer,playback,sha
from drive import smooth,IDENTITY,grab_vertex,vector_rotation
from acting_v3 import world_with_grip


V4=OLD_ICE.parents[1]/'ice_v4'/'06_frozen_ice'
ICE=V4 if (V4/'ready.json').exists() else OLD_ICE
START=2.2


def hold_point(m):
    # Pick the front, upper-right ice ridge, well away from the transparent side face.
    preferred=np.array([.08585248,.202,.07141412])
    distance=np.linalg.norm(m.pos-preferred,axis=1)
    distance[m.mat!='MAT_IcePrism']=np.inf
    return int(distance.argmin())


def gauge():
    raw=json.loads((ICE/'thermo.json').read_text(encoding='utf8'))
    b,z,f=[np.array(raw[k+'_xyz']) for k in ('base','zero','full')]
    degrees=float(raw.get('full_celsius',36))
    if ICE==V4:
        assert degrees==40,raw
    return b,z,f,degrees


def datum():
    b,z,f,degrees=gauge()
    return b,z,z+(f-z)*(36/degrees)


def liquid():
    mark=json.loads((ICE/'ready.json').read_text(encoding='utf8'))
    assert mark['ready'] and mark['glb_sha256']==sha(ICE/ZERO)
    w=Writer(ICE/ZERO)
    m=Hat(6,ICE/ZERO)
    assert not m.w[:,1].any() and m.parent[1]==0
    b,z,f=datum()
    axis=z-b
    delta=f-z
    shift=np.linalg.solve(m.bind[m.parent[1],:3,:3],delta)
    count=0
    front,root=[int(np.where(m.order==j)[0][0]) for j in [1,0]]
    for mesh in w.g['meshes']:
        for p in mesh['primitives']:
            if w.g['materials'][p['material']]['name']!='MAT_ThermoRed':
                continue
            a=p['attributes']
            v=w.read(a['POSITION'])
            u=(v-b)@axis/(axis@axis)
            assert abs(u.min())<1.e-5 and abs(u.max()-1)<1.e-5
            u=np.where(u<1.e-5,0,np.where(u>1-1.e-5,1,u))
            j=np.zeros((len(v),4),dtype='u1')
            wt=np.zeros((len(v),4),'f')
            j[:,0]=np.where(u==1,front,root)
            j[:,1]=np.where((u<1)&(u>0),front,0)
            wt[:,0]=np.where(u==1,1,1-u)
            wt[:,1]=1-wt[:,0]
            a['JOINTS_0']=w.add(j,where=34962)
            a['WEIGHTS_0']=w.add(wt,where=34962)
            count+=len(v)
    assert count and count==(m.mat=='MAT_ThermoRed').sum()
    # Hermite smoothstep with both endpoint tangents exactly zero in the portable clip.
    key=w.add([0,3])
    start=np.array(w.node(1)['translation'])
    v=w.add(np.vstack([np.zeros(3),start,np.zeros((2,3)),start+shift,np.zeros(3)]))
    w.g['animations'].append(dict(name='WarmTo36',extras=dict(loop=False),
            samplers=[dict(input=key,output=v,interpolation='CUBICSPLINE')],
            channels=[dict(sampler=0,target=dict(node=w.ids['brim_front'],path='translation'))]))
    w.save(DEST/ZERO)
    out=Hat(6,DEST/ZERO)
    red=out.mat=='MAT_ThermoRed'
    assert out.blink==m.blink and np.array_equal(out.order,m.order)
    assert np.array_equal(out.w[~red],m.w[~red])
    assert np.array_equal(m.pos,out.pos)
    _,_,max_point,maximum=gauge()
    info=dict(bone='brim_front',canonical=1,glb_slot=front,shift_parent_xyz=shift.tolist(),
              max_xyz=max_point.tolist(),max_celsius=maximum,source=ICE.parent.name,
              rest_position=start.tolist(),duration_s=3.,start_c=0,end_c=36,curve='smoothstep',
              base_xyz=b.tolist(),zero_xyz=z.tolist(),full_xyz=f.tolist(),liquid_vertices=count,
              input_sha256=m.sha,output_sha256=out.sha)
    (DEST/'runtime.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    print(info,flush=True)


def handheld(t):
    # The close-up resolves the short liquid oscillations before the 3s warm-up.
    a=smooth((t-.26)/.24)*(1-smooth((t-1.30)/.32))
    phase=2*np.pi*(2.73*(t-.30)+.055*(t-.30)**2)
    return a,phase


def slosh(hand,active):
    # Same high-pass velocity, dead zone and damped liquid response as ShakeGauge.kt.
    velocity=np.zeros(3)
    slow=np.zeros(3)
    out=np.zeros(len(hand))
    level=rate=0.
    for j in range(1,len(hand)):
        if not (active[j-1] and active[j]):
            velocity[:]=slow[:]=0
            level=rate=0.
            continue
        velocity+=((hand[j]-hand[j-1])/DT-velocity)*(1-np.exp(-34*DT))
        slow+=(velocity-slow)*(1-np.exp(-7.5*DT))
        drive=np.clip((np.linalg.norm(velocity-slow)-.125)*1.14,0.,.96)
        count=int(DT*240)+1
        for _ in range(count):
            rate+=((drive-level)*1150-rate*33)*DT/count
            level+=rate*DT/count
            if level<=0 or level>=1.07:
                rate=0.
                level=np.clip(level,0.,1.07)
        if drive==0 and level<.001 and rate<=0:
            level=rate=0.
        out[j]=level
    return out


def ice_pose(m,h,close):
    t=np.arange(N)*DT
    onset=int(round(START/DT)) if close else int(np.flatnonzero(h[:,16]==3)[0])
    seconds=np.clip((np.arange(N)-onset)*DT,0.,3.)
    u=smooth(seconds/3.)
    if close:
        a,phase=handheld(t)
        motion=np.column_stack([.014*a*np.sin(phase+.18),.032*a*np.sin(phase),.004*a*np.sin(phase)])
        u+=slosh(motion,t<1.83)
    else:
        u+=slosh(h[:,8:11],h[:,16]==1)
    # Smoothstep's analytic inverse maps both shaking and warming into the same slider.
    skin=playback(m,'WarmTo36',3*(.5-np.sin(np.arcsin(1-2*u)/3)))
    if close:
        roll=vector_rotation((a*np.sin(phase))[:,None]*[.015,.017,-.10])
        point=hold_point(m)
        world=affine(roll,motion+[0,1.36,-1.],m.pos[point])
    else:
        # A rigid block recoils in surprise, keeping both transparent shells registered.
        q=t-t[np.flatnonzero(h[:,16]==1)[0]]
        catch=np.maximum(0,q)
        ring=np.exp(-3.95*catch)*np.sin(18*catch)*smooth(catch/.042)
        S=np.load(OUT/'poses.npz')['skin'][5,:,0].astype(float)
        D=affine(vector_rotation(np.deg2rad(ring[:,None]*[-3.1,4.8,2.1])),ring[:,None]*[0,.003,0])
        skin=(S[:,None]@D[:,None]@skin).astype('f')
        world=world_with_grip(h,m,skin[:,np.argsort(m.order)],grab_vertex(m))
    return skin,world,IDENTITY,u


def check_ice(m,suit,values,close):
    b,z,f=datum()
    v=m.pos
    red=m.mat=='MAT_ThermoRed'
    w=m.w[:,1]
    assert not np.any(w[~red])
    # Use rigid fiducials on the dial to remove all common body motion.
    dial=np.isin(m.mat,['MAT_ThermoDial','MAT_ThermoReadout'])
    fixed=np.isin(m.mat,['MAT_ThermoBulb','MAT_ThermoGlass','MAT_IceInner','MAT_IceOuter',
                        'MAT_IceGlint','MAT_IcePrism','MAT_IceCore','MAT_ThermoReadout'])
    # Estimate orthogonal frame from the full dial and bulb, including depth.
    ids=dial|(m.mat=='MAT_ThermoBulb')
    ref=np.c_[v[ids],np.ones(ids.sum())]
    trans=np.linalg.pinv(ref)@suit.local[:,ids]
    def error(ids,delta=0):
        points=v[ids]+values[:,None,None]*delta
        pos=points@trans[:,:3]+trans[:,None,3,:]
        return np.linalg.norm(pos-suit.local[:,ids],axis=-1).max()*1000
    onset=int(round(START/DT)) if close else 181
    report=dict(lower_error_mm=error(red&(w==0)),upper_error_mm=error(red&(w==1),f-z),
                fixed_error_mm=error(fixed),column_error_mm=error(red,w[red,None]*(f-z)),
                travel_mm=np.linalg.norm(f-z)*1000,first_warm_sample=int(onset+1),
                max_shake_celsius=float(36*values[:onset].max()),full_sample=int(np.flatnonzero(values==1)[0]))
    assert all(v<.002 for k,v in report.items() if 'error' in k)
    assert values[0]==values[onset]==0 and values[-1]==1 and np.all(np.diff(values[onset:])>=0)
    assert abs(report['full_sample']-onset-270)<=1 and values[:onset].max()>(.15 if close else .02)
    np.save(DEST/('temperature_close.npy' if close else 'temperature.npy'),(values*36).astype('f'))
    print(report,flush=True)
    (DEST/('tap06.json' if close else 'check06.json')).write_text(json.dumps(report,indent=2),encoding='utf8')


def close_camera(t,world):
    from record_v3 import shot,ease
    u=ease(t,2.27,3.36)
    b,z,f,maximum=gauge()
    center=(b+f)*.5
    pull=ease(t,1.53,2.15)
    at=np.array([0,1.36,-1.])+(1-u)*np.array([0.,.14-.078*pull,0])+u*center
    off=(1-u)*np.array([-.023+.014*t,.068,.564+.153*pull])+u*np.array([.047,.014,.204])
    return shot(at,off,2.44)


if __name__=='__main__':
    liquid()
