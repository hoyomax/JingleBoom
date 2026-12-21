"""Create the preview wall and individual 4s loops from post-export Blender readbacks."""
import os,subprocess,sys,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon'
DEST=ROOT/'eye_studio_v1'
WORK=DEST/'_work'
def ffmpeg():
    if os.environ.get('FFMPEG'):return os.environ['FFMPEG']
    if shutil.which('ffmpeg'):return shutil.which('ffmpeg')
    return str(next((Path(os.environ['LOCALAPPDATA'])/'Programs/Flova/resources/bundled-tools/win32-x64/ffmpeg').glob('*/ffmpeg.exe')))
def encode(folder,mode):
    d=WORK/(folder.name+'_frames')
    poses=json.loads((d/(mode+'.json')).read_text())['sequence']
    assert len(poses)==120 and poses[-1]==poses[0]
    data={k:(d/k).read_bytes() for k in set(poses)}
    with subprocess.Popen([ffmpeg(),'-v','error','-y','-f','image2pipe','-framerate','30','-vcodec','png','-i','pipe:0','-an','-c:v','libx264','-threads','6','-preset','fast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(folder/(mode+'.mp4'))],stdin=subprocess.PIPE) as proc:
        for p in poses:proc.stdin.write(data[p])
        proc.stdin.close()
        if proc.wait():raise RuntimeError(folder)
    print('encoded',folder.name,mode,flush=True)
def montage(files):
    command=[ffmpeg(),'-v','error','-y']
    graphs=[]
    offsets=[0,82,16,39,55,103,86,19,68,98,7,50]
    for j,f in enumerate(files):
        command+=['-threads','2','-stream_loop','1','-i',str(f)]
        off=offsets[j]
        graphs.append(f'[{j}:v]trim=start_frame={off}:end_frame={off+120},setpts=PTS-STARTPTS,crop=640:480,scale=480:360:flags=lanczos,drawbox=color=0x122031:x=0:y=0:w=iw:h=ih:t=2[c{j}]')
    graphs.append(''.join(f'[c{k}]' for k in range(12))+'xstack=inputs=12:layout='+'|'.join(f'{k%4*480}_{k//4*360}' for k in range(12))+'[out]')
    command+=['-filter_complex_threads','6','-filter_complex',';'.join(graphs),'-map','[out]','-an','-c:v','libx264','-threads','8','-preset','fast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(WORK/'wall_4s.mp4')]
    subprocess.run(command,check=True)
    subprocess.run([ffmpeg(),'-v','error','-y','-stream_loop','2','-i',str(WORK/'wall_4s.mp4'),'-c','copy','-movflags','+faststart',str(DEST/'Blink.mp4')],check=True)
    subprocess.run([ffmpeg(),'-v','error','-y','-i',str(DEST/'Blink.mp4'),'-frames:v','1',str(DEST/'Blink.png')],check=True)
if __name__=='__main__':
    files=[]
    for f in sorted(DEST.glob('??_*/*.glb')):
        i=int(f.name[:2])
        if i==12:continue
        for mode in (['face','worm'] if i==9 else ['face']):
            if not sys.argv[1:] or str(i) in sys.argv:encode(f.parent,mode)
            files.append(f.parent/(mode+'.mp4'))
    if not sys.argv[1:] or 'wall' in sys.argv:montage(files)

