from pathlib import Path
s=Path("Tools/Opening/contacts.py").read_text()
exec(s.split('def calculate')[0])
P=np.fromfile(out/'dense.bin','>f4').reshape(720,21,10).astype(float)
def vertices(t,i):
    p=P[t,2+i]
    return meshes[i+2][0]*p[7:]@rot(p[3:7]).T+p[:3]
def build(x,i):return BVHTree.FromPolygons(x.tolist(),meshes[i+2][1],all_triangles=True)
def smooth(t):
    s=max(0,min(1,t));return s*s*(3-2*s)
def strength(j):
    t=j/30
    return smooth(t/.055)*(1-smooth((t-.135)/.18))
def pre(t):
    j=(t-125)/3;k=int(j);u=j-k
    w=strength(k)*(1-u)+strength(k+1)*u
    verts=vertices(t,1)
    others=[]
    for i in range(18):
        if i==1:continue
        v=vertices(t,i)
        if np.any(v.min(0)>verts.max(0)+.035) or np.any(v.max(0)<verts.min(0)-.035):continue
        others.append(build(v,i))
    return verts,w,others
cache=[pre(t) for t in range(126,153)]
start=np.array([-.006,.010,.006])
def valid(d):
    for x,w,others in cache:
        a=build(x+w*(d-start),1)
        if any(a.overlap(b) for b in others):return False
    return True
choices=np.array(np.meshgrid(np.arange(-20,2,2),np.arange(-4,23,2),np.arange(-6,21,2))).reshape(3,-1).T*.001
for d in choices[np.argsort(np.linalg.norm(choices-[-.006,.009,.005],axis=1))]:
    if valid(d):
        print("OK",d,flush=True);break
else: print("no solution")
