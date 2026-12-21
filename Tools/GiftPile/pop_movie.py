"""Three views of the exported runtime vertices. Zero CUA or connected device use."""
from movie_base import *
from PIL import ImageDraw,ImageFont
import os
objects=[load(APP/'body.glb'),load(ASSET/'lid.glb')]+[load(ASSET/f'mini/{i}.glb') for i in range(18)]+[load(APP/'tray.glb')]
doc=json.loads((ASSET/'pile.json').read_text())
T=np.array(doc['frames']);weights=np.array(doc['morph']).reshape(43,18,6);ty=np.array(doc['trayY'])
wb=np.array(doc['ribbon'])
def view_at(eye,at):
    z=eye-at;z/=np.linalg.norm(z);right=np.cross([0.,1.,0.],z)
    right/=np.linalg.norm(right)
    m=np.eye(4);m[:3,:3]=np.stack([right,np.cross(z,right),z]);m[:3,3]=-m[:3,:3]@eye
    return m
def draw(t,mode):
    tr=mix(T,t);tr[:,3:7]/=np.linalg.norm(tr[:,3:7],axis=1)[:,None]
    x,R,b,C=lid_pose(t)
    ws=mix(weights,min(t,42));mats=[];skinned=[]
    aim=np.array([.19,1.05,0.])
    if mode==0:
        rise=max(0,b[1])*.85
        eye=np.array([.58,2.02+rise,3.35])
        air=smooth((t-14)/7)*(1.-smooth((t-28)/12))
        at=np.array([.23,1.066+rise+.19*air,0.])
        zoom=2.46-.25*air+.22*smooth((t-38)/29)
        aim=at
    elif mode==1:
        eye=np.array([-.11+.195*smooth((t-15)/31),1.70,1.55])
        at=np.array([0.,.940+.161*smooth((t-17)/11),.11])
        zoom=2.70
    elif mode==2:
        eye=np.array([.30-.46*smooth((t-15)/65),.72,1.50])
        at=np.array([0.,.32,0.])
        aim=at;zoom=3.30
    elif mode==3:
        eye=np.array([.37,1.91,2.61]);at=np.array([.26,1.17,0.]);zoom=3.64
    else:
        eye=np.array([0.,1.60,1.23]);at=np.array([0.,1.026,0.]);zoom=2.19
    VP=np.array([[zoom*H/W,0,0,0],[0,zoom,0,0],[0,0,-1.001,-.04002],[0,0,-1,0.]])@view_at(eye,at)
    sh=view_at(aim+np.array([-.53,.80,.41])*3,aim)
    sh=np.diag([.62,.62,-.26,1])@sh;sh[2,3]-=.80
    for i,parts in enumerate(objects):
        if mode==2 and i!=1:continue
        a=np.eye(4);w=None
        if i==0:a[:3,:3]*=.75
        if i==20:a[1,3]=mix(ty,t)
        if i==1:
            a[:3,:3]=C.T@R*.75;a[:3,3]=(x-b)@C;w=mix(wb,t)
            if mode==2:
                a[:3,:3]=np.eye(3)*.75;a[:3,3]=0.
        if 2<=i<20:
            d=tr[i-2];a[:3,:3]=rot(d[3:7])*d[7:];a[:3,3]=d[:3];w=ws[i-2]
        if mode==0:
            a[:3]=C@a[:3];a[:3,3]+=b
        if w is not None:
            for tex,vao,tint,alpha,buf,art,sd,keys in parts:
                v=art.copy()
                v[:,:6]+=np.einsum('a,aij->ij',w.astype('f'),keys)
                buf.write(v.tobytes())
        mats.append((a,parts))
    df.use();df.clear(depth=1.);ctx.enable_only(gl.DEPTH_TEST)
    for m,parts in mats:
        shade['M'].write((sh@m).T.astype('f').tobytes())
        for _,_,_,_,_,_,sd,_ in parts:sd.render()
    fbo.use();fbo.clear(depth=1.)
    ctx.enable_only(gl.DEPTH_TEST|gl.BLEND);ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
    bg['inverseVP'].write(np.linalg.inv(VP).T.astype('f').tobytes())
    bg['eye'].value=tuple(eye)
    bg['basket'].value=tuple([*b,.99] if mode==0 else [0.,0.,0.,1.] if mode!=2 else [0,0,0,0])
    bg['lid'].value=tuple([*x,1.] if mode==0 else [*((x-b)@C),1.] if mode!=2 else [0,0,0,0])
    back.render(vertices=3)
    mesh['shadowView'].write(sh.T.astype('f').tobytes())
    mesh['VP'].write(VP.T.astype('f').tobytes());mesh['eye'].value=tuple(eye)
    depth.use(1)
    for m,parts in mats:
        mesh['model'].write(m.T.astype('f').tobytes())
        for tex,vao,tint,alpha,buf,art,sd,keys in parts:
            tex.use();mesh['tint'].value=tint;mesh['blend'].value=alpha;vao.render()
    ctx.copy_framebuffer(target,fbo)
    return Image.frombytes('RGB',(W,H),target.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
if __name__=='__main__':
    sections=[(0,0.,95.,191,'落地开盖','原速'),(1,15.,43.,208,'挤压与回弹','慢放'),(2,12.,84.,282,'蝴蝶结布料','跟随盖面 · 慢放'),(3,36.,74.,90,'落稳','')]
    if '--single' in sys.argv:sections=sections[:1]
    if '--detail' in sys.argv:sections=sections[1:3]
    if '--test' in sys.argv:
        sheet=Image.new('RGB',(1536,1296))
        for i,(mode,t) in enumerate([(0,0),(0,14),(0,22),(0,25),(0,29),(0,34),(0,66),(4,36)]):
            im=draw(t,mode)
            sheet.paste(im.resize((768,432)),(i%2*768,i//2*432))
            if i>=6:im.save(AL/f'hero{i}.jpg',quality=95)
        sheet.save(AL/'preview.jpg',quality=96)
    else:
        ff=str(next((Path(os.environ['LOCALAPPDATA'])/'Programs/Flova/resources/bundled-tools/win32-x64/ffmpeg').glob('*/ffmpeg.exe')))
        enc=subprocess.Popen([ff,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-s',f'{W}x{H}','-pix_fmt','rgb24','-r','60','-i','pipe:0','-c:v','libx264','-preset','fast','-crf','16','-threads','6','-pix_fmt','yuv420p','-movflags','+faststart',str(AL/('SinglePop.mp4' if '--single' in sys.argv else 'Detail.mp4'))],stdin=subprocess.PIPE)
        title=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',34)
        minor=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',24)
        for i,(mode,t0,t1,count,caption,note) in enumerate(sections):
            print(caption,flush=True)
            for j,t in enumerate(np.linspace(t0,t1,count)):
                frame=draw(t,mode)
                if '--single' in sys.argv:
                    enc.stdin.write(frame.tobytes())
                    continue
                label=ImageDraw.Draw(frame,'RGBA')
                label.rounded_rectangle((45,42,56,83),radius=5,fill='#ffca78')
                label.text((73,37),caption,font=title,fill='#fff2df',stroke_width=1,stroke_fill='#193541')
                label.text((73,89),note,font=minor,fill='#edc88e')
                label.text((1862,1022),'离线动画预览',anchor='ra',font=minor,fill='#d7e7ea')
                enc.stdin.write(frame.tobytes())
        enc.stdin.close();assert enc.wait()==0
        subprocess.run([ff,'-v','error','-xerror','-i',str(AL/('SinglePop.mp4' if '--single' in sys.argv else 'Detail.mp4')),'-f','null','-'],check=True)

