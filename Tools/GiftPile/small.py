"""Release compressed hats off a short-travel spring pad. 1.20 m basket only."""
from compact import *
def ramp(z):
    t=np.clip(z,0,1)
    return t*t*(3-2*t)
def ballistic(start,v,gravity=9.81):
    u=(np.arange(96)-start)/30
    return np.maximum(0,v*u-.5*gravity*u*u)
def run(seed):
    T,s,soft,mass=motion(seed)
    R=rot(T[:,:,3:])
    level=T[:,:,1]
    j=np.arange(96)
    release=.42*ramp((j-18)/6)+.58*ramp((j-28)/8)
    rate=(1-release[:,None])*(.18+.17*soft)+release[:,None]*(.086+.046*soft)
    rate+=soft*(.078*np.exp(-((j-17)/1.4)**2)+.05*np.exp(-((j-26)/1.7)**2)+.034*np.exp(-((j-44)/1.6)**2))[:,None]
    rate+=np.clip(1-level,0,1)*soft*.028
    align=R[:,:,1,:]**2
    strain=rate[:,:,None]*(.38+.68*align)
    scales=(1.-strain)*s[None,:,None]
    raw=np.concatenate([T,scales],axis=2)
    maps=Maps(560)
    # Directed supports are determined by the original ordered convex hulls.
    # Build per-frame triangle height constraints, including the lowest visible tip.
    target=np.zeros((96,18))
    parents=np.zeros((96,18),int)
    for t,row in enumerate(raw):
        depth=np.zeros((maps.n,maps.n),'f')
        own=np.full(depth.shape,-1,'i')
        for i in np.argsort(level[t]):
            p,a,b,low,high=maps.surface(i,row[i])
            region=np.s_[a[0]:b[0],a[1]:b[1]]
            field=depth[region]
            owners=own[region]
            H=field+p[:,:,1]
            w=np.unravel_index(H.argmax(),H.shape)
            dh=max(float(H[w]),-low)
            parents[t,i]=owners[w]
            target[t,i]=row[i,1]+dh
            highmap=p[:,:,0]+dh
            owners[highmap>field]=i
            np.maximum(field,highmap,out=field)
    # Retain mass-dependent rebound, including a delayed throw on the second
    # jolt. The lower stack is loaded first, then the upper pieces separate.
    rel=np.clip((level[18]-.10)/.7,.03,1)
    kicks=np.zeros((96,18))
    for i,h in enumerate(rel):
        u=.58+.51*h+.20*np.sin(i*3.8)
        kicks[:,i]=ballistic(17.5+i%3*.34,u)*h
        kicks[:,i]+=ballistic(28.+1.72*(i%4)/3,1.1+.81*h+.25*np.cos(i*2.4))*h
        kicks[:,i]+=ballistic(40+i%4,.52+.31*h)*h
    # No early lateral collapse of the compressed stack.
    for _ in range(2):
        target[1:-1]=target[1:-1]*.5+(target[:-2]+target[2:])*.25
    tray=.040*ramp((j-26)/9)+.017*np.exp(-((j-35)/3.1)**2)-.009*np.exp(-((j-41)/2.8)**2)
    tray+=.013*np.exp(-((j-21)/2.1)**2)
    shelf=.164
    raw[:,:,1]=target+shelf+tray[:,None]+kicks
    tops=np.stack([(v*raw[:,i,None,7:]*R[:,i,None,1,:]).sum(-1).max(1)+raw[:,i,1] for i,v in enumerate(V)],axis=1)
    print(seed,'top',np.max(tops,axis=1).round(3)[:55],np.max(tops[-1]))
    print('delta peak',np.round(np.max(abs(np.diff(target,axis=0)),axis=0),3))
    print('parents',parents[-1],target[-1].round(3))
    np.savez(OUT/f'pile{seed+100}.npz',frames=raw,shelf=shelf,trayY=tray,parents=parents,target=target,kicks=kicks)
if __name__=='__main__':
    for a in sys.argv[1:]:run(int(a))

