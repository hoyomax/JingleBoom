"""Matched GPU-only pass timings at 1440p. Excludes upload, decoding, model draws and readback."""
from render import *
def bench(s,full=False):
    film=Film(s,1440)
    c=film.c
    W,H=(2560,1800) if full else (1920,1360)
    # One pre-decoded real image resident in GL, no video engine work in timed region.
    v=baked/('HQ' if full else '')/(codes[s]+'_layers.mp4')
    raw=sp.check_output([ff,'-v','error','-ss','2.6','-i',str(v),'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
    color=c.texture((W,H),3,raw);color.repeat_x=color.repeat_y=False
    # Only time the 1920x1360 variant in this test.
    assert not full
    pg,va=plotter(film,UNPACK)
    def playback():
        color.use(0)
        for n,dest in enumerate([film.bake,film.front]):
            dest.use();pg['front'].value=n;va.render(vertices=3)
    def live(t):
        film.behind(t)
        film.overlay(t)
    def measure(fn):
        q=c.query(time=True)
        with q:fn()
        return q.elapsed/1e6
    data={}
    for tag,frame in [('flight',156),('contact',219)]:
        t=float(clock(frame/60))
        film.scene.H=costume(t,s)
        # Interleave to limit power-state sensitivity. Throw away shader warmup.
        p=[];b=[]
        for k in range(48):
            p.append(measure(lambda:live(t)))
            b.append(measure(playback))
        data[tag]=dict(pc_ms=round(float(np.median(p[8:])),4),
                       unpack_ms=round(float(np.median(b[8:])),4))
    print(codes[s],data,flush=True)
    c.release()
    return data
if __name__=='__main__':
    r={k:bench(i) for i,k in enumerate(codes)}
    (OUT/'desktop_gpu.json').write_text(json.dumps(r,indent=2))
