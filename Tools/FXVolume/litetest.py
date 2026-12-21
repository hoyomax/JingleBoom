"""Separate the GPU cost of submitted effects from the offline preview renderer."""
from featherweight import *
from statistics import median
from check import read_file
import csv

def probe(s,t,ice):
    s.draw(t)
    eye,vp=cine(t) if ice else main_cam(t)
    c=s.c
    s.lite.prepare(t,eye)
    report={'item':'clock' if ice else 'tree','time':t}
    ref=lambda:s.shop.replay(eye,vp)
    lite=lambda:s.lite.execute(vp)
    s.ms.use();c.enable_only(gl.DEPTH_TEST)
    for label,fn in [('full',ref),('lite',lite)]:
        elapsed=[]
        for j in range(32):
            s.ms.clear()
            q=c.query(time=True,primitives=True)
            with q:fn()
            if j>=6:elapsed.append(q.elapsed/1e6)
            assert 0<q.elapsed<1000000000
        if label=='lite':assert s.lite.prims==q.primitives
        report[label+'_tri']=q.primitives
        report[label+'_gpu_ms_p50']=round(median(elapsed),5)
        report[label+'_gpu_ms_p95']=round(float(np.percentile(elapsed,95)),5)
    report['lite_draws']=len(s.lite.commands)+int(s.lite.vertex_count>0)
    assert c.error=='GL_NO_ERROR'
    return report

def make():
    bench=[]
    marks=[]
    im=Image.new('RGB',(1440,3*405))
    stereo=Image.new('RGB',(1440,2*405))
    for ice in (0,1):
        scene=make_scene(ice)
        tests=([2.04,2.294,2.52,2.886,3.125],[.095,.225,.387,.514,.92])[ice]
        for t in tests:
            row=probe(scene,t,ice);bench.append(row);print(row,flush=True)
        marks0=([2.294,3.125],[.387])[ice]
        for j,t in enumerate(marks0):
            y=405*(2*ice+j)
            for x,img in enumerate([scene.still(t),rgb_frame(scene,action(scene,t,ice))]):
                im.paste(img.resize((720,405),Image.Resampling.LANCZOS),(x*720,y))
            if j==0:
                for k,ipd in enumerate([-.032,.032]):
                    frame=rgb_frame(scene,action(scene,t,ice,ipd))
                    stereo.paste(frame.resize((720,405),Image.Resampling.LANCZOS),(k*720,405*ice))
        if ice: im.save(LD/'compare.jpg',quality=96,subsampling=0);stereo.save(LD/'stereo.jpg',quality=96)
        name='clock' if ice else 'tree'
        with writer(LD/(name+'-split.mp4'),(2560,720)) as ab, writer(LD/(name+'-lite.mp4'),scene.size) as solo:
            for j in range(126):
                sec=j/RATE+(.99 if ice else 1.51)
                t=sim_time(sec) if ice else clock(sec,1)
                full=rgb_frame(scene,scene.draw(t))
                low=action(scene,t,ice)
                solo(low)
                marks.append((name,j,round(t,5),scene.lite.prims))
                dim=Image.new('RGB',(2560,720))
                dim.paste(full.resize((1280,720),Image.Resampling.BILINEAR),(0,0))
                dim.paste(rgb_frame(scene,low).resize((1280,720),Image.Resampling.BILINEAR),(1280,0))
                ab(dim.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes())
                assert scene.c.error=='GL_NO_ERROR'
        scene.c.release()
    with (LD/'timing.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=bench[0]);w.writeheader();w.writerows(bench)
    with (LD/'counts.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['effect','frame','time','triangles']);w.writerows(marks)
    # Keep the comparison silent and at half playback speed so the arcs can be inspected.
    sp.run([ff,'-y','-v','error','-i',str(LD/'tree-split.mp4'),'-i',str(LD/'clock-split.mp4'),
         '-filter_complex','[0:v][1:v]concat=n=2:v=1:a=0,setpts=2*PTS[v]','-map','[v]','-r','30',
         '-c:v','h264_nvenc','-preset','p5','-rc','constqp','-qp','14','-movflags','faststart',str(LD/'comparison.mp4')],check=True)
    for p in LD.glob('*.mp4'):
        sp.run([ff,'-nostdin','-v','error','-xerror','-i',str(p),'-f','null','-'],check=True)
    print('PASS',max(v[-1] for v in marks))
if __name__=='__main__':make()
