"""Thin red velvet insert with a rolled edge bonded to the inside wall."""
from pile import *
def generate(y):
    step=34
    pts=[];faces=[]
    for j,(r,h,nr,nh) in enumerate([(0,0,0,1),(.419,0,0,1),(.419,-.012,0,-1),(0,-.012,0,-1)]):
        for k in range(step):
            c,s=np.cos(k*2*np.pi/step),np.sin(k*2*np.pi/step)
            pts.append([r*c,y+h,r*s,nr*c,nh,nr*s,.5+r*c*.8,.5+r*s*.8])
            if j:
                a=(j-1)*step+k;b=(j-1)*step+(k+1)%step
                if j!=1:faces.extend([a,b,a+step])
                if j!=3:faces.extend([b,b+step,a+step])
    p=np.array(pts,'<f4')
    p[:,3:6]/=np.linalg.norm(p[:,3:6],axis=1,keepdims=True)
    idx=np.array(faces,'<u2')
    blocks=[p[:,:3],p[:,3:6],p[:,6:8],idx]
    views=[];ac=[];data=b''
    for i,a in enumerate(blocks):
        views.append(dict(buffer=0,byteOffset=len(data),byteLength=a.nbytes,target=34963 if i==3 else 34962))
        data+=a.tobytes()
        ac.append(dict(bufferView=i,count=len(a),type=['VEC3','VEC3','VEC2','SCALAR'][i],componentType=5123 if i==3 else 5126))
    ac[0].update(min=p[:,:3].min(0).tolist(),max=p[:,:3].max(0).tolist())
    mat=dict(name='Velvet_support',doubleSided=True,pbrMetallicRoughness=dict(baseColorFactor=[.129,.004,.006,1],metallicFactor=0,roughnessFactor=.82))
    prim=dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),indices=3,material=0)
    g=dict(asset={'version':'2.0'},scene=0,scenes=[dict(nodes=[0])],nodes=[dict(name='GiftVelvetTray',mesh=0)],meshes=[dict(primitives=[prim])],materials=[mat],buffers=[dict(byteLength=len(data))],accessors=ac,bufferViews=views)
    j=json.dumps(g,separators=(',',':')).encode()
    j+=b' '*(-len(j)%4)
    path=OUT/'smalltray.glb'
    path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(j)+len(data),len(j),b'JSON')+j+struct.pack('<I4s',len(data),b'BIN\x00')+data)
    return path

