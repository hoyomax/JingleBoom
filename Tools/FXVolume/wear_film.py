from wear_motion import *
from goldfilm import master
from produce import clock,writer,log
import csv
LEN=636
def sound(n):
    p=GD/f'{n:02}.wav'
    if not p.is_file():p=master(n)
    with pcm.open(str(p),'rb') as w:
        x=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').reshape(-1,2)/32768.
    hz=48000
    out=np.zeros((LEN*hz//60,2));out[:len(x)]=x
    seed=np.random.default_rng(2334+n)
    def note(at,key,d,r,pan=0):
        b=round(at*hz)
        u=np.arange(min(len(out)-b,round(d*6*hz)))/hz
        w=2*pi*(440.*2.**((key-69.)/12.))*u
        tone=(np.sin(w)+.29*np.sin(2.01*w)+.12*np.sin(4.28*w))*np.exp(-u/d)
        out[b:b+len(u)]+=r*col(tone*(1.-np.exp(-u*255.)))*np.sqrt([1.-pan,1.+pan])
    pitch=[60,67,58,62,64,59,65,61,57,63,60,55][n-1]
    for i,key in enumerate([0,7,12,16,19,12,7,12,16,12,19,24]):
        at=7.72+.187*i
        note(at,pitch+key,.24,.074,.35*sin(4*at))
        if i%4==0:note(at,pitch-12,.32,.117)
    for at,pan in [(8.22,.42),(8.91,-.42),(9.92,.02)]:
        note(at,pitch-10,.093,.041,pan)
        for j in range(3 if n not in [1,7,12] else 10):
            note(at+seed.random()*.15,pitch+seed.choice([24,31,36,40]),.08,.02,pan)
    out*=np.clip((len(out)-np.arange(len(out)))[:,None]/(hz*.36),0,1)
    path=LIVE/f'{n:02}.wav'
    with pcm.open(str(path),'wb') as w:
        w.setparams((2,2,hz,0,'NONE','not compressed'))
        w.writeframes((np.clip(out,-.999,.999)*32767).astype('<i2').tobytes())
    return path
def shoot(n):
    log(n,'start')
    sc=Complete(1080,4,n)
    table=[]
    try:
        with writer(LIVE/f'{n:02}.mp4',sc.size,audio=sound(n)) as push:
            h=sc.hat
            rest=h.hat.pos
            for i in range(LEN):
                t=clock(i/60,n)
                data=sc.draw(t)
                push(data)
                if i in [44,156,217,315,472,503,537,590]:
                    im=Image.frombytes('RGB',sc.size,data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                    im.resize((960,540),Image.Resampling.LANCZOS).save(LIVE/f'{n:02}-{i}.jpg',quality=95,subsampling=0)
                    log(n,i)
                if i%6==0:
                    p=np.vstack([part.data[:,:3] for part,sl in h.parts])
                    local=points(np.linalg.inv(sample(h.skin,t)[0]),p)
                    disp=np.linalg.norm(local-rest,axis=1)*1000.
                    mat0=camera(t)[1]@h.H
                    c=local_to_world(mat0,p)
                    ndc=c/(p@mat0[3,:3]+mat0[3,3])[:,None]
                    table.append([i,round(t,4),round(float(disp.max()),2),round(float(np.max(abs(ndc[:,:2]))),4)])
                    assert sc.c.error=='GL_NO_ERROR'
        with (LIVE/f'{n:02}-movement.csv').open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['frame','motion_seconds','peak_vertex_relative_to_root_mm','max_abs_ndc']);w.writerows(table)
        log(n,'OK',max(x[2] for x in table[76:]),max(x[3] for x in table[76:]))
    finally:sc.c.release()
if __name__=='__main__':
    for n in [int(x) for x in sys.argv[1:]] or range(1,13):shoot(n)
