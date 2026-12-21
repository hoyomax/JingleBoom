"""Rotate the lens through the level of the snow / crown joint, all 360 degrees."""
from produce import *
def contact():
    scene=Stage(1080,4,2)
    t=.002
    H=hat_pose(t,1)
    tile=Image.new('RGB',(3*640,2*360))
    with writer(OUT/'02-close.mp4',scene.size) as push:
        for i in range(360):
            a=i*tau/360
            p=points(H,[0,.216,0])
            eye=p+H[:3,:3]@V([.427*sin(a),-.042+.049*sin(a*2.),.427*cos(a)])
            view=look(eye,p,1.807)
            data=scene.draw(t,None,view)
            push(data)
            if i%60==0:
                im=Image.frombytes('RGB',scene.size,data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                tile.paste(im.resize((640,360),Image.Resampling.LANCZOS),(i//60%3*640,i//180*360))
                if i==0:im.save(OUT/'frames'/'02-joint.png')
    tile.save(OUT/'02-joint.jpg',quality=97,subsampling=0)
    print('Joint',scene.c.error,flush=True)
    scene.c.release()
if __name__=='__main__':contact()
