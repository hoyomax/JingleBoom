"""Same lenses, studio and poses as the delivery, with untouched source geometry."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from survey import *
from studio import setup,compose,render
for i in [int(s) for s in sys.argv[sys.argv.index('--')+1:] if s.isdigit()] or range(1,13):
    f,o=load(i)
    sc=bpy.context.scene
    setup(sc,8)
    compose(sc,o,i,'face' if i!=12 else 'hero')
    render(sc,DEST/f.parent.name/'before.png',840)
    if i==9:
        compose(sc,o,i,'worm')
        render(sc,DEST/f.parent.name/'worm_before.png',840)
    print('MATCH',i,flush=True)

