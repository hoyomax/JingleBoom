"""No additional geometry. Apply the generated colour and +Y normal to the original quads."""
from pathlib import Path
import numpy as np
from PIL import Image

SOURCE=Path(__file__).resolve().parents[2]/'Art/ClockworkSelector/IconC'
COLOR=SOURCE/'Noel_Badges.png'
NORMAL=SOURCE/'Noel_Badges_Normal.png'

def attach(rig):
    # Split in transparent gutters. The edges of some hats exceed mathematical sixths.
    image=Image.open(COLOR)
    assert image.size==Image.open(NORMAL).size==(1774,887) and image.mode=='RGBA'
    opaque=np.asarray(image)[:,:,3]>107
    cuts_x=[[0,299,585,890,1174,1472,1774],[0,296,585,885,1179,1465,1774],
            [0,288,592,879,1182,1470,1774]]
    cuts_y=[0,295,592,887]
    keys=[]
    for j in range(3):
        for i in range(6):
            l,r=cuts_x[j][i:i+2]
            t,b=cuts_y[j:j+2]
            mask=opaque[t:b,l:r]
            assert not any(k.any() for k in (mask[0],mask[-1],mask[:,0],mask[:,-1]))
            y,x=np.nonzero(mask)
            assert len(x)>20000
            # One transparent texel around each motif, same UV set for both maps.
            x0,x1=l+x.min()-1,l+x.max()+2
            y0,y1=t+y.min()-1,t+y.max()+2
            keys.append(np.array([[x0,y1],[x1,y1],[x1,y0],[x0,y0]])/[1774,887])
    images,textures=rig.doc['images'],rig.doc['textures']
    images.append(dict(name=NORMAL.stem,mimeType='image/png',bufferView=rig.write(NORMAL.read_bytes())))
    textures.append(dict(sampler=0,source=len(images)-1))
    m=rig.doc['materials'][rig.mats[23]]
    m['name']='NoelMetalIcons'
    m['normalTexture']=dict(index=len(textures)-1,scale=.54)
    m['pbrMetallicRoughness'].update(metallicFactor=.41,roughnessFactor=.306)
    m['extensions']['KHR_materials_clearcoat'].update(clearcoatFactor=.21,clearcoatRoughnessFactor=.195)
    m['emissiveFactor']=[.182,.171,.153]
    return keys

def fit(x,uv):
    # Preserve square texels, the largest dimension occupies 94% of the original card.
    extent=np.ptp(uv,axis=0)*[1774,887]
    a,b=.94*extent/extent.max()
    u=(x[1]-x[0])*.5*a
    v=(x[3]-x[0])*.5*b
    return x.mean(0)+np.array([-u-v,u-v,u+v,v-u])
