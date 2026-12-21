from audit import *
file=next((ROOT/'atelier_v7').glob('03*/*.glb'));m,b=parse(file);t=m['meshes'][0]['primitives'][0];idx=array(m,b,t['indices']).reshape(-1,3)
P=array(m,b,t['attributes']['POSITION'])[:,[0,2,1]]*[1000,-1000,1000]
N=array(m,b,t['attributes']['NORMAL'])[:,[0,2,1]]*[1,-1,1]
T=array(m,b,t['attributes']['TEXCOORD_0'])
a=np.deg2rad(139);r=np.array([np.cos(a),np.sin(a),0]);f=np.array([np.sin(a),-np.cos(a),.11]);f/=np.linalg.norm(f);u=np.cross(f,r)
allp=np.vstack([array(m,b,t['attributes']['POSITION'])[:,[0,2,1]]*[1000,-1000,1000] for t in m['meshes'][0]['primitives']])
C=(allp.max(0)+allp.min(0))/2
S=(P-C)@np.array([r,u,f]).T;S[:,:2]=416+S[:,:2]/(max(np.ptp(allp,axis=0))*1.175)*[832,-832];print(C)
for x,y in [(355,610),(363,562),(497,478),(365,502)]:
 tv=S[idx][:,:,:2];A=np.concatenate((tv,np.ones((len(tv),3,1))),axis=2);w=np.einsum('i,kij->kj',[x,y,1],np.linalg.pinv(A))
 ix=np.argmax(np.where(w.min(1)>0,(S[idx,2]*w).sum(1),-1e8));tri=idx[ix]
 print(x,y,'point',(w[ix]@P[tri]).round(2),'xyz',P[tri].round(1).tolist(),'no',N[tri].round(1).tolist(),'uv',T[tri].round(3).tolist())
