"""Compare the release GLB against the earlier prop, preserving the V2 archive and hardware status."""
from game_art import *
from snow_lustre import V,OLD,original,read as unpack
from PIL import ImageDraw,ImageFont
import subprocess,os
def verify(path):
    g,b=unpack(path)
    old,buf=unpack(OLD)
    def view(g,b,i):
        v=g['bufferViews'][i];return b[v['byteOffset']:v['byteOffset']+v['byteLength']]
    assert sha(OLD)==original
    for idx in [0,2,3]:assert view(g,b,idx)==view(old,buf,idx)
    for name in ['nodes','meshes','scenes']:assert g[name]==old[name]
    assert len(g['materials'])==1
    normals=np.frombuffer(view(g,b,1),'<f4').reshape(-1,3)
    assert np.abs(np.linalg.norm(normals,axis=1)-1).max()<.0001
    a=[]
    for im in g['images']:
        px=np.asarray(Image.open(io.BytesIO(view(g,b,im['bufferView']))))
        assert px.shape==(512,1024,3)
        a.append(px)
    assert not a[2][:,:,2].any()
    assert g['materials'][0]['emissiveTexture']['index']==3
    m={}
    for style in ('studio','dusk'):
        m[style]={}
        for tag in ['before','snow']:
            im=np.asarray(Image.open(V/(tag+'_'+style+'.png')).convert('RGBA'))
            assert im.shape==(960,960,4)
            if tag=='before':mask=im[:,:,3]>240
            else:assert np.mean(mask!=(im[:,:,3]>240))<.0001
            l=im[:,:,:3]@np.array([.2126,.7152,.0722])
            m[style][tag]=dict(dark_decile=float(np.percentile(l[mask],10)),median=float(np.median(l[mask])),
               clipped=float((l[mask]>=254).mean()))
        assert m[style]['snow']['dark_decile']>m[style]['before']['dark_decile']
        assert m[style]['snow']['clipped']<.01
    return dict(old=original,snow=sha(path),triangles=g['accessors'][3]['count']//3,mesh_position_uv_index_unchanged=True,
                avg_roughness=float(a[2][:,:,1].mean()/255),rendered_luma_8bit=m,
                glb='core metallic roughness + baked diffuse return, opaque',native_sss='sss.blend',device_tested=False)
def put(board,src,x,y,w):
    im=Image.open(src).convert('RGBA').resize((w,w),Image.Resampling.LANCZOS)
    board.paste(im,(x,y),im)
def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',n)
def boards(data):
    canvas=Image.new('RGB',(1224,1290),'#0b202f')
    pen=ImageDraw.Draw(canvas)
    for i,tag in enumerate(['before','snow']):
        x=16+i*602
        pen.text((x+294,44),['调整前','调整后'][i],anchor='mm',fill=['#a5c0d2','#edfbff'][i],font=font(29))
        for j,style in enumerate(['studio','dusk']):
            y=84+602*j
            pen.rounded_rectangle((x,y,x+589,y+587),radius=24,fill='#10374a' if not j else '#102c41')
            put(canvas,V/(tag+'_'+style+'.png'),x+1,y+1,586)
            pen.text((x+24,y+547),['柔光','侧逆光'][j],font=font(20),fill='#baddec')
    canvas.save(V/'SnowComparison.jpg',subsampling=0,quality=97)
    board=Image.new('RGB',(1464,1056),'#0c1e2b')
    draw=ImageDraw.Draw(board)
    for i,rec in enumerate(data):
        k=Path(rec['file']).stem
        src=(OUT/'v2' if k in ('clock','cookie') else OUT)/(k+'.png')
        if k=='snow':src=V/'snow_studio.png'
        x=16+i%3*482;y=16+i//3*520
        draw.rounded_rectangle((x,y,x+466,y+502),radius=24,fill='#0e394c')
        put(board,src,x+9,y+6,448)
        draw.text((x+233,y+467),rec['title'],font=font(27),fill='#fff1d9',anchor='mm')
    board.save(OUT/'Lineup_v3.jpg',quality=96)
def video_check():
    ff=next((Path(os.environ['LOCALAPPDATA'])/'Programs/Flova/resources/bundled-tools/win32-x64/ffmpeg').rglob('ffmpeg.exe'))
    clip=V/'Snow.mp4'
    video=subprocess.check_output([ff,'-v','error','-xerror','-i',str(clip),'-vf','scale=192:192','-pix_fmt','gray','-f','rawvideo','-'])
    luma=np.frombuffer(video,'uint8').reshape(-1,192,192).astype('f')
    assert len(luma)==120 and clip.stat().st_mtime>=(V/'turn/119.png').stat().st_mtime
    step=abs(np.roll(luma,-1,axis=0)-luma).mean((1,2))
    assert step.min()>.35 and step.max()<3*step.mean(),step
    return dict(frames=len(luma),mean_luma_change=float(step.mean()),smallest_frame_change=float(step.min()),loop_transition=float(step[-1]))
def release():
    p=V/'snow.glb'
    qa=verify(p)
    prev=read(OUT/'ready.json')
    assert prev['version'] in [2,3]
    for row in prev['models'][1:]:
        assert sha(OUT/'mobile'/row['file'])==row['sha256']
    if prev['version']==2:sync(OUT/'ready.json',V/'before.json')
    assert read(V/'before.json')['models'][0]['sha256']==original
    boards(prev['models'])
    name='snow.glb'
    for target in [OUT/'mobile'/name,A/'props'/name]:
        assert sha(target) in (original,sha(p)),target
    qa['rotation']=video_check()
    sync(p,OUT/'mobile'/name)
    data=prop_data();data[0]['source']='snow_lustre.py'
    assert data[1:]==prev['models'][1:]
    prev.update(models=data,preview='Lineup_v3.jpg',version=3,snow_review='snow_v3/SnowComparison.jpg',snow_video='snow_v3/Snow.mp4')
    tmp=V/'new_ready.json'
    doc(tmp,prev)
    with zipfile.ZipFile(OUT/'Throws_v3.zip','w') as z:
        for rec in data:z.write(OUT/'mobile'/rec['file'],'props/'+rec['file'])
        for file in ['Lineup_v3.jpg','v2/cookie_qa.json','snow_v3/SnowComparison.jpg','snow_v3/Snow.mp4']:z.write(OUT/file,file)
        z.write(tmp,'ready.json')
    with zipfile.ZipFile(OUT/'Throws_v3.zip') as z:
        assert z.testzip() is None
        for row in data:assert hashlib.sha256(z.read('props/'+row['file'])).hexdigest()==row['sha256']
    sync(p,A/'props'/name)
    sync(tmp,OUT/'ready.json')
    assert sha(A/'props'/name)==sha(OUT/'mobile'/name)==sha(p)
    doc(V/'qa.json',qa)
    print(json.dumps(qa,indent=2))
if __name__=='__main__':
    if '--publish' in sys.argv:release()
    else:
        print(verify(V/'snow.glb'))
        boards(read(OUT/'ready.json')['models'])
