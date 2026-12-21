"""Two stand-alone previews and two shots with the native throw and spring trace."""
from loop_review import *
import selected_video as player
def join(items,name,count):
    lst=WORK/(name+'.txt')
    lst.write_text(''.join(f"file '{n}.mp4'\n" for n in items), encoding='utf-8')
    source=WORK/(name+'.mp4')
    subprocess.run([ffmpeg(),'-v','error','-y','-f','concat','-safe','0','-i',str(lst),
                    '-c','copy','-movflags','+faststart',str(source)],check=True)
    fx.verify(source,count)
    return source

def main():
    join(['candy','paper'],'details',420)
    init()
    s=Studio()
    record.lining=lambda i:None
    (WORK/'frames').mkdir(exist_ok=True)
    player.OUT8=WORK
    player.active=lambda i:PATCH/f'hat_{i}.glb'
    player.NAMES=list(player.NAMES)
    player.NAMES[4]='糖果小人一直在挣扎'
    fx.screen=np.zeros((12,180,3),'f')
    for i in (5,8):
        if i!=8 or '--face' not in sys.argv:player.render_final(s,i)
        fx.screen[i-1]=np.load(WORK/f'screen{i:02}.npy')
    src=join(['05','08'],'throws',360)
    fx.compose(WORK/'play.mp4',src,[4,7])
    join(['details','play'],'review',780)
if __name__=='__main__':main()

