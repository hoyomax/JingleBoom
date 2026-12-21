"""Correct contact against actual triangles after merging the rigid groups."""
from trajectory import *
import shutil
from PIL import Image

def blend(a,b,u):
    b=b.copy()
    if np.dot(a[3:],b[3:])<0:b[3:]*=-1
    v=(1-u)*a+u*b
    v[3:]/=np.linalg.norm(v[3:])
    return v

def build():
    b,fb=read_mesh('body')
    l,fl=read_mesh('lid')
    B=raw('body')
    L=raw('lid')
    upright=np.array([0.,0,0,0,0,0,1])
    # The lid seats at first triangle contact rather than the source's tilted
    # intersection. Keep the true yaw of the basket and lock both until impact.
    seat=upright.copy()
    lo,hi=RIM,RIM+.35
    for _ in range(17):
        seat[1]=(lo+hi)*.5
        if joint_test(upright,seat,b,l,fb,fl):lo=seat[1]
        else:hi=seat[1]
    seat[1]=hi+.0015
    L[:18,3:]=B[:18,3:]
    L[:18,:3]=B[:18,:3]+rot(B[:18,3:])@seat[:3]
    # Raise the separation arc to clear the rebounding rim on frames 20-22.
    L[18:27,1]+=[.034,.065,.102,.129,.134,.121,.090,.047,.013]
    # Replace the discontinuous transition from second bounce to settling with
    # a short, continuous rotation. Preserve spin direction and final orientation.
    for j in range(39,44):
        L[j,3:]=blend(L[38],L[44],(j-38)/6)[3:]
    # Interpolate out the last sub-millimetre chatter before the final frame.
    last=L[-1].copy()
    last[[3,5]]=0.
    last[3:]/=np.linalg.norm(last[3:])
    for j in range(75,96):
        v=(j-75)/20
        w=v*v*(3.-2.*v)
        L[j]=blend(L[j],last,w)
        B[j]=blend(B[j],upright,w)
    B[95]=upright
    B[17,1]=0.
    B[33:,1]-=gaps(b,B)[33:]
    B[95]=upright
    # Replace disk/radius ground approximations by actual transformed mesh support.
    old=gaps(l,L)
    L[31:34,1]-=np.array([.10,.55,1.])*old[33]
    L[34:40,1]-=np.linspace(.060,.008,6)
    L[40:,1]-=gaps(l,L)[40:]
    L[39,1]=max(L[39,1],-gaps(l,L)[39]+L[39,1]+.045)
    # The edge follows an arc between 30 Hz samples. A third small rebound
    # keeps that arc above the floor without changing either contact frame.
    L[41,1]+=.064
    L[43,1]+=.0125
    for poses,v in ((L,l),(B,b)):
        poses[:,1]+=np.maximum(0,-gaps(v,poses))
    B[-1]=upright
    # Conservatively clear the narrowest point on the red mouth for contents.
    inner=np.linalg.norm(b[b[:,1]>.55][:,[0,2]],axis=1).min()
    inside=float(np.floor(2*(inner-.012)*100)/100)
    assert .85<=inside<=.97
    data=dict(fps=30,impact=17,settled=95,rim=round(RIM,6),inside=inside,
              body=B.round(9).tolist(),lid=L.round(9).tolist())
    (DIR/'drop.json').write_text(json.dumps(data,separators=(',',':')),encoding='utf8')
    return data

def check(data,substeps=4):
    b,fb=read_mesh('body')
    l,fl=read_mesh('lid')
    B,L=[np.array(data[k]) for k in ('body','lid')]
    assert B.shape==L.shape==(96,7) and np.array_equal(B[-1],[0,0,0,0,0,0,1])
    assert np.isfinite([B,L]).all()
    assert abs(np.linalg.norm(np.stack([B,L])[:,:,3:],axis=-1)-1).max()<2e-6
    def sample(a):
        return np.array([blend(a[i],a[i+1],j/substeps) for i in range(95) for j in range(substeps)]+[a[-1]])
    sb,sl=sample(B),sample(L)
    hit=[]
    for j in range(len(sl)):
        if joint_test(sb[j],sl[j],b,l,fb,fl):hit.append(j/substeps)
    # Horizontal distance to the vertical line through the player, with no
    # assumption about the player's height. AABB gives a conservative lower bound.
    def player_clearance(v,motion):
        q=v@rot(motion[:,3:]).transpose(0,2,1)+motion[:,None,:3]
        p=q[:,:,[0,2]]-[0,1.45]
        return float(np.linalg.norm(np.maximum(0,np.maximum(p.min(1),-p.max(1))),axis=1).min())
    def step(a):return float(np.rad2deg(2*np.arccos(np.clip((a[1:,3:]*a[:-1,3:]).sum(1),-1,1))).max())
    report=dict(body_tris=len(fb),lid_tris=len(fl),total_tris=len(fb)+len(fl),
           diameter=float(np.ptp(BASKET[:,:2],axis=0).max()*S),rim_m=data['rim'],inside_m=data['inside'],
           body_origin='bottom center',lid_origin='source lid pivot',fps=30,impact=17,settled=95,samples=len(sl),
           intersections=hit,ground_min_m=dict(body=float(gaps(b,B).min()),lid=float(gaps(l,L).min())),
           between_key_ground_min_m=dict(body=float(gaps(b,sb).min()),lid=float(gaps(l,sl).min())),
           contact_m=[float(gaps(b,B)[17]),float(gaps(l,L)[33]),float(gaps(l,L)[40])],
           lid_player_horizontal_clearance_m=player_clearance(l,sl),lid_final_position=L[-1,:3].tolist(),
           peak_deg_per_frame=[step(B),step(L)],input_sha=G['sha'],autoexec=G['autoexec'])
    print(report,flush=True)
    assert not hit and report['total_tris']==9857 and report['lid_player_horizontal_clearance_m']>.45
    assert min(report['between_key_ground_min_m'].values())>-.00001
    assert min(report['ground_min_m'].values())>-.00001 and np.abs(report['contact_m']).max()<.0001
    for label in ('body','lid'):
        f=DIR/(label+'.glb')
        g,read,_=read_glb(f)
        assert len(g['meshes'])==len(g['nodes'])==1 and not ('skins' in g or 'animations' in g)
        for p in g['meshes'][0]['primitives']:
            a=p['attributes']
            assert np.allclose(np.linalg.norm(read(a['NORMAL']),axis=1),1.,atol=.00001)
            assert read(p['indices']).max()<len(read(a['POSITION']))
        x=f.read_bytes()
        start=28+int.from_bytes(x[12:16],'little')
        for im in g['images']:
            view=g['bufferViews'][im['bufferView']]
            at=start+view['byteOffset']
            with Image.open(io.BytesIO(x[at:at+view['byteLength']])) as pic:
                pic.load()
                assert pic.size==(1024,1024)
    return report

def main():
    build()
    data=json.loads((DIR/'drop.json').read_text())
    report=check(data)
    names=['body.glb','lid.glb','drop.json']
    APP.mkdir(exist_ok=True,parents=True)
    for name in names:
        shutil.copyfile(DIR/name,APP/name)
        assert sha(DIR/name)==sha(APP/name)
    report.update(ready=True,files={name:sha(APP/name) for name in names},notes=[
      '30Hz absolute rigid transforms in the final basket base frame, local +Y up and +Z toward the player.',
      'Whole rigid basket including belt and bells. Whole rigid lid including the bow. Their individual source deformations are fixed at rest.',
      'Use the narrow opening diameter for contents. Diameter 1.60 m excludes projecting ornaments. Separate placement trajectory belongs to 01.',
      'Inspected offline only. No APK or headset test.'])
    (DIR/'ready.json').write_text(json.dumps(report,indent=2),encoding='utf8')
if __name__=='__main__':main()

