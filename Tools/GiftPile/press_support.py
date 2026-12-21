from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from art_seat import *
p=json.loads((APP/'pile.json').read_text())
d=np.load(OUT/'pile1113.npz')
row=d['frames'][-1]
tray=.164+d['trayY'][-1]
P=[V[i]*r[7:]@rot(r[3:7]).T+r[:3] for i,r in enumerate(row)]
T=[tree(a,ff[i]) for i,a in enumerate(P)]
T.append(shell)
S=[]
for i,a in enumerate(P):
    h=a[:,1].min()-tray
    parent='tray'
    for j in range(1,201):
        t=.00005*j
        if h<=t:break
        ob=tree(a-[0,t,0],ff[i])
        hits=[k for k,b in enumerate(T) if k!=i and ob.overlap(b)]
        if hits:
            h=t
            parent=['rim' if m==18 else m for m in hits];break
    S.append([i,parent,round(float(h*1000),4)])
print(S)
(OUT/'press_supports.json').write_text(json.dumps(S))

