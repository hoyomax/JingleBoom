"""Build the JVM replay fixture. --reference disables separation for a new bake."""
from pathlib import Path
import json,numpy as np,sys
p=Path('app/src/main/assets/opening')
a=json.loads((p/'drop.json').read_text()); v=[len(a['body'])]+[a[k] for k in ('fps','impact','settled','rim','inside')]
pile=json.loads((p/'pile.json').read_text(encoding='utf-8-sig'))['frames']
docks=json.loads((p/'docks.json').read_text())
fit=json.loads((p.parent/'winter/catalogue.json').read_text())['hats']
natural=[fit[i]['fit'][3]/docks[i][3] if i<12 else float(np.prod(pile[-1][i][7:])**(1/3)) for i in range(18)]
off=[] if '--reference' in sys.argv else json.loads((p/'exit.json').read_text())
Path('output/OpeningQA').mkdir(parents=True,exist_ok=True)
Path('output/OpeningQA/track.txt').write_text(' '.join(map(str,v+sum(a['body']+a['lid']+docks,[])+natural+np.array(pile).ravel().tolist()+[len(off)]+sum(off,[])+json.loads((p/'pile.json').read_text()).get('trayY',[0]*96))))
