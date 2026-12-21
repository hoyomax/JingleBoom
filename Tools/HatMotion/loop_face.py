"""Regression test and identical-camera cheek comparison for the candy character."""
from loop_review import *
from loop_pieces import arm_regions,sha
FACE=WORK/'face'
FILES=[FACE/'before_hat_5.glb',PATCH/'hat_5.glb']

def audit_face():
    results=[]
    for file in FILES:
        m=Hat(5,file)
        g,read,_=read_glb(file)
        ids=islands(m)[2]
        p=m.pos[ids]*1000.
        l,r=arm_regions(m,ids)
        face=(p[:,1]>=160)&~(l|r)
        prim=g['meshes'][0]['primitives'][0]
        ds=np.array([read(t['POSITION'])[ids] for t in prim['targets'][3:12]])
        dn=np.array([read(t['NORMAL'])[ids] for t in prim['targets'][3:12]])
        sm=g['animations'][0]['samplers'][0]
        values=read(sm['output']).reshape(-1,16)[:,3:12]
        d=(values@ds.reshape(9,-1)).reshape(len(values),len(ids),3)*1000.
        err=np.linalg.norm(d[:,face],axis=2)
        fmax=int(np.argmax(err.max(1)))
        results.append(dict(sha256=sha(file),face_vertices=int(face.sum()),morph_displacement_max_mm=float(err.max()),
                    affected_vertices=int(np.sum(err.max(0)>1e-5)),worst_frame=fmax,
                    delta_normal_max=float(abs(dn[:,face]).max()),left_y_mm=float(np.ptp(d[:,l,1].mean(1))),
                    right_y_mm=float(np.ptp(d[:,r,1].mean(1)))))
    a,b=results
    assert b['affected_vertices']==0 and b['delta_normal_max']==0 and min(b['left_y_mm'],b['right_y_mm'])>13
    assert a['affected_vertices']>0 and a['worst_frame']==80
    print(results,flush=True)
    atomic(FACE/'check.json',json.dumps(dict(before=a,after=b),indent=2).encode())
    
def compare(stills):
    init()
    studio=Studio()
    record.lining=lambda i:None
    _,sk=skin_for(5,'still')
    identity=np.broadcast_to(np.eye(4),(N,4,4))
    suits=[]
    h=load_trace()[4]
    for file in FILES:
        m=Hat(5,file)
        suit=Costume(studio,m,sk,identity,identity)
        suits.append(suit)
        studio.prepare(5,suit,m)
    at=np.array([.097,.170,-.007])
    eye,vp=shot(at,[.032,.008,.344],8.25)
    write(studio.main['vp'],vp)
    studio.main['eye'].value=tuple(eye)
    def caption(ix):
        art=Image.new('RGBA',(W,H))
        d=ImageDraw.Draw(art)
        d.rounded_rectangle([W//4+30,37,W//4+184,105],22,fill='#092840db')
        d.text((W//4+107,69),['修正前','修正后'][ix],font=font(32),anchor='mm',fill=['#ffc8bf','#b8f8e1'][ix])
        return art
    overlay_pair=[caption(0),caption(1)]
    def empty():return Image.new('RGBA',(W,H))
    if not stills:enc=movie(FACE/'comparison.mp4')
    try:
        for f in ([80] if stills else range(120)):
            j=f*3
            views=[]
            for ix,suit in enumerate(suits):
                buf,_=studio.composite(5,j,h,suit.frame(j),eye,vp,empty,'face')
                frame=Image.frombytes('RGB',(W,H),buf).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                frame.paste(overlay_pair[ix],(0,0),overlay_pair[ix])
                views.append(frame.crop((W//4,0,3*W//4,H)))
            out=Image.new('RGB',(W,H))
            for ix,view in enumerate(views):out.paste(view,(ix*W//2,0))
            ImageDraw.Draw(out).line((W//2,0,W//2,H),fill='#142d42',width=4)
            if f==4:
                out.save(FACE/'open.jpg',quality=97,subsampling=0)
                out.resize((1000,562),Image.Resampling.LANCZOS).save(FACE/'open_preview.jpg',quality=95)
            if f==80:
                out.save(FACE/'frame80.jpg',quality=97,subsampling=0)
                out.resize((1000,562),Image.Resampling.LANCZOS).save(FACE/'proof.jpg',quality=95)
            if not stills:enc.stdin.write(out.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes())
    finally:
        for suit in suits:suit.close()
        if not stills:
            enc.stdin.close()
            assert enc.wait()==0
    if not stills:fx.verify(FACE/'comparison.mp4',120)
if __name__=='__main__':
    audit_face()
    compare('--still' in sys.argv)

