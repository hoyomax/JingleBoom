"""Full-stream comparisons and static inspection of the visible snow/hat joint."""
from render import *
def compare_file(name):
    test=sp.run([ff,'-hide_banner','-i',str(OUT/'preview.mp4'),'-i',str(OUT/name),
        '-filter_complex_threads','6','-filter_complex',
        '[0:v]split[a][b];[1:v]split[c][d];[a][c]ssim[s];[b][d]psnr[p]',
        '-map','[s]','-map','[p]','-an','-f','null','-'],capture_output=True,check=True,text=True)
    lines=[a for a in test.stderr.splitlines() if 'All:' in a or 'average:' in a]
    print(name,lines,flush=True)
    return lines
def joint():
    # Grab actual decoded poses, keep an unscaled crop around the joint.
    times=[0.08,.43,.96,1.43,1.66,1.84,2.09,2.6,3.24,3.65,4.08,5.40]
    tile=Image.new('RGB',(1680,3*226),'#0b131a')
    for i,x in enumerate(times):
        t=clock(x)
        pos=project(camera(t)[1],points(costume(t,1),[0,.178,0]))
        cx,cy=np.rint(pos*[2560,1440]).astype(int)
        data=sp.check_output([ff,'-v','error','-ss',str(x+8.2),'-i',str(OUT/'preview.mp4'),'-frames:v','1',
            '-vf',f'crop=660:350:{cx-330}:{cy-175},scale=414:220:flags=lanczos','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
        tile.paste(Image.frombytes('RGB',(414,220),data),(420*(i%4),226*(i//4)))
    tile.save(OUT/'joint.jpg',quality=96,subsampling=0)
if __name__=='__main__':
    x={n:compare_file(n) for n in ['baked_HQ.mp4','baked_preview.mp4']}
    (OUT/'fidelity.json').write_text(json.dumps(x,indent=2))
    joint()
