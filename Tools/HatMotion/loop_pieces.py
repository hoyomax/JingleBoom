"""Author local four-second FK and rigid-body loops for the mobile Blink clock.
All displacements are added before existing skeletal animation. glTF units are metres.
"""
from model import *
from geometry import components
from export_v3 import Writer
from selected_release import blocks,native,surface,atomic,sha
import io,sys
BASE=ROOT/'output/HatMotionV3/final_v8/payload/winter'
APP=ROOT/'app/src/main/assets/winter'
WORK=ROOT/'output/HatMotionV3/loops'
PATCH=WORK/'winter'
PATCH.mkdir(parents=True,exist_ok=True)
K=120
phase=2*np.pi*np.arange(K)/K
S,C=np.sin,np.cos

def islands(m):
    return [np.unique(m.f[f]) for f in components(m)]

def smooth(a,b,t):
    u=np.clip((t-a)/(b-a),0,1)
    return u*u*(3.-2.*u)

def turn(axis,degrees):
    direction=np.asarray(axis)/np.linalg.norm(axis)
    half=np.deg2rad(degrees)*.5
    return rot(np.c_[S(half)[:,None]*direction,C(half)])

def arm_regions(m,ids):
    """Flood from the palms up to the shoulder cuts, welding UV seams for membership only.
    A bounding box alone includes the mouth and the end of the candy hook.
    """
    p=m.pos[ids]*1000
    x,y,z=p.T
    faces=np.searchsorted(ids,m.f[components(m)[2]])
    _,key=np.unique(p.round(2),axis=0,return_inverse=True)
    u=faces.ravel()
    v=np.roll(faces,1,axis=1).ravel()
    def grow(seed,allow):
        use=allow[u]&allow[v]
        a,b=key[u[use]],key[v[use]]
        root=np.arange(key.max()+1)
        for k in range(len(root)):
            prev=root.copy()
            np.minimum.at(root,a,root[b])
            np.minimum.at(root,b,root[a])
            root=root[root]
            if np.array_equal(root,prev):break
        j=np.linalg.norm(p-seed,axis=1).argmin()
        return allow&(root[key]==root[key[j]])
    left=grow([72,163,-8],(x<93)&(y>150))
    right=grow([125,177,-8],(x>109.8)&(y>154))
    assert left.sum()==709 and right.sum()==863
    assert y[left].max()<170 and y[right].min()>159
    return left,right

def struggle(m,n,v):
    # Work in mm, in the little character's rest space. His face and the knot
    # on the candy hook stay on pom_pom. Arms and shoes are one welded mesh.
    t=phase
    ids=v[2]
    p=m.pos[ids]*1000
    x,y,z=p.T
    assert len(ids)==4960 and np.all(m.w[ids,11]==1)
    pos=np.tile(p,(K,1,1))
    norm=np.tile(n[ids],(K,1,1))
    def bend(mask,pivot,axis,deg):
        idx=np.flatnonzero(mask>0)
        r=turn(axis,deg).transpose(0,2,1)
        a=mask[None,idx,None]
        d=pos[:,idx]-pivot
        pos[:,idx]+=a*(d@r-d)
        b=norm[:,idx]
        norm[:,idx]+=a*(b@r-b)
    # Two uneasy flurries separated by a softer, still moving recovery.
    beat=1.0+.16*S(2*t+.4)-.09*C(3*t)
    a=8*t+.42*S(3*t-.65)+.34*S(t)
    b=10*t+.54*S(2*t+.4)+.23*C(5*t)
    reach=.5+.5*C(3*t-.2)
    arm_l,arm_r=arm_regions(m,ids)
    l=arm_l*smooth(93,89.5,x)
    r=arm_r*smooth(109.8,113.5,x)
    face=(y>=160)&~(arm_l|arm_r)
    # Elbows lag the shoulders, fingers sweep forward as the arm comes down.
    bend(l*smooth(87,82,x),[84,156,-11],[.1,.38,1],11*S(a-.74)-5+5*C(3*t))
    bend(l,[94,158,-11],[.17,-.31,1],13+beat*20*S(a)+8*reach)
    bend(r*smooth(115,121,x),[118,166,-10],[0,.38,1],10*S(a+.49)-6*C(2*t))
    bend(r,[109,164,-10],[-.19,.54,1],-14+beat*23*S(a+1.1)+7*S(3*t))
    # Bent hips and hard shoes. Separate ankle recoil from the main scissor kick.
    leg=smooth(138,132,y)
    left=leg*smooth(103,99,x)
    right=leg*smooth(101,106,x)
    bend(left*smooth(131,124,y),[92.8,128,-7],[.34,.22,1],13*S(b-.75)+5*S(3*t))
    bend(right*smooth(110,116,x),[114,130,-6],[.17,.43,1],-16*S(b+.25)+4*C(2*t))
    bend(left,[98,135,-9],[-.78,.19,1],-2+beat*26*S(b)+7*S(3*t))
    bend(right,[106,135,-9],[.58,-.12,1],-6+beat*33*S(b+.28)+6*C(3*t))
    # The jaw ends above both shoulders. All of the head stays in the same
    # local frame as the eyes, with FK blended into the torso below it.
    spine=smooth(160,143,y)
    spine[arm_l]=(1-l[arm_l])*spine[arm_l]+l[arm_l]*smooth(160,143,157.)
    spine[arm_r]=0.
    bend(spine,[101,164,-10],[.09,1,0],10*S(5*t-.4)+6*S(2*t))
    bend(spine,[101,164,-10],[.21,0,1],7*S(5*t+.7)+3*S(3*t)+9)
    norm/=np.maximum(np.linalg.norm(norm,axis=2,keepdims=True),1e-8)
    # Factor the forward-kinematic performance into eight bounded controls and
    # an offset. The renderer only needs non-negative morph weights and one mesh.
    assert np.array_equal(pos[:,face],np.broadcast_to(p[face],pos[:,face].shape))
    d=np.concatenate([pos-p,(norm-n[ids])*3.2],axis=2)
    d[:,face]=0
    live=np.flatnonzero(np.max(abs(d),axis=(0,2))>1e-6)
    data=d[:,live].reshape(K,-1)
    center=data.mean(0)
    u=data-center
    q=np.linalg.eigh(u@u.T)[1][:,-8:][:,::-1]
    coeff=q.T@u
    lo=q.min(0)
    width=np.ptp(q,axis=0)
    weights=np.c_[np.ones(K),(q-lo)/width]
    basis=np.vstack([center+lo@coeff,coeff*width[:,None]])
    err=np.linalg.norm((weights@basis-data).reshape(K,-1,6)[:,:,:3],axis=2)
    print('05 FK error mm: RMS %.3f peak %.3f'%(np.mean(err**2)**.5,err.max()))
    result=np.zeros((9,len(n),6),'f')
    result[:,ids[live]]=basis.reshape(9,-1,6)/np.array([1000,1000,1000,3.2,3.2,3.2])
    return weights,result,['StruggleRest']+['Struggle%02d'%i for i in range(1,9)]

# Millimetre slots chosen outside the swept envelope of the tilting lid.
SLOTS=np.array([
    [-117,150,-28],[103,182,-33],[119,163,42],[-126,157,51],
    [-20,180,-104],[23,184,-96],[57,192,-83],[26,165,121],
    [56,173,83],[85,181,12],[81,167,-63],[76,177,57],
    [130,152,-66],[-46,172,-79],[-48,161,77],[-16,162,109],
    [-74,163,4],[-128,139,-76],[-99,146,17],[-81,146,-83],
],float)/1000
def floaters(m,n,v):
    assert list(map(len,v[9:]))==[28]*4+[4]*16
    # Four independent angular clocks. Each ribbon/paper has its own axis, spin
    # direction, centre, orbit and launch phase. Rest-space cos/sin pairs span
    # *exact* rigid rotations at every sample; no linear spring stretch.
    t=2*np.pi*np.arange(K*3)/(K*3)
    angle=[.45*S(4*t)+.18*S(6*t-.9),.44*S(5*t+1.5)+.14*S(3*t+.2),
           3*t+.27*S(4*t),4*t-.38*C(3*t)]
    weights=np.stack([np.ones(len(t))]+[q*.5+.5 for a in angle for q in [C(a),S(a)]],1)
    result=np.zeros((9,len(n),6),'f')
    for i,ids in enumerate(v[9:]):
        c=m.pos[ids].mean(0)
        side=np.sign(c[0])
        a=i*2.399963+1.2
        if i<4:
            group=[0,1,0,1][i]
            axis=[.95*side,.28*C(a),.57*side]
            dims=[.005,.005,.006]
        else:
            group=2+i%2
            axis=[.8*S(a),.77*C(a),1. if i%3 else -1.]
            dims=[.006,.007,.007]
        center=SLOTS[i]
        axis=np.array(axis)/np.linalg.norm(axis)
        offset=np.hstack([m.pos[ids]-c,n[ids]]).reshape(-1,3)
        if i<4:offset=offset@turn([0,0,1],np.array([[29,6,-8,8][i]]))[0].T
        # Rest positions, including the grip table, use the centres of these paths.
        m.pos[ids]=center+offset[0::2]
        n[ids]=offset[1::2]
        along=(offset@axis)[:,None]*axis
        across=(offset-along).reshape(-1,6)
        sweep=np.cross(axis,offset).reshape(-1,6)
        result[0,ids]=along.reshape(-1,6)-np.hstack([m.pos[ids],n[ids]])
        result[0,ids,:3]+=center
        result[1+group*2,ids]=2*across
        result[2+group*2,ids]=2*sweep
        # Extra off-axis drift, phase-shifted per piece.
        orbit=2+(i//2)%2
        result[1+orbit*2,ids,:3]+=2*np.array([C(a),S(a),C(a+.3)])*dims
        result[2+orbit*2,ids,:3]+=2*np.array([-S(a),C(a),-S(a+.3)])*dims
        result[0,ids]-=.5*result[1:,ids].sum(0)
    return weights,result,['PaperRest']+[f'{name}{q}' for name in ('RibbonA','RibbonB','FlutterA','FlutterB') for q in ('Cos','Sin')]

def sparse(w,values):
    ids=np.flatnonzero(np.any(values!=0,axis=1))
    if not len(ids):ids=np.array([0])
    def view(data):
        w.blob.extend(bytes(-len(w.blob)%4))
        w.g['bufferViews'].append(dict(buffer=0,byteOffset=len(w.blob),byteLength=data.nbytes))
        w.blob.extend(data.tobytes())
        return len(w.g['bufferViews'])-1
    v=dict(type='VEC3',componentType=5126,count=len(values),
           min=values.min(0).tolist(),max=values.max(0).tolist(),
           sparse=dict(count=len(ids),indices=dict(bufferView=view(ids.astype('<u2')),componentType=5123),
                       values=dict(bufferView=view(values[ids].astype('<f4')))))
    w.g['accessors'].append(v)
    return len(w.g['accessors'])-1

def author(i,meta):
    file=f'hat_{i}.glb'
    m=Hat(i,BASE/file)
    w=Writer(m.path)
    v=islands(m)
    mesh,=w.g['meshes']
    primitives=mesh['primitives']
    normals=np.vstack([w.read(pr['attributes']['NORMAL']) for pr in primitives])
    # Seat the bottom of the cord inside the candy instead of ending 1.2mm above it.
    # Lock each end to its host and blend the free span only.
    if i==5:
        wire=v[26]
        m.pos[wire]+=smooth(.236,.205,m.pos[wire,1])[:,None]*[-.0014,-.0045,0]
        m.pos[wire]+=smooth(.215,.236,m.pos[wire,1])[:,None]*[-.00045,.0025,0]
        part=primitives[0]['attributes']
        js=w.read(part['JOINTS_0'])
        wt=w.read(part['WEIGHTS_0'])
        ps=w.read(part['POSITION'])
        ps[wire]=m.pos[wire]
        js[wire]=np.argsort(m.order)[[9,11,0,0]]
        u=smooth(.202,.235,ps[wire,1])
        wt[wire]=np.c_[u,1-u,0*u,0*u]
        m.w[wire,9]=u
        m.w[wire,11]=1-u
        cap=wire[ps[wire,1]>.231]
        tip=v[0][np.linalg.norm(m.pos[v[0]]-[.092,.239,-.007],axis=1).argmin()]
        m.w[cap]=m.w[tip]
        js[cap]=np.argsort(m.order)[7:11]
        wt[cap]=m.w[tip,7:11]
        part.update(POSITION=w.add(ps,where=34962),JOINTS_0=w.add(js,where=34962),WEIGHTS_0=w.add(wt,where=34962))
    weights,d,names=(struggle if i==5 else floaters)(m,normals,v)
    stride=3 if i==8 else 1
    assert weights.shape==(120*stride,9) and weights.min()>=0 and weights.max()<=1
    mesh['weights'][3:3]=[0.]*9
    mesh['extras']['targetNames'][3:3]=names
    start=0
    free=np.concatenate(v[9:]) if i==8 else []
    for part in primitives:
        attr=part['attributes']
        end=start+w.g['accessors'][attr['POSITION']]['count']
        if len(free):
            mask=free[(free>=start)&(free<end)]-start
            if len(mask):
                js=w.read(attr['JOINTS_0'])
                wt=w.read(attr['WEIGHTS_0'])
                js[mask]=0
                wt[mask]=[1,0,0,0]
                attr.update(JOINTS_0=w.add(js,where=34962),WEIGHTS_0=w.add(wt,where=34962),
                            POSITION=w.add(m.pos[start:end],where=34962),NORMAL=w.add(normals[start:end],where=34962))
        if d[:,start:end].any():
            patch=[dict(POSITION=sparse(w,k[:,:3]),NORMAL=sparse(w,k[:,3:])) for k in d[:,start:end]]
        else:
            blank=sparse(w,np.zeros((end-start,3),'f'))
            patch=[dict(POSITION=blank,NORMAL=blank)]*len(names)
        part['targets'][3:3]=patch
        start=end
    assert start==len(d[0])
    row=meta['hats'][i-1]
    assert row['indices']==[3,4,5,6]
    row['indices']=[12,13,14,15]
    old=np.array(row['blink'])
    eye=np.array([np.interp(np.arange(K*stride)/stride,np.arange(K+1),np.r_[a,a[0]]) for a in old.T]).T
    y=np.column_stack([eye[:,:3],weights,eye[:,3:]]).astype('<f4')
    row['blink']=y[::stride].tolist()
    a=w.g['animations'][0]
    assert a['name']=='Blink'
    sm,=a['samplers']
    sm.update(input=w.add(np.arange(K*stride+1)/(30*stride)),output=w.add(np.vstack([y,y[0]]).ravel()),interpolation='LINEAR')
    dest=PATCH/file
    w.save(dest)
    check=Hat(i,dest)
    assert np.allclose(m.pos,check.pos,atol=1e-7) and np.array_equal(m.f,check.f)
    assert i!=8 or np.all(check.w[free,0]==1)
    assert i!=5 or np.allclose(m.w,check.w,atol=1e-7)
    row.update(packed_sha256=check.sha,derived_from=m.sha,sha=check.sha)
    print('loop',i,check.blink,dest.stat().st_size,flush=True)

def make():
    meta=json.loads((BASE/'catalogue.json').read_text())
    for i in (5,8):author(i,meta)
    block=blocks((BASE/'grip.bin').read_bytes())
    buf=io.BytesIO()
    surface(5,PATCH/'hat_5.glb',buf)
    block[4]=buf.getvalue()
    buf=io.BytesIO()
    surface(8,PATCH/'hat_8.glb',buf)
    block[7]=buf.getvalue()
    atomic(PATCH/'grip.bin',b''.join(block))
    atomic(PATCH/'catalogue.json',json.dumps(meta,separators=(',',':')).encode())
    print(native(PATCH/'grip.bin'))

if __name__=='__main__':make()

