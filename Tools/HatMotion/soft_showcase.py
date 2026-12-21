"""A complete orbit around the real skinned bulbs, with occlusion sampled from the depth buffer."""
from soft_compare import *
from soft_lights import project,halo,level,L


def render_lights():
    s=V3Studio()
    h=load_trace()[0]
    z=np.load(SOFT/'pose01.npz')
    m=model(1)
    w=z['world']
    attach(m,w,h)
    suit=Costume(s,m,z['skin'],w,z['nose'])
    balls=Ornaments(s,suit,m,z['skin'])
    T=w@z['skin'][:,0]
    N=252
    tmp=SOFT/'orbit.part.mp4'
    cmd=[ffmpeg(),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080',
         '-r','30','-i','pipe:0','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
         '-an','-c:v','libx264','-preset','veryfast','-crf','14','-g','42','-threads','7',
         '-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-movflags','+faststart',str(tmp)]
    film=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    def caption():
        art=Image.new('RGBA',(W,H))
        d=ImageDraw.Draw(art)
        d.text((68,72),'圣诞树帽',font=font(42),fill='#ffedc9',stroke_width=2,stroke_fill='#0c283f90')
        d.text((68,138),'15 颗彩灯  ·  环绕特写',font=font(25),fill='#ecf5fb',stroke_width=2,stroke_fill='#0c283f90')
        d.text((W-70,80),'离线物理测试',font=font(24),anchor='ra',fill='#fff2d7')
        return art
    gains=[]
    try:
        for f in range(N):
            j=int(round(539*f/N))
            angle=2*np.pi*f/N
            axis=np.array([np.sin(angle)*.56,.032,np.cos(angle)*.56])
            eye,vp=shot(np.array([0,.166,0]),axis,2.54)
            eye=T[j,:3,:3]@eye+T[j,:3,3]
            vp=vp@np.linalg.inv(T[j])
            write(s.main['vp'],vp)
            s.main['eye'].value=tuple(eye)
            buf,_=s.composite(1,j,h,suit.frame(j),eye,vp,caption,('lights',1))
            rgb=np.frombuffer(buf,np.uint8).reshape(H,W,3).copy()
            track=project(balls,j,vp)
            halo(rgb,f/30,track)
            gains.append(level(f/30)*np.sqrt(track[:,3]))
            if f in (0,14,46,86,126,163,190,229):
                Image.fromarray(rgb[::-1]).save(SOFT/'frames'/f'orbit{f}.jpg',quality=95)
            film.stdin.write(rgb.tobytes())
    finally:
        film.stdin.close()
        suit.close()
        balls.close(True)
        assert film.wait()==0
    from soft_fx import fx
    fx.verify(tmp,N)
    pk=np.max(gains,axis=0)
    print('per bulb peaks',pk)
    np.save(SOFT/'orbit_levels.npy',np.asarray(gains,'f'))
    tmp.replace(SOFT/'tree_orbit.mp4')


if __name__=='__main__':
    render_lights()
