from deck_assets import *
from pathlib import Path
dest=ROOT/'app/src/main/assets/launcher'
dims=json.loads((APP/'docks.json').read_text())
size=json.loads((DIR/'track.json').read_text())['size']
(dest/'docks.bin').write_bytes(np.array([d+[w] for d,w in zip(dims,size)],dtype='>f4').tobytes())
print(size)
