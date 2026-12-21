"""Generate the five red-cord wordmarks using the original pendant foundry."""
from functools import lru_cache
from PIL import Image
import numpy as np
from shapely import box, get_parts, get_coordinates, union_all, affinity
from pendants import press, HERE

# Catalogue ID -> phrase, existing trail key, crest in head space.
GIFTS = {
    13: ('金猪纳福', 2, .150),
    14: ('时来运转', 11, .200),
    15: ('旺火生财', 1, .148),
    16: ('甜到心头', 6, .092),
    17: ('大吉大利', 4, .173),
}

@lru_cache(None)
def silhouettes():
    # Read-only reference. Extract closed contours for the 3D bevel operation.
    with Image.open(HERE/'input/gift_letters.png') as sheet:
        mask=np.asarray(sheet)[:,:,0]>128
    assert mask.shape==(1536,1024)
    return mask

def stroke(row,col):
    x0,x1=col*256,(col+1)*256
    y0,y1=(0,320,620,914,1213,1536)[row:row+2]
    tile=silhouettes()[y0:y1,x0:x1]
    assert not (tile[[0,-1]].any() or tile[:,[0,-1]].any())
    strips=[]
    for y,line in enumerate(tile):
        for a,b in np.flatnonzero(np.diff(np.r_[False,line,False])).reshape(-1,2):
            strips.append(box(a,-y-1,b,-y))
    outline=union_all([p for p in get_parts(union_all(strips)) if p.area>28])
    x,y,X,Y=outline.bounds
    h=153+((col*3+row)%4)*3
    g=affinity.scale(outline,94/(X-x),h/(Y-y),origin=(0,0))
    g=g.simplify(.61).buffer(.87,quad_segs=2).buffer(-.49,quad_segs=2).simplify(.48)
    points=get_coordinates(g)
    pin=points[np.argmax(points[:,1])]
    return press(affinity.translate(g,-pin[0],-pin[1]))

def letters(key):
    data={}
    # Reuse the actual master glyph where our original 48 pendants supply it.
    original={'福':(11,0),'运':(6,1),'火':(12,2),'甜':(4,0),'心':(10,0)}
    word=GIFTS[key][0]
    for j,char in enumerate(word):
        if char in original:
            src,k=original[char]
            with np.load(HERE/'input/glyphs'/f'{src:02}.npz') as record:
                mesh=record[f'g{k}'].copy()
            mesh[:,0]*=95/np.ptp(mesh[:,0])
            mesh[:,1]*=155/np.ptp(mesh[:,1])
        else:
            mesh=stroke(key-13,j)
        lo=mesh[:,:2].min(0)
        hi=mesh[:,:2].max(0)
        top=[-35,-44,-9,-42][j]
        pin=np.array([101+105*j-(lo[0]+hi[0])*.5,top])
        data[f'g{j}']=mesh
        data[f'pin{j}']=pin
        data[f'box{j}']=np.r_[lo+pin,hi+pin]
    return data
