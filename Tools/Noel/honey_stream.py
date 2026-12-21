"""Export the two runtime surfaces from the final HoneyLens without remeshing."""
from pathlib import Path
import json,struct

def extract(rig):
    size=struct.unpack_from("<I",rig,12)[0]
    glb=json.loads(rig[20:20+size])
    def view(i):
        v=glb["bufferViews"][i]
        assert not v.get("byteStride")
        start=28+size+v.get("byteOffset",0)
        return rig[start:start+v["byteLength"]]
    def read(i,fmt):
        a=glb["accessors"][i]
        assert a["componentType"]==(5123 if fmt=="H" else 5126)
        assert not a.get("byteOffset",0)
        values=list(struct.iter_unpack("<"+fmt,view(a["bufferView"])))
        assert len(values)==a["count"]
        return values
    result={}
    data=bytearray(b"HNY1")
    mesh,=[m for m in glb["meshes"] if m["name"]=="HoneyLens"]
    assert len(mesh["primitives"])==2
    for p,file in zip(mesh["primitives"],("honey.png","honey_air.png")):
        attrs=p["attributes"]
        xyz=read(attrs["POSITION"],"fff")
        tex=read(attrs["TEXCOORD_0"],"ff")
        rgba=read(attrs["COLOR_0"],"ffff")
        targets=[read(t["POSITION"],"fff") for t in p["targets"]]
        assert len(targets)==4 and all(x==z==0 for shape in targets for x,y,z in shape)
        ids=read(p["indices"],"H")
        data+=struct.pack(">ii",len(xyz),len(ids))
        for (j,) in ids:
            assert j<len(xyz)
            data+=struct.pack(">H",j)
        for i,pos in enumerate(xyz):
            data+=struct.pack(">9f4B",*pos,*(t[i][1] for t in targets),*tex[i],
                              *(round(255*c) for c in rgba[i]))
        mat=glb["materials"][p["material"]]["pbrMetallicRoughness"]
        src=glb["textures"][mat["baseColorTexture"]["index"]]["source"]
        result[file]=view(glb["images"][src]["bufferView"])
        assert result[file].startswith(b"\x89PNG")
    result["honey.bin"]=bytes(data)
    return result

def contrast(path,report):
    """Leave luminance headroom for the moving core on the PICO display."""
    import hashlib
    raw=path.read_bytes()
    length=struct.unpack_from("<I",raw,12)[0]
    doc=json.loads(raw[20:20+length])
    count=0
    for mat in doc["materials"]:
        if not mat.get("name","").startswith(("NoelWarmSMD_","NoelAmberFlex_")):
            continue
        gain=.34 if mat["name"].startswith("NoelWarmSMD_") else .49
        meta=mat.setdefault("extras",{})
        original=meta.setdefault("fullEmission",mat["emissiveFactor"])
        mat["emissiveFactor"]=[v*gain for v in original]
        count+=1
    assert count==36
    header=json.dumps(doc,separators=(",",":"),ensure_ascii=False).encode()
    header+=b" "*(-len(header)%4)
    tail=raw[20+length:]
    data=struct.pack("<4s4I",b"glTF",2,20+len(header)+len(tail),len(header),0x4e4f534a)+header+tail
    path.write_bytes(data)
    report["packed"]=hashlib.sha256(data).hexdigest()
    report["runtime"]["primitives"]=report["rig"]["primitives"]-17*2+19+1+2
    report["runtime"]["ledDraws"]=1

def bake(folder):
    for file,raw in extract((folder/"Noel_Rig.glb").read_bytes()).items():
        (folder/file).write_bytes(raw)

if __name__=="__main__":
    bake(Path(__file__).resolve().parents[2]/"app/src/main/assets/noel")
