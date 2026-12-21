"""Re-render and compare all 48 hero stills directly to the full-size RGB sources."""
from produce import *
import hashlib
def verify():
    (OUT/'review').mkdir(exist_ok=True)
    results=[]
    for n in range(1,13):
        scene=Stage(1080,4,n)
        i=min(range(120,190),key=lambda f:abs(clock(f/RATE,n)-2.293))
        for f,phase in [(48,'charge'),(i,'flight'),(222,'burst'),(327,'wish')]:
            name=f'{n:02}-{phase}.png'
            im=scene.still(clock(f/RATE,n))
            ref=Image.open(OUT/'frames'/name)
            same=im.tobytes()==ref.tobytes()
            delta=np.abs(np.asarray(im,dtype=np.int16)-np.asarray(ref,dtype=np.int16))
            results.append(dict(name=name,movie_frame=f,bitwise=same,delta_mean=float(delta.mean()),delta_peak=int(delta.max()),source_sha256=hashlib.sha256(ref.tobytes()).hexdigest()))
            assert delta.mean()<.003 and (delta>3).sum()<100,(name,delta.mean(),delta.max())
        assert scene.c.error=='GL_NO_ERROR'
        scene.c.release()
        print(n,'matched',flush=True)
    (OUT/'review'/'originals.json').write_text(json.dumps(results,indent=2),encoding='utf8')
if __name__=='__main__':verify()
