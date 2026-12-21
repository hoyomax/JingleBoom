from pile import *
from contact import intersects
d=np.load(OUT/'pile112.npz')
f=d['frames']
y=float(d['shelf'])
# One grazing pair, the soft 07 beret against the 05 candy at first impact.
# Preserve contact at the support plane while allowing a further 0.7% strain.
f[17,6,7:]*=.993
f[17,6,1]=y+(f[17,6,1]-y)*.993
s=f[-1]
p=[v*q[7:]@rot(q[3:7]).T+q[:3] for v,q in zip(V,s)]
support=[]
for i in range(18):
    h=p[i][:,1].min()-y
    parent=-1
    if h>.00015:
        for j in range(18):
            if s[j,1]>=s[i,1]:continue
            if (p[i].max(0)<p[j].min(0)).any() or (p[i].min(0)-[0,.007,0]>p[j].max(0)).any():continue
            def hit(t):return intersects(np.vstack([p[i]-[0,t,0],p[j]]),F[i],F[j]+len(p[i]))
            for t in [.00016,.0004,.001,.003,.006]:
                if not hit(t):continue
                if t<h:parent=j;h=t
                break
    support.append([i,parent,round(float(h)*1000,4)])
print('contact bounds',support)
(OUT/'supports.json').write_text(json.dumps(support))
np.savez(OUT/'pile212.npz',frames=f,shelf=y)

