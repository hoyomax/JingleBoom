"""Use the existing HatLab overlay with the new per-frame positions, isolated output."""
import sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'HatLab'))
from soft_dynamics import SOFT
import winter_reel as fx
from soft_lights import particles


def run():
    fx.screen=np.load(SOFT/'screen.npy')
    fx.lights=np.load(SOFT/'lights.npy')
    fx.glow=lambda f,p:particles(f/30,fx.lights[f],p)
    fx.chimney=np.load(SOFT/'chimney.npy')
    z=np.load(SOFT/'pose12.npz')
    fx.world=z['world']@z['skin'][:,0]
    if '--first' in sys.argv:
        part=SOFT/'lights.part.mp4'
        fx.compose(part,SOFT/'01.mp4',[0])
        part.replace(SOFT/'tree_lights.mp4')
        return
    part=SOFT/'review.part.mp4'
    fx.compose(part,SOFT/'HatMotion_72s.mp4',range(12))
    part.replace(SOFT/'XmasSpace_Soft_12.mp4')
    fx.verify(SOFT/'tree_compare.mp4',360)


if __name__=='__main__':
    run()
