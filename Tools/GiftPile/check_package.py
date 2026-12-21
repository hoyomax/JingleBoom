import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from elastic_solve import *
def audit(label='solved'):
    d=np.load(AL/(label+'.npz'))
    source=APP if label=='fallback' else ASSET
    lidpos,lidf=mesh(source/'lid.glb')
    if label=='fallback':
        bow0=np.zeros_like(bow)
    else:
        g,r,_=read_glb(source/'lid.glb')
        bow0=np.concatenate([np.stack([r(key['POSITION']) for key in part['targets']]) for part in g['meshes'][0]['primitives']],axis=1)
        for i in range(18):
            g,r,_=read_glb(source/f'mini/{i}.glb')
            M[i]=np.concatenate([np.stack([r(key['POSITION']) for key in part['targets']]) for part in g['meshes'][0]['primitives']],axis=1)
    T,W,Y=d['frames'].round(8).astype('f'),d['weights'].round(7).astype('f'),d['trayY'].round(8).astype('f')
    bad=[];floor=[];dist=[];h=[];size=[]
    for n in range(286):
        j=n/3
        row=mix(T,j);w=mix(W,j)
        row[:,3:7]/=np.linalg.norm(row[:,3:7],axis=1)[:,None]
        x,R,b,C=lid_pose(j)
        shape=lidpos+np.einsum("a,aij->ij",mix(wb.round(7),j),bow0)
        lp=(shape@R.T*.75+x-b)@C
        lid=tree(lp,lidF)
        p,H=contact(row,w,lp,lid)
        for i,m,k in H:bad.append([n,i,m,len(k)])
        floor.append(round(float(min(v[:,1].min() for v in p)-mix(Y,j)-.164)*1000,4))
        h.append(round(float(max(v[:,1].max() for v in p)),5))
        if 15<=j<=20:
            nearest=.3
            for i in [0,1,4]:
                for pt in p[i][np.argsort(-p[i][:,1])[:180]]:
                    a=lid.ray_cast(pt,[0,1,0],nearest)[3]
                    if a is not None:nearest=min(nearest,a)
            dist.append(round(nearest*1000,2))
    report=dict(collisions=bad,floor=floor,lid=dist,height=h)
    (AL/(label+'_report.json')).write_text(json.dumps(report))
    print('crossings',len(bad),bad[:28],flush=True)
    print('min tray clearance mm',min(floor),'lid gap mm',dist,'top',h[45::3],flush=True)
if __name__=='__main__':
    audit('fallback')
    audit('export')
