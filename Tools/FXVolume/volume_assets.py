"""PC geometry -> spatial, single-skin clips. No cameras/pictures/texture atlases."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'ArtSource/output/FXVolume/deps'))
from feast import *
from gift_titles import GIFTS,letters
import portable as pt
import feast_geo as food
import wear_motion as wm
import model
import sys, json, struct
DST=ROOT/'app/src/main/assets/volume04'
DST.mkdir(parents=True,exist_ok=True)
# Retessellate curved icing and drumstick meshes directly from the PC recipes.
class Samples:
    def __getattr__(self,k):return getattr(np,k)
    def linspace(self,x,y,n,*args,**kw):
        return np.linspace(x,y,{19:6,33:10,12:5,76:21,32:10,24:9,64:13,65:16,57:15}.get(n,n),*args,**kw)
food.np=Samples()
def height(i):
    h=model.Hat(i,wm.Costume()/f'hat_{i}.glb')
    file=wm.LIVE/f'{i:02}-pose.npz'
    if not file.is_file():
        file=ROOT.parent/'ArtSource/output/FXVolume/Full'/file.name
    skin=np.load(file)['skin'][260:615:6]
    q=np.c_[h.pos,np.ones(len(h.pos))].astype('f')
    dy,sc=wm.meta['hats'][i-1]['fit'][1::2]
    w=(q[:,None,:]*h.w[:,:,None]).reshape(-1,48).astype('f')
    return round(float((w@skin[:,:,1,:].reshape(-1,48).T).max()*sc+dy*.001),3)
def colored(a,c):
    b=a.copy()
    b[:,6:9]*=rgb(c)
    return b
def little():
    # Mint stripe relief, six radial snow-crystal branches, low-poly glass planet.
    disk=Point(0,0).buffer(.91,quad_segs=6)
    seg=Polygon([(0,0),(.69,.61),(.918,.1),(.48,.184)])
    return np.vstack([solid(disk,.128,'f80521'),*[object_at(solid(affinity.rotate(seg,60*i,origin=(0,0)),.022,'fff6e1'),[0,0,.154]) for i in range(6)]])
def snow():
    line=union_all([LineString([(0,0),(0,.93)]),LineString([(-.225,.718),(0,.51),(.225,.718)])])
    v=union_all([affinity.rotate(line,i*60,origin=(0,0)) for i in range(6)])
    return solid(v.buffer(.065,quad_segs=1,join_style='mitre').simplify(.013),.062,'b4efff')
def mini(name):
    if name=='mint':return little()
    if name=='snow':return snow()
    if name=='planet':
        return np.vstack([object_at(icosphere(),scale=.84,color='683de2'),object_at(icosa(),[0,.866,0],.177,'ffc339'),
            *[object_at(icosa(),[.865*sin(a),0,.865*cos(a)],.12,'ffdb37') for a in np.arange(10)*tau/10]])
    if name=='clover':
        return np.vstack([*[object_at(icosa(),[x*.313,y*.313,0],scale=[.47,.47,.13],color='19c757') for x in [-1,1] for y in [-1,1]],
                object_at(icosa(),scale=.24,color='ffbf09')])
    if name=='coin':
        return np.vstack([solid(Point(0,0).buffer(1,quad_segs=4),.105,'f89308'),
            object_at(gem(),[0,0,.15],[.723,.723,.32],'ffed6e'),object_at(gem(),[0,0,-.15],[.723,.723,.32],'ffce41')])
    if name=='gear':
        g=union_all([Point(0,0).buffer(.74,quad_segs=6)]+[affinity.rotate(box(-.118,.57,.118,.948),j*45,origin=(0,0)) for j in range(8)])
        return solid(g.difference(Point(0,0).buffer(.424,quad_segs=4)),.087,'fabc35')
    return motif(name)
def hidden(p=(0,0,0)):return mat(p=p,scale=.00008)
def scatter(style,prop,times,add):
    kind=['snow','coin','gear','clover','mint','star'][style] if prop else motifs[style-1]
    m=mini(kind)
    count=min(15,4400//(len(m)//3))
    rng=np.random.default_rng(style+(79 if prop else 15))
    for j,(a,b,c,d,e) in enumerate(rng.random((count,5))):
        side=1 if j%2 else -1
        mesh=m
        if kind in ['star','hoof','note','shard']:
            mesh=colored(m,(['ff9919','ffe471','fc2112'][j%3] if prop else palettes[style-1][j%3]))
        if prop and style==1 and j==0:mesh=special('coin')
        if prop and style==3 and j==0:mesh=special('clover')
        def key(t):
            t=t-.036*a
            f=wave(t,0,.127,.39,.86+.36*e)
            if prop and j==0 and style in (1,3):
                return mat(y=.66*sin(t*6),x=.23*sin(3*t),z=.376*sin(t*4),p=[0,.038+.115*sin(2.7*t),.131],
                    scale=max(.0001,(.119 if style==1 else .164)*wave(t,0,.23,.88,1.474)))
            if f<=0:return hidden()
            angle=tau*(j+a*.34)/count
            push=1-exp(-5.7*t)
            r=(.23+.24*c)*push
            if prop:
                p=[r*cos(angle),r*sin(angle)+.42*t-.52*t*t,(b-.5)*r*1.33]
            else:
                phi=angle+side*(.24+.65*b)*t
                p=[r*cos(phi),.121+.027*e+t*(.46+.43*c)-.594*t*t,r*sin(phi)*.67]
                if style==7:p[1]+=.048*sin(6.5*t+j)
                if style==2:p[1]+=.11*sin(4*t)
                if style==8:p[1]+=.15*t
                if style==12:p[1]+=.12*push
            return mat(x=.38*sin(7*t+a),y=.59*sin(5*t+j)+(.61*t if kind in ['coin','brick'] else 0),
                z=(d-.5)*1.1+side*(.68+b*1.4)*t,p=p,scale=max(.00008,(.017+.023*e)*f))
        add('Charm'+str(j),4,mesh,[key(t) for t in times])
def actors(p,times,add):
    if p==4:
        # Sample the twelve independent PC hinges without starting an OpenGL context.
        class Cast:
            def __init__(self):self.oven=self
            def item(self,key,M):self.frame.append((key,M))
        a=Cast();frames=[]
        for t in times:
            a.frame=[]
            Gag.ginger(a,t)
            frames.append(a.frame)
        ref=max(frames,key=len)
        for i,(key,_) in enumerate(ref):
            add('Actor'+str(i),4,food.make(key),[mat(scale=.723)@q[i][1] if q else hidden() for q in frames])
    if p==5:
        for side in (-1,1):
            def key(t):
                u=t-(.061 if side==1 else .013)
                f=wave(u,0,.174,.829,1.313)
                theta=-side*(.973+.33*sin(6*t)+.21*side+6.81*smooth(t,.556,1.306))
                return mat(x=-.31+.387*cos(7*t+side),y=3.51*t+side*1.24,z=theta,p=.59*jet(t,side),
                   scale=max(.00008,.119*f*(1.+.246*bell(t,.337,.146)+.34*smooth(t,.54,.94))))
            add('Roast'+str(side+1),4,food.make('roast'),[key(t) for t in times])
def export(n):
    prop=n==12
    gift=n in GIFTS
    style=GIFTS[n][1]+1 if gift else n-12 if prop else n+1
    times=np.linspace(0,1.68,43) if prop else np.linspace(0,4.32,109)
    doc=pt.Bundle();g=doc.j
    g['materials'].append(pt.material('CandyShell',[1.,1.,1.],.23,.32,[.026,.015,.009]))
    g['materials'][0]['emissiveFactor']=[.31,.128,.008]
    code='volume04_'+str(n)
    joints=[];bind=[];pieces=[[] for _ in range(5)]
    g['nodes']=[dict(name=code,skin=0,mesh=0),dict(name='Rig',children=[])]
    seq=doc.acc(times)
    anim=dict(name='Salute',channels=[],samplers=[])
    g['animations']=[anim]
    def add(name,m,mesh,track,parent=1):
        j=len(joints);joints.append(j+2)
        q=np.array(track)
        k=round((.425 if parent==1 else 2.16)/.04)
        # The squash in the PC character's torso can introduce a small shear at the elbow.
        # Resolve to the nearest rotation before glTF TRS serialization.
        R=q[:,:3,:3]
        scale=np.linalg.norm(R,axis=1,keepdims=True)
        u,sv,v=np.linalg.svd(R/scale)
        q[:,:3,:3]=(u@v)*scale
        B=q[k].copy()
        if np.linalg.det(B[:3,:3])<1e-8:
            B=q[np.argmax(np.linalg.det(q[:,:3,:3]))].copy()
        samples=[pt.split(v) for v in q]
        node=dict(name=name)
        if parent==1:g['nodes'][1]['children'].append(j+2)
        else:
            hanger['children'].append(j+2)
            B=anchor@B
        for d,attr in enumerate(['translation','rotation','scale']):
            curve=V([s[d] for s in samples])
            if d==0:curve*=1000
            if d==1:
                for r in range(1,len(curve)):
                    if np.dot(curve[r],curve[r-1])<0:curve[r]*=-1.
            node[attr]=curve[k].tolist()
            if np.max(np.abs(curve-curve[k]))<.000001:continue
            end=len(curve)
            while end>2 and np.max(np.abs(curve[end-2]-curve[end-1]))<1.e-7:end-=1
            anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=j+2,path=attr)))
            anim['samplers'].append(dict(input=seq if end==len(curve) else doc.acc(times[:end]),output=doc.acc(curve[:end]),interpolation='LINEAR'))
        g['nodes'].append(node)
        bind.append(B)
        pts=pt.move(mesh,B);ns=pts[:,3:6]
        ns[np.linalg.norm(ns,axis=1)<.5]=[0,0,1]
        tone=np.clip(pts[:,6:9],0,1)
        if m==0:
            var=.82+.18*np.sin(mesh[:,0]*1300+mesh[:,1]*1860)**2
            tone=np.tile((var*np.where(pts[:,9]<.29,.38,1.))[:,None],(1,3))
        elif m!=4:tone=np.ones_like(tone)
        pieces[m].append(np.c_[pts[:,:6],tone,np.full(len(pts),j)])
    crest=0
    if not prop:
        src=pt.Set(style,letters(n) if gift else None)
        if gift:
            phrase,trail,tip=GIFTS[n]
            g['asset']['extras']=dict(phrase=phrase,trail=trail)
            crest=(tip+.0735)*1.30-.0735
        else:
            crest=height(style)
        poses=V([src.pose(max(.00001,t-.28)) for t in times])
        anchor=src.base.copy()
        anchor[1,3]+=crest
        hanger=dict(name='Puppet',children=[],translation=anchor[:3,3].tolist(),scale=np.diag(anchor)[:3].tolist())
        for j,(name,(m,geo)) in enumerate(src.shapes.items()):
            if name.startswith('Fleck_') and int(name[6:])>=10:continue
            p=poses[:,j].copy()
            p[:,:3,3]*=.001
            p[:,:3,:3]*=np.maximum(.01,smooth(times,.28,.344))[:,None,None]
            geo=geo.copy();geo[:,:3]*=.001
            add(name,m,geo,p,2)
    else:actors(style,times,add)
    scatter(style,prop,times,add)
    if not prop:
        g['nodes'][1]['children'].append(len(g['nodes']))
        g['nodes'].append(hanger)
    assert len(joints)<=63
    g['skins']=[dict(name='Actors',skeleton=1,joints=joints,inverseBindMatrices=doc.acc(np.linalg.inv(bind).transpose(0,2,1)))]
    prim=[];tri=0
    for mid,piece in enumerate(pieces):
        if not piece:continue
        verts,idx=np.unique(np.vstack(piece).round(7),axis=0,return_inverse=True)
        assert len(verts)<65535
        ji=np.zeros((len(verts),4),'B');ji[:,0]=verts[:,9]
        attrs=dict(POSITION=doc.acc(verts[:,:3],'f',34962),NORMAL=doc.acc(norm(verts[:,3:6]),'f',34962),
            JOINTS_0=doc.acc(ji,'B',34962),WEIGHTS_0=doc.acc(np.tile([1.,0.,0.,0.],(len(ji),1)),'f',34962),
            COLOR_0=doc.acc(verts[:,6:9],'f',34962))
        prim.append(dict(attributes=attrs,material=mid,indices=doc.acc(idx.ravel(),'H',34963)))
        tri+=idx.size//3
    g['meshes'].append(dict(name='Assembly',primitives=prim))
    path=DST/f'{n}.glb'
    doc.dump(path)
    print(n,crest,tri,len(joints),path.stat().st_size,flush=True)
    return dict(slot=n,crest=crest,triangles=tri,joints=len(joints),parts=len(prim),bytes=path.stat().st_size)
if __name__=='__main__':
    ids=list(map(int,sys.argv[1:])) or list(range(18))
    rows=[export(i) for i in ids]
    if len(rows)==18:
        (OUT/'runtime').mkdir(exist_ok=True)
        (OUT/'runtime/assets.json').write_text(json.dumps(rows,indent=2))
        (DST/'heights.bin').write_bytes(struct.pack('<12f',*[r['crest'] for r in rows[:12]]))
