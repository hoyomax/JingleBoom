"""Assert that the latest art, tested assets, and signed APK are one consistent build."""
from pathlib import Path
import hashlib,json,struct,sys,zipfile,xml.etree.ElementTree as ET
from verify_B import verify,check_ground
ROOT=Path(__file__).resolve().parents[2]
QA=ROOT/"output/NoelSelector"
preview="--preview" in sys.argv
APK=ROOT/"Builds"/("Noel-C-20261221/JingleBoom-C.apk" if preview else "JingleBoom.apk")
ASSETS=ROOT/"app/src/main/assets"
NOEL=ROOT/"Art/ClockworkSelector/Noel"
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
stats=json.loads((QA/"pack.json").read_text())
assert stats["source"]==sha(NOEL/"Selected_B/Noel_Rig.glb")
selected=NOEL/"Selected_B"
assert stats["B"]==verify(selected)
assert stats["ground"]==check_ground(selected)
assert stats["jet_bin"]==sha(ASSETS/"noel/jet_b.bin")
assert stats["ground"]["sha256"]==sha(ASSETS/"noel/jet_ground.png")
assert stats["removed_skirts"]==4
assert stats["grip"]["sha256"]==sha(ASSETS/"launcher/SideGrip.glb")
assert sha(ASSETS/"noel/jet_flux.png")==sha(selected/"Flux_B.png")
assert stats["packed"]==sha(ASSETS/"noel/Noel_Rig.glb")
# Verify the combined peak including both live emitters. Keep this tied to the
# actual pool sizes and the count of visible progress meshes.
import re
spatial=ROOT/"app/src/main/java/com/hoyomax/xmasspace/spatial"
pool={k.lower():int(v) for k,v in re.findall(r"const val (SEAM|BORE)\s*=\s*(\d+)",
                                              (spatial/"GoldDust.kt").read_text(encoding="utf-8"))}
assert pool==stats["keys"]["dust"] and set(pool)=={"seam","bore"}
assert stats["runtime"]["triangles"]==(stats["rig"]["triangles"]-17*stats["keys"]["gelTriangles"]
    +192+8+6+18*stats["keys"]["ledsPerKey"]*2+2*sum(pool.values()))
assert "NoelCaustic" not in (spatial/"NoelSelector.kt").read_text(encoding="utf-8")
assert stats["capKnit"]["baseRig"]=="2e5b0761dd3a01072feca6de0a59c4e3afc4e2ace383752fafb8fa32402d4c4c"  # Approved C lens with its original two optical coatings
assert stats["runtime"]["triangles"]<=75000
assert stats["keys"]["strips"]==18 and stats["keys"]["ledsPerKey"]==36 and stats["keys"]["gelTriangles"]>600
# Check bytes and the material connection, not just the presence of a texture file.
import struct
def verify_icons(rig):
    src=ROOT/"Art/ClockworkSelector/IconC"
    header=struct.unpack_from("<I",rig,12)[0]
    doc=json.loads(rig[20:20+header])
    # One row is one angular station. Verify the actual packaged hierarchy,
    # both root positions, the lower-berry socket and the matching button.
    import math
    nodes={n["name"]:n for n in doc["nodes"]}
    drum=nodes["CTRL_Drum_18"]
    children={doc["nodes"][i]["name"] for i in drum["children"]}
    assert "NoelHolly" in children
    row_ids=set()
    for i in range(18):
        theta=(1 if i<9 else -1)*(i%9+.5)*math.pi/9-math.pi/2
        index=(round(9*theta/math.pi)+2)%18+1
        row_ids.add(index)
        key,=[name for name in children if name.startswith("CTRL_Press_%02d_"%index)]
        _,y,z=nodes[key]["translation"]
        assert math.cos(math.atan2(-y,z)-theta)>.9999999
        for side in "LR":
            tag=side+("F" if i<9 else "B")+str(i%9)
            for label,offset in [("NoelLeaf_"+tag+"_"+str(j),0) for j in range(3)]+[("NoelTie_"+tag,.033128)]:
                assert label in children
                x,y,z=nodes[label]["translation"]
                assert abs(x-(.13806 if side=="R" else -.13806))<.00001
                assert math.cos(math.atan2(-y,z)-theta-offset)>.9999999
    assert len(row_ids)==18
    # Read back actual local positions in the signed asset. All measurements
    # below are from the key's own press pivot along the outward normal.
    def primitives(node):
        mesh=doc["meshes"][node["mesh"]]
        return {doc["materials"][p["material"]]["name"]:p for p in mesh["primitives"]}
    def xyz(p):
        a=doc["accessors"][p["attributes"]["POSITION"]]
        buf=doc["bufferViews"][a["bufferView"]]
        start=28+header+buf.get("byteOffset",0)+a.get("byteOffset",0)
        assert a["componentType"]==5126 and a["type"]=="VEC3" and buf.get("byteStride",12)==12
        return list(struct.iter_unpack("<fff",rig[start:start+12*a["count"]]))
    assert not any(k.startswith(("SM_Channel_","SM_Tracer_")) for k in nodes)
    assert {"NoelCrystalRim","NoelCrystalScuff","NoelFlexCopper","NoelFlexLight","NoelAmberSyrup","NoelSyrupAir"}.issubset(
        {im["name"] for im in doc["images"]})
    caps,=[m for m in doc["materials"] if m["name"]=="MAT_YuleKnit"]
    assert caps["pbrMetallicRoughness"]["metallicFactor"]==0 and "normalTexture" in caps
    assert {"PineNormal","PineStitch"} <= {im.get("name") for im in doc["images"]}
    cap,=[p for mesh in doc["meshes"] for p in mesh["primitives"] if p["material"]==doc["materials"].index(caps)]
    assert doc["accessors"][cap["indices"]]["count"]==4*26*3
    crystal,=[m for m in doc["materials"] if m["name"]=="M_23 Optical highlights"]
    assert crystal["alphaMode"]=="BLEND" and crystal["pbrMetallicRoughness"]["baseColorFactor"][3]==.32
    assert crystal["emissiveFactor"]==[.015,.018,.02]
    wall,=[m for m in doc["materials"] if m["name"]=="M_27 Chamfered crystal"]
    assert wall["pbrMetallicRoughness"]==crystal["pbrMetallicRoughness"]
    # Verify that the shared image actually crosses the crown seam at the same UV.
    def uv(p):
        a=doc["accessors"][p["attributes"]["TEXCOORD_0"]]
        buf=doc["bufferViews"][a["bufferView"]]
        start=28+header+buf.get("byteOffset",0)+a.get("byteOffset",0)
        return list(struct.iter_unpack("<ff",rig[start:start+8*a["count"]]))
    strips=set()
    colours=set()
    liquids=set()

    for i in range(1,19):
        prefix=f"CTRL_Press_{i:02}_"
        press,=[n for k,n in nodes.items() if k.startswith(prefix)]
        kids={doc["nodes"][j]["name"]:doc["nodes"][j] for j in press["children"]}
        led=kids[f"NoelLED_{i:02}"]
        name=press["name"][len(prefix):]
        for p in doc["meshes"][led["mesh"]]["primitives"]:
            strips.add((p["attributes"]["POSITION"],p["indices"]))
        prog,=[n for k,n in kids.items() if k.startswith("CTRL_Progress")]
        seat=primitives(kids["Batch_"+press["name"]])
        a=math.radians((i-3)*20)
        s,c=math.sin(a),math.cos(a)
        def depth(point):return 1000*(point[2]*c-point[1]*s)
        for part in (prog,led):
            q=part.get("rotation",[0,0,0,1])
            assert abs(abs(q[0]*math.sin(a/2)+q[3]*math.cos(a/2))-1)<1e-6
        assert all(abs(depth(v)-36.45)<.01 for v in xyz(seat["NoelMetalIcons"]))
        faces={round(depth(v),2) for v in xyz(seat["M_23 Optical highlights"])}
        assert faces=={52.05,55.33}
        assert uv(seat["M_27 Chamfered crystal"])[-21:-1]==uv(seat["M_23 Optical highlights"])[:20]
        parts=primitives(led)
        assert set(parts)=={"NoelWarmSMD_"+name,"NoelAmberFlex_"+name}
        chip=parts["NoelWarmSMD_"+name]
        actual=doc["materials"][chip["material"]]["emissiveFactor"]
        colours.add(tuple(actual))
        expected=bytes.fromhex(stats["keys"]["ledColors"][name])
        gain=1.0 if preview else .34
        assert all(abs(a-gain*(.008+.992*(b/255)**2.2))<1e-6 for a,b in zip(actual,expected))
        if not preview:
            flex=doc["materials"][parts["NoelAmberFlex_"+name]["material"]]
            assert all(abs(a-.49*b)<1e-6 for a,b in zip(flex["emissiveFactor"],flex["extras"]["fullEmission"]))
        dies=xyz(chip)
        assert len(dies)==36*5 and all(abs(v[2]-.04002)<1e-6 for v in dies[4::5])
        assert max(p[2] for p in xyz(parts["NoelAmberFlex_"+name]))<.0391
        pivot=depth(prog["translation"])
        assert abs(pivot-44.60)<.01
        assert abs(1000*(prog["translation"][1]*c+prog["translation"][2]*s)+62.5)<.01
        liquids.add(prog["mesh"])
    assert len(colours)==18 and len(strips)==2 and len(liquids)==1
    mesh=doc["meshes"][liquids.pop()]
    assert mesh["extras"]["targetNames"]==["Pool","Dry","SurgeL","SurgeR"]
    for j,p in enumerate(mesh["primitives"]):
        base=xyz(p)
        assert all(40.14<pivot+1000*v[2]<52.05 for v in base)
        assert len(p["targets"])==4
        for target in p["targets"]:
            delta=xyz(dict(attributes=target))
            assert len(delta)==len(base)
            assert all(abs(d[0])+abs(d[2])<1e-7 for d in delta)
            if j==0:
                assert max(abs(delta[k][1]) for k in range(1,len(base),14))<1e-8
        if j==0:
            centre=12*14+10
            assert abs(1000*base[centre][1]-124)<.01
            assert abs(1000*(base[centre][1]+xyz(dict(attributes=p["targets"][0]))[centre][1])-16)<.01
    icons=stats["keys"]
    body,=[m for m in doc["materials"] if m["name"]=="M_33 Jelly"]
    opacity=body["pbrMetallicRoughness"]["baseColorFactor"][3]
    assert body["alphaMode"]=="BLEND" and abs(opacity-.432)<1e-6 and opacity==icons["gelAlpha"]
    assert sum(n["name"].startswith("CTRL_Progress") for n in doc["nodes"])==18
    assert icons["badges"]==18
    mi,= [i for i,m in enumerate(doc["materials"]) if m["name"]=="NoelMetalIcons"]
    m=doc["materials"][mi]
    for channel,ref in [("Noel_Badges",m["pbrMetallicRoughness"]["baseColorTexture"]),
                        ("Noel_Badges_Normal",m["normalTexture"])]:
        im=doc["images"][doc["textures"][ref["index"]]["source"]]
        buf=doc["bufferViews"][im["bufferView"]]
        start=28+header+buf.get("byteOffset",0)
        data=rig[start:start+buf["byteLength"]]
        assert im["name"]==channel and hashlib.sha256(data).hexdigest()==icons["maps"][channel]==sha(src/(channel+".png"))
        assert struct.unpack_from(">II",data,16)==(1774,887)
    cards=[p for obj in doc["meshes"] for p in obj["primitives"] if p["material"]==mi]
    assert len(cards)==18 and m["normalTexture"]["scale"]>0
    for card in cards:
        assert doc["accessors"][card["indices"]]["count"]==6
        assert all(doc["accessors"][card["attributes"][a]]["count"]==4 for a in ("NORMAL","TANGENT","POSITION","TEXCOORD_0"))
assert stats["ornaments"]==dict(bows=36,bells=18,holly=36,leaves=108,cords=36,links=72)
for layer in ("Core","Veil","Mist"):
    assert sha(selected/(layer+".png"))==sha(ASSETS/"noel"/("jet_"+layer.lower()+".png"))
assert sha(ROOT/"Art/JingleBell/HOYO-BooM.glb")==sha(ASSETS/"launcher/HOYO-BooM.glb")
with zipfile.ZipFile(APK) as z:
    assert z.testzip() is None
    verify_icons(z.read("assets/noel/Noel_Rig.glb"))
    assert hashlib.sha256(z.read("assets/crown/heads.onnx")).hexdigest()=="e9e89a5620b6e1eef42eaf8379580b8c97ede0f965b77896194010fc1a2d12db"
    assert all("lib/arm64-v8a/lib"+lib+".so" in z.namelist() for lib in ("onnxruntime","onnxruntime4j_jni"))
    assert z.read("assets/stratus/AirStratus.ttf")== (ASSETS/"stratus/AirStratus.ttf").read_bytes()
    assert hashlib.sha256(z.read("assets/stratus/LiquidLens.frag")).hexdigest()=="92c62c5f01194560b28ac5e2600185d36c7de05b799473766b8f0acebd33c2b0"
    entries=z.namelist()
    assert len(entries)==len(set(entries))
    assert not any(p.startswith(("assets/opening/","assets/blessings/")) for p in entries)
    expected={"Noel_Rig.glb","jet_b.bin","jet_core.png","jet_veil.png","jet_mist.png","jet_ground.png","jet_flux.png","led_lens.png","aurum.png"}
    if not preview:
        import honey_stream
        for name,content in honey_stream.extract(z.read("assets/noel/Noel_Rig.glb")).items():
            assert z.read("assets/noel/"+name)==content
            expected.add(name)
    assert {Path(k).name for k in entries if k.startswith("assets/noel/")}==expected
    assert z.read("assets/noel/jet_b.bin")[:4]==b"NJB2"
    count=0
    for folder in ("noel","launcher","volume04","props","winter"):
        for p in (ASSETS/folder).iterdir():
            if not p.is_file() or p.name.startswith("."):continue
            assert hashlib.sha256(z.read("assets/"+folder+"/"+p.name)).hexdigest()==sha(p),p
            count+=1
    for gift,(phrase,trail) in enumerate(zip(("金猪纳福","时来运转","旺火生财","甜到心头","大吉大利"),(2,11,1,6,4)),13):
        raw=z.read(f"assets/volume04/{gift}.glb")
        doc=json.loads(raw[20:20+struct.unpack_from("<I",raw,12)[0]])
        assert doc["asset"]["extras"]==dict(phrase=phrase,trail=trail)
        names={node["name"] for node in doc["nodes"]}
        assert all(f"Gold_{i}" in names and f"Tie_{i}" in names for i in range(4))
        assert len(doc["animations"])==1 and doc["animations"][0]["name"]=="Salute"
        assert len(doc["skins"][0]["joints"])<=63
    audio=0
    for p in (NOEL/"Audio/Cues").glob("*.wav"):
        expected=sha(p)
        assert expected==sha(ROOT/"app/src/main/res/raw"/("noel_"+p.name.lower()))
        audio+=1
    assert audio==11
    # Resource shrinking renames WAVs. Verify all sound contents by digest.
    import wave
    sources=ROOT/"app/src/main/res/raw"
    baked=ROOT/"app/src/audible"
    table=json.loads((baked/"masters.json").read_text())
    sounds=list((baked/"res/raw").glob("*.wav"))
    assert {f.name for f in sounds}==set(table)=={f.name for f in sources.glob("*.wav")}
    for f in sounds:
        entry=table[f.name]
        assert sha(sources/f.name)==entry["source"] and sha(f)==entry["master"],f
        assert entry["peak_db"]<=-2.49,f
    assert len(sounds)==59
    assert len({sha(f) for f in sounds})==59
    manifest={hashlib.sha256(z.read(f)).hexdigest() for f in entries if f.endswith(".wav")}
    assert manifest=={sha(f) for f in sounds}
    assert not any(f.lower().endswith(".mp3") for f in entries)
    for f in sounds:
        with wave.open(str(f)) as wav:
            assert (wav.getframerate(),wav.getnchannels(),wav.getsampwidth())==(48000,1,2)
            assert 2400<wav.getnframes()<48000*4
    audio=len(sounds)
tests=[ET.parse(f).getroot() for f in (ROOT/"app/build-local/test-results/testReleaseUnitTest").glob("TEST-*.xml")]
assert all(any(t.get("name").endswith(name) for t in tests) for name in ("NoelOpticsTest","NoelFootlightTest","NoelInteractionTest","StageLoadTest","NoelFlowTest","NoelWheelTest","LaserAimTest","CatalogueItemTest","GiftEffectsTest","GiftAudioTest"))
if not preview:assert any(t.get("name").endswith("NoelMarqueeTest") for t in tests)
for t in tests:assert all(int(t.get(k))==0 for k in ("skipped","errors","failures")),t.get("name")
digest=sha(APK)
assert (APK.parent/"SHA256.txt").read_text(encoding="utf-8-sig").split()[0].lower()==digest
report=dict(apk=APK.name,bytes=APK.stat().st_size,sha256=digest,assets=count,cues=audio,
            tests=sum(int(t.get("tests")) for t in tests),suites=len(tests),art=stats)
print(json.dumps(report,indent=2))
((APK.parent if preview else QA)/"release.json").write_text(json.dumps(report,indent=2)+"\n")
