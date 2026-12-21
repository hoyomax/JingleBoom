"""Position based cloth simulation of the welded ribbon with hinge and membrane constraints."""
from alive import *
g,reader,_=read_glb(APP/'lid.glb')
bow,lid=g['meshes'][0]['primitives']
r0=reader(bow['attributes']['POSITION'])
u,inv=np.unique(r0.round(5),axis=0,return_inverse=True)
inv=inv.ravel();u=u.astype(float)
f=inv[reader(bow['indices'])].reshape(-1,3)
P=reader(lid['attributes']['POSITION'])
knots=(np.abs(u[:,0])<.132)&(u[:,1]<.437)
free=smooth((np.abs(u[:,0])-.105)/.305)
free[knots]=0
# Fabric thickness rests above the icing. Sample the support by a radial upper envelope.
rad=np.linalg.norm(P[:,[0,2]],axis=1)
rs=np.linspace(0,.84,101)
cap=np.array([P[np.abs(rad-r)<.06,1].max(initial=.05) for r in rs])
floor_y=np.minimum(u[:,1]-.002,np.interp(np.linalg.norm(u[:,[0,2]],axis=1),rs,cap)+.006)
def solve():
    # Weld UV seams. Hinge diagonals follow the two opposite vertices per edge.
    adjacent={}
    for a,b,c in f:
        for i,j,k in [(a,b,c),(b,c,a),(c,a,b)]:adjacent.setdefault(tuple(sorted([i,j])),[]).append(k)
    structural=np.array(list(adjacent))
    bend=np.array([a for a in adjacent.values() if len(a)==2])
    edges=np.vstack([structural,bend]);i,j=edges.T
    lengths=np.linalg.norm(u[i]-u[j],axis=1)
    gain=np.r_[np.full(len(structural),1.),np.full(len(bend),.36)]
    weight=free+.05;weight[knots]=0
    factor=gain/np.maximum(1e-8,weight[i]+weight[j])
    div=np.bincount(np.r_[i,j],weights=np.tile(gain,2),minlength=len(u))
    norm=weight*.89/np.maximum(1,div)
    dt=1/180
    p=u.copy()
    velocity=np.zeros_like(u);out=[];prev=[]
    # 0.4 s of pre-roll. Compute moving-frame inertial forcing with world coordinates.
    for t in np.arange(96):
        x,R,_,_=lid_pose(t)
        prev.append(u@R.T*.75+x)
    prev=np.array(prev);acc=np.zeros_like(prev)
    acc[1:-1]=(prev[2:]+prev[:-2]-2*prev[1:-1])*900
    acc[0]=acc[1]
    acc*=np.minimum(1.,155./np.maximum(.01,np.linalg.norm(acc,axis=-1)))[:,:,None]
    for n in range(-72,96*6):
        t=max(n/6,0)
        x,R,_,_=lid_pose(min(95,t))
        force=([0,-9.81,0]-mix(acc,min(95,t)))@R/.75
        # Restoring force of stiff velvet, reinforced knot, and inertial drag.
        old=p.copy()
        force=force*(free[:,None]**.7)*.62
        force+=((u-p)*(260+500*(1-free))[:,None])
        velocity*=np.exp(-dt*8.4)
        p+=velocity*dt+force*dt*dt
        for loop in range(9):
            d=p[j]-p[i]
            l=np.linalg.norm(d,axis=1)
            q=d*((1-lengths/np.maximum(1.e-8,l))*factor)[:,None]
            for k in range(3):
                p[:,k]+=norm*(np.bincount(i,weights=q[:,k],minlength=len(u))-np.bincount(j,weights=q[:,k],minlength=len(u)))
            p[knots]=u[knots]
            p[:,1]=np.maximum(floor_y,p[:,1])
            # Preserve the stitching and prevent a fold crossing the centre seam.
            dx=p-u
            limit=.141*free+.003
            p=u+dx*np.minimum(1.,limit/np.maximum(1.e-9,np.linalg.norm(dx,axis=1)))[:,None]
        velocity=(p-old)/dt
        if n>=0 and n%6==0:out.append(p-u)
    delta=np.array(out)
    # Neutralize the small pre-roll drape after settling, avoiding a component reset pop.
    delta*=smooth((95-np.arange(96))/15)[:,None,None]
    # The inner core of the double-sided loops is stiffened. Project the simulation
    # onto low-stretch wing rotations, retaining independently driven tail folds.
    raw=delta.copy()
    for side in (-1,1):
        radius=u[:,0]*side
        mask=radius>.10
        center=np.array([side*.130,.313,0.])
        a=u-center
        wt=smooth((radius-.11)/.26)*smooth((u[:,1]-.18)/.25)
        for j in range(96):
            c=(a*wt[:,None]).T@(a+raw[j])
            U,S,Vh=np.linalg.svd(c)
            R=U@Vh
            motion=(a@R-a)*smooth((radius-.105)/.29)[:,None]
            tail=1-smooth((u[:,1]-.29)/.19)
            mixf=.09+.16*tail
            motion=motion*(1.-mixf[:,None])+raw[j]*mixf[:,None]
            motion[:,1]=np.maximum(motion[:,1],floor_y-u[:,1])
            delta[j,mask]=motion[mask]
    delta[:,knots]=0
    delta[1:-1]=.20*delta[:-2]+.60*delta[1:-1]+.20*delta[2:]
    shape,w=reduce_keys(delta,4)
    rec=np.einsum('na,aij->nij',w,shape)
    tip=smooth((u[:,0]-.165)/.28)
    left=smooth((-u[:,0]-.19)/.22)
    bias=(.108*tip+.031*left)*(1-smooth((u[:,1]-.126)/.48))
    # Fit the complete track on top of the icing.
    needed=.205-.073*smooth((np.abs(u[:,0])-.10)/.67)
    gap=(u[None,:,1]+bias+rec[:,:,1]).min(0)-needed
    bias+=np.maximum(-gap,0)
    bias[knots]=0
    # Bring the pinned stitch down onto the lid. Calibrated by knot_check.py.
    bias-=.04256*(1.-smooth((np.abs(u[:,0])-.072)/.16))*(1.-smooth((u[:,1]-.242)/.183))
    disp=np.linalg.norm(rec,axis=2)*750
    deformed=u+rec
    ratio=np.linalg.norm(deformed[:,structural[:,0]]-deformed[:,structural[:,1]],axis=2)/np.maximum(1.e-8,lengths[:len(structural)])
    print('millimetres',np.round(disp.max(1)[::3],2),'pin',disp[:,knots].max(),'stretch',np.percentile(ratio,[0,1,99,100]),'error',np.sqrt(np.mean((delta-rec)**2))*750)
    q=np.zeros((8,len(r0)+len(P),3))
    q[:,:len(r0)]=shape[:,inv]
    names=['Velvet_%d'%i for i in range(8)]
    raw=bytearray((APP/'lid.glb').read_bytes())
    ac=g['accessors'][bow['attributes']['POSITION']]
    start=28+int.from_bytes(raw[12:16],'little')+g['bufferViews'][ac['bufferView']].get('byteOffset',0)+ac.get('byteOffset',0)
    val=np.frombuffer(raw,'<f4',count=len(r0)*3,offset=start).reshape(-1,3)
    val[:,1]+=bias[inv]
    ac['min']=val.min(0).tolist();ac['max']=val.max(0).tolist()
    import struct
    j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
    blob=raw[20+int.from_bytes(raw[12:16],'little'):]
    fixed=AL/'rest_lid.glb'
    fixed.write_bytes(struct.pack('<4sIII4s',b'glTF',2,20+len(j)+len(blob),len(j),b'JSON')+j+blob)
    glb_shapes(fixed,ASSET/'lid.glb',q,names)
    glb_shapes(fixed,AL/'RibbonDemo.glb',q,names,w)
    np.savez(AL/'bow.npz',keys=q,weights=w,rest=u,pin=knots,delta=rec,drift=disp,ratio=ratio,structural=structural)
if __name__=='__main__':solve()
