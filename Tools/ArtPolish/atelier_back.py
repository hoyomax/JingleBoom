import sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from atelier_mesh import prepare
from atelier_views import *
sc,o,p=open7(3)
prepare(o,3)
view(sc,o,3,'rear')
sc.cycles.samples=6
render(sc,Q/'back.png',832)
