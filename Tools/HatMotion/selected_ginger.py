"""Show the new handle, frosting and all three gel candies in the selected release."""
from selected_video import *
from soft_fx import fx


def main():
    init()
    s=Studio()
    i=4
    m,z,h,k,w=load(i)
    suit=Costume(s,m,z['skin'],w,z['nose'])
    s.prepare(i,suit,m)
    T=w@z['skin'][:,0]
    tmp=OUT8/'candy.part.mp4'
    enc=movie(tmp)
    def labels(state):
        art=Image.new('RGBA',(W,H))
        d=ImageDraw.Draw(art)
        def text(p,t,k,c,anchor='la'):
            d.text(p,t,font=font(k),fill=c,anchor=anchor,stroke_width=2,stroke_fill='#0e213398')
        text((58,58),['拐杖糖','糖霜与果冻','姜饼人'][state],42,'#fff3da')
        text((W-58,62),'离线物理测试',24,'#fff3da','ra')
        return art
    try:
        for f in range(180):
            j=3*f
            t=f/30
            A=np.linalg.inv(z['skin'][j,0])
            stick=suit.local[j,m.mat=='MAT_Peppermint']
            target=(A@np.r_[(stick.min(0)+stick.max(0))*.5,1])[:3]
            drop=(A@np.r_[suit.local[j,np.char.startswith(m.mat,'MAT_Gel_')].mean(0),1])[:3]
            def ramp(a,b):
                u=np.clip((t-a)/(b-a),0,1)
                return u*u*(3-2*u)
            u=ramp(1.25,2.46)
            v=ramp(3.83,5.28)
            at=(1-v)*((1-u)*(target+[.028,0,0])+u*(drop+[.024,-.035,0]))+v*np.array([-.028,.122,.024])
            angle=-.22-.52*ramp(0,1.66)+.92*ramp(1.65,3.99)-.58*ramp(4,5.98)
            offset=np.array([.346*np.sin(angle),.016+u*.065-.052*v,.346*np.cos(angle)])
            e,vp=shot(at,offset,3.32-.33*u-1.33*v)
            vp=vp@np.linalg.inv(T[j])
            e=T[j,:3,:3]@e+T[j,:3,3]
            write(s.main['vp'],vp)
            s.main['eye'].value=tuple(e)
            state=sum(t>=a for a in [1.96,4.45])
            buf,_=s.composite(4,j,h,suit.frame(j),e,vp,lambda:labels(state),('candy',state))
            if f in [0,18,35,52,67,84,106,122,143,175]:
                Image.frombytes('RGB',(W,H),buf).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(
                    OUT8/'frames'/f'candy{f}.jpg',quality=96,subsampling=0)
            enc.stdin.write(buf)
    finally:
        enc.stdin.close()
        assert enc.wait()==0
        suit.close()
    fx.verify(tmp,180)
    tmp.replace(OUT8/'ginger_detail.mp4')


if __name__=='__main__':main()
