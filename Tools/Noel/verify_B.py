"""Read-only diagnostics for the B art handoff and the 60-frame texture tracks."""
from pathlib import Path
import hashlib
import json
import struct
import sys
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"Tools/HatMotion"))
from model import read_glb
SIDES = ("L_Front", "L_Rear", "R_Front", "R_Rear")
PHASES = (0,13,33,46)
PROFILE = ROOT/"Art/ClockworkSelector/Noel/Selected_B"

def verify(folder=PROFILE):
    src = folder/"Noel_Animated.glb"
    g,read,digest=read_glb(src)
    raw=src.read_bytes()
    binary=memoryview(raw)[28+struct.unpack_from("<I",raw,12)[0]:]
    anim=g["animations"][0]
    tracks={c["target"]["extensions"]["KHR_animation_pointer"]["pointer"]:anim["samplers"][c["sampler"]]
            for c in anim["channels"] if c["target"]["path"]=="pointer"}
    nodes={node["name"]:node for node in g["nodes"]}
    report=dict(model=digest,tracks=0,atlases={})
    for j,layer in enumerate(("Core","Veil","Mist")):
        path=folder/(layer+".png")
        pixels=np.asarray(Image.open(path))
        assert pixels.shape==(1920,1920,4),path
        tiles=pixels.reshape(6,320,10,192,4).transpose(0,2,1,3,4).reshape(60,320,192,4)
        alpha=tiles[:,:,:,3]
        assert not alpha[:,:,[0,1,-2,-1]].any() and not alpha[:,-3:,:].any(),path
        assert all(alpha[k].max()>0 for k in range(60))
        lum=(tiles[:,:,:,1].astype(np.float32)/255)**2*(alpha/255.)
        difference=np.abs(np.roll(lum,-1,axis=0)-lum).mean(axis=(1,2))
        assert difference.min()>0 and difference[-1]<2.5*np.median(difference)
        report["atlases"][layer]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                     cells=len(tiles),wrap_ratio=round(float(difference[-1]/np.median(difference)),3))
        for side,phase in zip(SIDES,PHASES):
            node=nodes["SM_Plume_"+side]
            assert node["extras"]["loop_phase"]==phase and node["extras"]["look"]=="B"
            prim=g["meshes"][node["mesh"]]["primitives"][j]
            mi=prim["material"]
            mat=g["materials"][mi]
            for prop,tx in (("emissiveTexture",mat["emissiveTexture"]),
                            ("pbrMetallicRoughness/baseColorTexture",mat["pbrMetallicRoughness"]["baseColorTexture"])):
                image=g["images"][g["textures"][tx["index"]]["source"]]
                assert image["name"]=="B_"+layer
                if side==SIDES[0]:
                    v=g["bufferViews"][image["bufferView"]]
                    start=v.get("byteOffset",0)
                    assert binary[start:start+v["byteLength"]]==path.read_bytes(),image["name"]
                sampler=tracks[f"/materials/{mi}/{prop}/extensions/KHR_texture_transform/offset"]
                uv=read(sampler["output"])
                k=(np.arange(len(uv))+phase)%60
                assert sampler["interpolation"]=="STEP" and len(uv)>=60
                assert np.allclose(uv, np.stack([k%10/10,k//10/6],axis=1),atol=1e-6)
                report["tracks"]+=1
    # The selected art links the reflection to the core sampler, including phase.
    for side,phase in zip(SIDES,PHASES):
        node=nodes["SM_Footlight_"+side]
        assert node["extras"]["loop_phase"]==phase and node["extras"]["fluxSource"]=="SM_Plume_"+side
        assert "mesh" not in nodes.get("SM_Blue_skirt_"+side,{})
        mi=g["meshes"][node["mesh"]]["primitives"][0]["material"]
        plume=nodes["SM_Plume_"+side]
        core=g["meshes"][plume["mesh"]]["primitives"][0]["material"]
        for role in ("emissiveTexture","pbrMetallicRoughness/baseColorTexture"):
            key=f"/{role}/extensions/KHR_texture_transform/offset"
            assert tracks[f"/materials/{mi}"+key]==tracks[f"/materials/{core}"+key]
            report["tracks"]+=1
    # Verify the three film strips on the fixed outlet, including their light pulse.
    assert "mesh" not in nodes.get("SM_Dust",{})
    assert not any(g["nodes"][c["target"]["node"]]["name"].startswith(("CTRL_Output","SM_Stream_"))
                   for c in anim["channels"] if "node" in c["target"])
    for j,phase in enumerate((0,21,43)):
        obj=nodes["SM_Stream_"+str(j)]
        assert obj["extras"]["loop_phase"]==phase and obj["extras"]["axis"]=="+X"
        mi=g["meshes"][obj["mesh"]]["primitives"][0]["material"]
        for role in ("emissiveTexture","pbrMetallicRoughness/baseColorTexture"):
            sm=tracks[f"/materials/{mi}/{role}/extensions/KHR_texture_transform/offset"]
            uv=read(sm["output"])
            k=(np.arange(len(uv))+phase)%60
            assert sm["interpolation"]=="STEP" and len(uv)>=60
            assert np.allclose(uv,np.stack([k%6/6,k//6/10],axis=1),atol=1e-6)
            report["tracks"]+=1
        gain=read(tracks[f"/materials/{mi}/emissiveFactor"]["output"])
        assert np.isclose(gain.max()/gain.min(),1.47,atol=.005)
        report["tracks"]+=1
    assert len(tracks)==report["tracks"]
    return report

def check_ground(folder=ROOT/"Art/ClockworkSelector/Noel/Selected_B"):
    data=json.loads((folder/"Light_B.json").read_text(encoding="utf-8-sig"))
    image=folder/"Ground_B.png"
    tile=np.asarray(Image.open(image))
    assert tile.shape==(1152,1920,4) and data["fps"]==30
    frames=tile.reshape(6,192,10,192,4).transpose(0,2,1,3,4).reshape(60,192,192,4)
    alpha=frames[:,:,:,3]
    assert not alpha[:,:,[0,1,-2,-1]].any() and not alpha[:,[0,1,-2,-1],:].any()
    center=alpha[:,96,96]
    assert np.array_equal(center,data["center_alpha_u8"]) and np.ptp(center)>30
    assert 1.0<data["width_gain"]<=2.5
    assert data["phase"]==dict(zip(SIDES,PHASES))
    scores=[]
    for k in PHASES:
        c=np.roll(center,-k)
        v=np.roll(data["flux"],-k)
        scores.append(float(np.corrcoef(c,v)[0,1]))
    assert min(scores)>.90 and max(center)<255
    return dict(sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
                min_alpha=int(center.min()),max_alpha=int(center.max()),
                correlation=round(min(scores),4),scale=data["width_gain"],phases=list(PHASES))

if __name__=="__main__":
    print(json.dumps(dict(jets=verify(),ground=check_ground()),indent=2))
