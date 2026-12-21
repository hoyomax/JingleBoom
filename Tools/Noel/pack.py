"""Package the interactive NOEL rig and B's animated exhaust, ground light and outlet. Source art is read only."""
from collections import Counter, defaultdict
from pathlib import Path
from copy import deepcopy
import hashlib, json, math, shutil, struct, sys
import numpy as np
import ornaments
import key_glass
import badges
import grip_materials

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/HatMotion"))
from model import read_glb, rot, affine

ART = ROOT / "Art/ClockworkSelector/Noel/Selected_B"
OUT = ROOT / "app/src/main/assets/noel"
QA = ROOT / "output/NoelSelector"
DECK = ROOT / "app/src/main/java/com/hoyomax/xmasspace/spatial/CatalogueItem.kt"
SIDES = ("L_Front", "L_Rear", "R_Front", "R_Rear")
LAYERS = ("Core", "Veil", "Mist")

def raw_view(g, data, idx):
    v = g["bufferViews"][idx]
    start = 28 + struct.unpack_from("<I", data, 12)[0] + v.get("byteOffset", 0)
    return data[start:start+v["byteLength"]]

def local(n):
    if "matrix" in n:
        return np.array(n["matrix"]).reshape(4,4).T
    return affine(rot(n.get("rotation",[0,0,0,1])) @ np.diag(n.get("scale",[1]*3)), n.get("translation",0))

def stats(g):
    draws = [g["meshes"][n["mesh"]] for n in g["nodes"] if "mesh" in n]
    prims = [p for m in draws for p in m["primitives"]]
    return dict(nodes=len(g["nodes"]), meshes=len(draws), primitives=len(prims),
                triangles=sum(g["accessors"][p["indices"]]["count"]//3 for p in prims))

def verify_nodes(g,packed=False):
    import re
    labels = re.findall(r'\(\d+, "(\d\d_\w+)"\)',DECK.read_text(encoding="utf8"))
    assert len(labels)==18 and not g.get("animations") and not g.get("skins")
    names=Counter(n["name"] for n in g["nodes"])
    controls = ["CTRL_Hover","CTRL_Drum_18","CTRL_Output","CTRL_Idler","CTRL_Crank","CTRL_Handle","CTRL_MedallionSwing"]
    for i,label in enumerate(labels):
        controls.extend(["CTRL_Press_"+label,("NoelLED_" if packed else "SM_Tracer_")+label[:2],
            {2:"CTRL_Progress",3:"CTRL_Progress_Clock"}.get(i,"CTRL_Progress_"+label[:2])])
        key = next(n for n in g["nodes"] if n["name"]=="CTRL_Press_"+label)
        a = math.radians((i-2)*20)
        assert np.allclose(key["translation"],[0,-math.sin(a)*.5382554,math.cos(a)*.5382554],atol=1e-5)
    controls.extend(["SM_Halo"]+["SM_Stream_"+str(i) for i in range(3)])
    for side in SIDES:
        controls.extend(s+side for s in ["CTRL_Pinch_","CTRL_Jet_","SM_Plume_","SM_Footlight_"])
    for c in controls:
        assert names[c]==1,c
    return set(controls+["CTRL_Brooch"])

class Rig:
    def __init__(self):
        self.src=ART/"Noel_Rig.glb"
        self.raw=self.src.read_bytes()
        g,self.read,self.digest=read_glb(self.src)
        self.orig=g
        self.keep=verify_nodes(g)
        self.doc=deepcopy(g)
        self.blob=bytearray()
        for k in ("nodes","meshes","accessors","bufferViews"):
            self.doc[k]=[]
        # Drop the old square light cards as well as the five externally animated textures.
        discard=set(i for i,img in enumerate(g["images"]) if img["name"] in ("B_Core","B_Veil","B_Mist","Ground_B","Flux_B","Track","Bulbs","Glaze"))
        assert len(discard)==8
        remap={}
        self.doc["images"]=[]
        for i,im in enumerate(g["images"]):
            if i in discard:continue
            remap[i]=len(remap)
            if im['name']=='Honey':
                im=dict(im,name='NoelAmberSyrup')
                v=self.write(key_glass.syrup_albedo())
            elif im['name']=='Noel_Cards':
                im=dict(im,name="Noel_Badges")
                v=self.write(badges.COLOR.read_bytes())
            else:v=self.write(raw_view(g,self.raw,im["bufferView"]))
            self.doc["images"].append({**im,"bufferView":v})
        textures=self.doc["textures"]
        tx={}
        self.doc["textures"]=[]
        for i,t in enumerate(textures):
            if t["source"] in remap:
                tx[i]=len(tx)
                self.doc["textures"].append({**t,"source":remap[t["source"]]})
        def ref(obj):
            if isinstance(obj,dict):
                for k,v in obj.items():
                    if k.endswith("Texture") and "index" in v:v["index"]=tx[v["index"]]
                    else:ref(v)
            elif isinstance(obj,list):
                for v in obj:ref(v)
        self.mats={}
        self.doc["materials"]=[]
        for i,m in enumerate(g["materials"]):
            if i in (24,25):continue
            if m["name"].startswith(("M_35 ","M_36 ","M_37 ","M_38 ","M_25 Outflow_B")):continue
            self.mats[i]=len(self.mats)
            new=deepcopy(m)
            if i==22:
                new.pop("emissiveTexture",None)
                new["pbrMetallicRoughness"].pop("baseColorTexture",None)
            ref(new)
            if i==22:
                new["emissiveFactor"]=[.015,.018,.02]
                new["pbrMetallicRoughness"].update(roughnessFactor=.042,baseColorFactor=[1,1,1,.32])
            if i==17:
                # Keep the separate meniscus and bubble glints at full strength.
                new["pbrMetallicRoughness"].update(baseColorFactor=[1,.95,.84,.72*.60],roughnessFactor=.048)
                new["emissiveFactor"]=[.26,.20,.07]
                new["extensions"]["KHR_materials_clearcoat"].update(clearcoatFactor=1,clearcoatRoughnessFactor=.065)
            if i==18:
                new["emissiveFactor"]=[1,.87,.52]
                new["extensions"]["KHR_materials_emissive_strength"]["emissiveStrength"]=1.86

            self.doc["materials"].append(new)
        self.batches=defaultdict(list)
        self.nodes=self.doc["nodes"]
        empty={n["name"] for n in g["nodes"] if "mesh" not in n}
        assert all("SM_Blue_skirt_"+s in empty for s in SIDES) and "SM_Dust" in empty
        self.plumes=0
        self.drum=None
        self.trim=ornaments.build(self)
        key_glass.crystal(self)
        self.strip=key_glass.strip(self)
        self.gel=key_glass.jelly(self)
        self.cards=badges.attach(self)
        self.wool=grip_materials.wool_material(self)

    def write(self, data, target=None):
        buf=dict(buffer=0,byteOffset=len(self.blob),byteLength=len(data))
        if target:buf["target"]=target
        self.blob.extend(data)
        self.blob.extend(b"\0"*(-len(self.blob)%4))
        self.doc["bufferViews"].append(buf)
        return len(self.doc["bufferViews"])-1

    def acc(self,data,pos=False):
        is_idx = data.ndim==1
        if is_idx:
            assert data.min()>=0 and data.max()<65536
        assert np.isfinite(data).all()
        view=self.write(data.astype("<u2" if is_idx else "<f4").tobytes(),34963 if is_idx else 34962)
        acc=dict(bufferView=view,componentType=5123 if is_idx else 5126,count=len(data),
                 type="SCALAR" if is_idx else "VEC"+str(data.shape[1]))
        if pos:acc.update(min=data.astype("f").min(0).tolist(),max=data.astype("f").max(0).tolist())
        self.doc["accessors"].append(acc)
        return len(self.doc["accessors"])-1

    def node(self,n,parent):
        i=len(self.nodes)
        self.nodes.append(n)
        if parent is not None:self.nodes[parent].setdefault("children",[]).append(i)
        return i

    def visit(self,idx,parent=None,basis=np.eye(4)):
        n=self.orig["nodes"][idx]
        name=n["name"]
        a=basis @ local(n)
        if name.startswith(("CTRL_Berry_","SM_Channel_","SM_Tracer_")):return
        if name.startswith("CTRL_Lanyard_"):
            assert parent==self.drum
            ornaments.station(self,n,a[:3,3])
            return
        if name in self.keep:
            assert np.allclose(basis,np.eye(4)),name
            parent=self.node({k:v for k,v in n.items() if k not in ("children","mesh","weights")},parent)
            if name=="CTRL_Drum_18":self.drum=parent
            a=np.eye(4)
        if name.startswith("CTRL_Press_"):
            key_glass.add_strip(self,parent,int(name.split("_")[2])-1)
        if name.startswith("CTRL_Progress"):
            # Fit the bulging honey between the label and the optical cover.
            self.nodes[parent]["mesh"]=self.gel
            self.nodes[parent]["scale"]=[1,1,1]
            self.nodes[parent]["translation"]=(rot(n.get("rotation",[0,0,0,1]))@key_glass.PIVOT).tolist()
            return
        if "mesh" in n:
            for p in self.orig["meshes"][n["mesh"]]["primitives"]:
                if name.startswith(("SM_Plume_","SM_Footlight_","SM_Stream_")):
                    self.plumes+=1
                    continue
                assert "targets" not in p and set(p["attributes"])=={"POSITION","NORMAL","TEXCOORD_0"}
                x,norm,uv=[self.read(p["attributes"][k]) for k in ("POSITION","NORMAL","TEXCOORD_0")]
                tri=self.read(p["indices"]).astype(int)
                assert tri.max()<len(x) and len(tri)%3==0
                if p["material"]==23:
                    assert np.allclose(a,np.eye(4))
                    uv=self.cards[int(name[3:5])-1]
                    x=badges.fit(x,uv)
                    theta=math.radians((int(name[3:5])-3)*20)
                    axis=np.array([0,-math.sin(theta),math.cos(theta)])
                    x+=(.001*key_glass.LABEL-x.mean(0)@axis)*axis
                rounded=key_glass.bevel(name,p["material"])
                if rounded is not None:x,norm,uv,tri=rounded
                mat=a[:3,:3]
                x=x@mat.T+a[:3,3]
                norm=norm@np.linalg.inv(mat)
                norm/=np.linalg.norm(norm,axis=1,keepdims=True)
                if np.linalg.det(mat)<0:tri=tri.reshape(-1,3)[:,::-1].ravel()
                slot=self.mats[p["material"]]
                if name=="SM_Crank_arm" and p["material"]==6:
                    slot=self.wool
                    uv=np.column_stack((uv[:,1],(x[:,0].max()-x[:,0])/np.ptp(x[:,0])))
                if name.startswith("SM_Barrel_") and p["material"]==26:
                    # Same Pine material also caps the barrel. Leave the cap intact.
                    tris=tri.reshape(-1,3)
                    assert len(x)==86
                    band=(tris<58).all(1)
                    assert band.sum()==56 and (tris[~band]>=58).all()
                    tex=np.column_stack(((1-uv[:58,1])*2,.134+uv[:58,0]*.192))
                    self.batches[parent,self.wool].append((x[:58],norm[:58],tex,tris[band].ravel()))
                    x,norm,uv,tri=x[58:],norm[58:],uv[58:],tris[~band].ravel()-58
                self.batches[parent,slot].append((x,norm,uv,tri))
        for c in n.get("children",[]):self.visit(c,parent,a)

    def save(self,path):
        self.doc["buffers"]=[dict(byteLength=len(self.blob))]
        payload=json.dumps(self.doc,separators=(",",":"),ensure_ascii=False).encode()
        payload+=b" "*(-len(payload)%4)
        raw=(struct.pack("<4sIII4s",b"glTF",2,28+len(payload)+len(self.blob),len(payload),b"JSON")
             +payload+struct.pack("<I4s",len(self.blob),b"BIN\0")+self.blob)
        path.write_bytes(raw)

    def build(self):
        root,=self.orig["scenes"][0]["nodes"]
        self.visit(root)
        self.node(dict(name="NoelHolly",mesh=ornaments.holly(self)),self.drum)
        assert self.plumes==19
        self.doc["scenes"][0]["nodes"]=[0]
        groups={}
        for (parent,mat),chunks in self.batches.items():
            key=parent
            if key not in groups:
                name="Batch_"+self.nodes[parent]["name"]
                mesh=dict(name=name,primitives=[])
                # Only controls with moving children need a separate render node.
                owner=parent
                if self.nodes[parent].get("children") or parent==self.drum:
                    owner=self.node(dict(name=name),parent)
                self.nodes[owner]["mesh"]=len(self.doc["meshes"])
                self.doc["meshes"].append(mesh)
                groups[key]=mesh
            attrs={k:self.acc(np.concatenate([c[i] for c in chunks]),i==0)
                   for i,k in enumerate(("POSITION","NORMAL","TEXCOORD_0"))}
            if mat==self.mats[23]:
                normals=np.concatenate([c[1] for c in chunks])
                t=np.array([1.,0.,0.])-normals*normals[:,0:1]
                t/=np.linalg.norm(t,axis=1,keepdims=True)
                attrs["TANGENT"]=self.acc(np.column_stack((t,-np.ones(len(t)))))
            offsets=np.cumsum([0]+[len(c[0]) for c in chunks[:-1]])
            indices=np.concatenate([c[3]+o for c,o in zip(chunks,offsets)])
            if mat==self.wool:
                points,ns,st=[np.concatenate([c[i] for c in chunks]) for i in range(3)]
                ids=indices.reshape(-1,3)
                a,b,c=points[ids].transpose(1,0,2)
                p,q,r=st[ids].transpose(1,0,2)
                u,v=q-p,r-p
                det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
                assert np.min(np.abs(det))>1e-9
                tw=[]
                for vector in (((b-a)*v[:,1:2]-(c-a)*u[:,1:2])/det[:,None],
                               ((c-a)*u[:,0:1]-(b-a)*v[:,0:1])/det[:,None]):
                    vec=np.zeros_like(ns)
                    for column in ids.T:np.add.at(vec,column,vector)
                    vec-=ns*np.sum(ns*vec,axis=1,keepdims=True)
                    tw.append(vec/np.linalg.norm(vec,axis=1,keepdims=True))
                sign=np.sign(np.sum(np.cross(ns,tw[0])*tw[1],axis=1))
                attrs["TANGENT"]=self.acc(np.column_stack([tw[0],sign]))
            prim=dict(attributes=attrs,indices=self.acc(indices),material=mat)
            groups[key]["primitives"].append(prim)
        path=QA/"Noel_Rig.glb"
        self.save(path)
        doc,read,digest=read_glb(path)
        verify_nodes(doc,packed=True)
        for prefix,count in (("NoelBow_",36),("NoelBell_",18),("NoelHolly",1),("NoelLeaf_",108),("NoelTie_",36),("NoelCord_",36),("SM_Channel_",0),("SM_Tracer_",0),("NoelLED_",18)):
            assert sum(n["name"].startswith(prefix) and "mesh" in n for n in doc["nodes"])==count
        assert not any(n["name"].startswith("CTRL_Lanyard_") for n in doc["nodes"])
        for m in doc["meshes"]:
            for prim in m["primitives"]:
                assert read(prim["indices"]).max()<len(read(prim["attributes"]["POSITION"]))
                assert np.allclose(np.linalg.norm(read(prim["attributes"]["NORMAL"]),axis=1),1,atol=.0001)
        return dict(removed_skirts=4,source=self.digest,packed=digest,before=stats(self.orig),rig=stats(doc))

class Grip(Rig):
    """Separate launcher accessory, in the authored receiver frame (+Z is player-left)."""
    def __init__(self):
        self.doc=dict(asset=dict(version="2.0"),scene=0,scenes=[dict(nodes=[])],
                      nodes=[],materials=[],meshes=[],accessors=[],bufferViews=[])
        self.nodes=self.doc["nodes"]
        self.blob=bytearray()

    def build(self):
        # Match SideGrip.kt. Keep the red plunger and pressure gauge unobstructed.
        brass,rim,recess=(.72,.32,.046),(1,.69,.22),(.19,.052,.008)
        import grip_materials
        def attach(name,index):
            self.doc["scenes"][0]["nodes"].append(self.node(dict(name=name,mesh=index),None))
        def piece(name,profile,metal,rough):
            mesh=ornaments.Surface()
            mesh.lathe([(-z,r,color) for z,r,color in profile],24)
            mesh.v=[(60+x,-55+z,-y) for x,y,z in mesh.v]
            attach(name,mesh.mesh(self,name,metal,rough,[.009,.004,.001]))
        piece("GripSocket",[(41,23,recess),(79,26,brass),(84,26,rim),(87,24,brass),
              (88,19,recess),(98,18,brass),(99,21,rim),(105,21,brass),(107,17,recess)],.72,.24)
        grip_materials.knit(self,attach)
        piece("GripPommel",[(208,16,recess),(209,18,brass),(211,19,rim),(213,19,brass),
              (214,17,recess),(216,17,recess),(217,19,brass),(219,20,rim),(221,20,brass),
              (223,18,rim),(223,15.5,brass),(220,15,recess)],.84,.205)
        grip_materials.jewel(self,attach)
        path=OUT.parent/"launcher/SideGrip.glb"
        self.save(path)
        g,read,digest=read_glb(path)
        assert stats(g)["meshes"]==5 and len(g["images"])==2
        return dict(sha256=digest,gripCenter=[.06,-.055,.158],**stats(g))


def bake_exhaust():
    from verify_B import verify,check_ground
    profile=verify(ART)
    ground=check_ground(ART)
    data,read,_=read_glb(ART/"Noel_Animated.glb")
    nodes={n["name"]:n for n in data["nodes"]}
    plume=next(i for i,n in enumerate(data["nodes"]) if n["name"]=="SM_Plume_L_Front")
    anim=data["animations"][0]
    channel=next(c for c in anim["channels"] if c["target"].get("node")==plume and c["target"]["path"]=="weights")
    samples=read(anim["samplers"][channel["sampler"]]["output"]).reshape(-1,2)
    assert np.allclose(samples[:60],samples[60:120])
    def parts(name):
        return data["meshes"][nodes[name]["mesh"]]["primitives"]
    def write_part(f,xyz,uv,ids,cols,rows,w,h):
        f.write(struct.pack(">ii",len(uv),len(ids)))
        f.write(ids.astype(">i4").tobytes())
        guard=np.array([1.5/w,1.5/h])
        tile=np.clip(uv,guard,1-guard)
        for i in range(60):
            positions=xyz[i]
            q=(tile+[i%cols,i//cols])/[cols,rows]
            # MeshModel uses bottom-left UVs (same convention as the AirHoops UI).
            q[:,1]=1-q[:,1]
            assert np.isfinite(positions).all() and np.isfinite(q).all()
            f.write(np.column_stack([positions,q]).astype(">f4").tobytes())
    path=QA/"jet_b.bin"
    with path.open("wb") as f:
        f.write(b"NJB2")
        exhaust=parts("SM_Plume_L_Front")
        assert len(exhaust)==3
        for j,prim in enumerate(exhaust):
            att=prim["attributes"]
            uv=read(att["TEXCOORD_0"])
            x=read(att["POSITION"])
            ids=read(prim["indices"])
            delta=[read(t["POSITION"]) for t in prim["targets"]]
            assert len(ids)==96 and len(x)<128 and ids.max()<len(x)
            xyz=x[None]+np.einsum("ij,jvw->ivw",samples[:60],delta)
            assert np.max(abs(xyz))<.56
            # Project one animated strip into a common camera-facing plane.
            # Keep the nozzle wide and the final, transparent rows tapered.
            assert xyz.shape==(60,36,3) and ids[:48].max()<18
            strip=xyz[:,:18].copy()
            axis=x[1,[0,2]]-x[0,[0,2]]
            axis/=np.linalg.norm(axis)
            strip[:,:,0]=(strip[:,:,[0,2]]@axis)*(1-.61*uv[None,:18,1]**2)
            strip[:,:,2]=j*.0003
            write_part(f,strip,uv[:18],ids[:48],10,6,192,320)
        # Selected_B already includes the wider footprint. Never scale it twice.
        pad,=parts("SM_Footlight_L_Front")
        p=read(pad["attributes"]["POSITION"])
        assert np.allclose(abs(p[:,[0,2]]),np.array([.30350223,.31300417])*ground["scale"],atol=1e-4)
        write_part(f,[p]*60,read(pad["attributes"]["TEXCOORD_0"]),read(pad["indices"]),10,6,192,192)
        # A single set of sixty normalized quads feeds all three fixed outlet sheets.
        # Bake their rest lengths, radii and rotations once, then advance only UVs.
        for j,phase in enumerate([0,21,43]):
            stream="SM_Stream_"+str(j)
            prim,=parts(stream)
            pos=read(prim["attributes"]["POSITION"])
            tex=read(prim["attributes"]["TEXCOORD_0"])
            assert np.allclose(tex,[[0,1],[1,1],[1,0],[0,0]])
            assert np.allclose(pos[:,0],tex[:,0]*pos[1,0],atol=1e-5)
            assert np.allclose(pos[:,1:],(1-2*tex[:,1:])*pos[3,1:],atol=1e-5)
            length=float(pos[1,0])
            radius=float(np.linalg.norm(pos[3,1:]))
            angle=math.atan2(pos[3,2],pos[3,1])
            assert 0<length<1 and 0<radius<.5
            f.write(struct.pack(">ifff",phase,length,radius,angle))
        quad=np.array([[0,-1,0],[1,-1,0],[1,1,0],[0,1,0]],dtype=float)
        write_part(f,[quad]*60,tex,read(prim["indices"]),6,10,384,192)
    for name,layer in zip(("core","veil","mist","ground","flux"),(*LAYERS,"Ground_B","Flux_B")):
        shutil.copyfile(ART/(layer+".png"),QA/("jet_"+name+".png"))
    return dict(B=profile,ground=ground,jet_bin=hashlib.sha256(path.read_bytes()).hexdigest())

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    QA.mkdir(parents=True,exist_ok=True)
    gel=Rig()
    report=gel.build()
    import cap_knit
    cap_knit.apply(QA/"Noel_Rig.glb",report,QA)
    report["grip"]=Grip().build()
    report.update(bake_exhaust())
    # 12 plume strips, four pools, three fixed outlet layers one halo per diode, plus both gold bursts at peak.
    # A single jelly mesh serves all eighteen keys. Only the charging one is enabled.
    jellyTris=sum(gel.doc["accessors"][p["indices"]]["count"]//3 for p in gel.doc["meshes"][gel.gel]["primitives"])
    report["runtime"]=dict(triangles=report["rig"]["triangles"]-17*jellyTris+192+8+6+18*key_glass.COUNT*2+2*(32+56),
                           primitives=report["rig"]["primitives"]-17*2+19+18+2)
    report["knitted"]={"crank":1,"nozzles":4}
    report["ornaments"]=dict(bows=36,bells=18,holly=36,leaves=108,cords=36,links=72)
    report["keys"]=dict(strips=18,ledColors=dict(key_glass.PALETTE),dust=dict(seam=32,bore=56),ledsPerKey=key_glass.COUNT,gelTriangles=jellyTris,badges=len(gel.cards),
                        gelAlpha=gel.doc["materials"][gel.mats[17]]["pbrMetallicRoughness"]["baseColorFactor"][3],
                        maps={f.stem:hashlib.sha256(f.read_bytes()).hexdigest()
                              for f in (badges.COLOR,badges.NORMAL)})
    assert report["runtime"]["triangles"]<=75000,report["runtime"]
    key_glass.lens_mask(OUT/"led_lens.png")
    key_glass.sand_mask(OUT/"aurum.png")
    import honey_stream
    honey_stream.contrast(QA/"Noel_Rig.glb",report)
    for name in ["Noel_Rig.glb","jet_b.bin","jet_core.png","jet_veil.png","jet_mist.png","jet_ground.png","jet_flux.png"]:
        shutil.copyfile(QA/name,OUT/name)
    honey_stream.bake(OUT)
    for wav in (ART.parent/"Audio/Cues").glob("*.wav"):
        shutil.copyfile(wav,ROOT/"app/src/main/res/raw"/("noel_"+wav.name.lower()))
    import master_sfx
    master_sfx.main()
    print(json.dumps(report,indent=2))
    (QA/"pack.json").write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":main()
