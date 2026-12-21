"""Render release GLBs at their Kotlin attachment poses. Run from XmasSpace."""
from pathlib import Path
import sys,math,re,json,io,struct,subprocess
import numpy as np
from PIL import Image
sys.path[:0]=['output/FXVolume/deps','Tools/FXVolume']
from model import read_glb,rot
import moderngl as gl
root=Path("app/src/main/assets")
src=Path('app/src/main/java/com/hoyomax/xmasspace/spatial')
out=Path('output/Headwear/scale130')
out.mkdir(exist_ok=True,parents=True)
K=(src/'HeadCover.kt').read_text()
def constant(key):return float(re.search(key+r'=([-.\d]+)f',K)[1])
wear=constant('WEAR_SCALE')
center=np.array([0.,constant('CENTER_Y'),constant('CENTER_Z')])
fit={};crests={};dimensions={}
for row in re.findall(r'this\[\d+\] = HeadCover\((.+)\)',K):
    fields=row.split(',')
    a=list(map(float,[i.rstrip('f') for i in fields[:-1]]))
    fit[int(a[0])]=np.array(a[2:-1]),int(fields[-1],16)
    crests[int(a[0])]=a[-1]
rings=np.array([[float(x) for x in q.replace('f','').split(',')] for q in
                re.findall(r'Ring\(([^)]+)\)',(src/'HeadOccluder.kt').read_text())[1:]])
assert len(rings)==15
names=['hat_3','hat_4','hat_9','hat_10','pig','clock','coal','cookie','turkey']
keys=[2,3,8,9,13,14,15,16,17]
ctx=gl.create_standalone_context(require=430)
S=400
W=H=S*3
fb=ctx.simple_framebuffer((W,H),components=4)
ms=ctx.simple_framebuffer((W,H),components=4,samples=4)
prog=ctx.program(vertex_shader="""#version 430
uniform mat4 m,vp;
in vec3 v,n;in vec2 uv;
out vec3 norm,pos;
out vec2 st;
void main(){
    vec4 p=m*vec4(v,1);pos=p.xyz;norm=transpose(inverse(mat3(m)))*n;
    st=uv;gl_Position=vp*p;
}""",fragment_shader="""#version 430
in vec2 st;in vec3 norm,pos;out vec4 result;
uniform vec4 tint;uniform sampler2D img;uniform float shine;uniform int mode;
void main(){
    // Passthrough is below all virtual content, never a depth occluder.
    gl_FragDepth=(mode==1 || mode==4)?.9999:gl_FragCoord.z;
    if(mode>0 && mode!=4){result=vec4(mode==1?vec3(1,0,0):mode==2?vec3(0,1,0):vec3(0,0,1),1);return;}
    vec4 t=texture(img,st);
    vec3 albedo=pow(max(vec3(0),t.rgb),vec3(2.2))*tint.rgb;
    vec3 n=normalize(norm);vec3 eye=normalize(vec3(0,0,1.46)-pos);
    if(dot(n,eye)<0)n=-n;
    vec3 L=normalize(vec3(-.66,.89,.67));vec3 fill=normalize(vec3(.94,.39,.18));
    float h=max(dot(L,n),0.);float k=max(dot(fill,n),0.);
    vec3 H=normalize(eye+L);float spec=pow(max(dot(H,n),0.),42.)*.54+pow(max(dot(H,n),0.),130.)*.53;
    float edge=pow(1.-max(0.,dot(eye,n)),3.);
    vec3 diffuse=vec3(.37,.416,.495)+h*vec3(1.01,.90,.81)+k*vec3(.18,.25,.38);
    vec3 rgb=albedo*diffuse+shine*vec3(1.,.93,.84)*spec+edge*vec3(.13,.25,.36)*(.28+max(0.,n.y))+
        vec3(.18,.29,.42)*pow(max(0.,dot(n,normalize(vec3(.32,.6,-.59)))),4.);
    float a=tint.a*t.a;
    if(a<.99) {rgb+=edge*vec3(.14,.26,.34);a=clamp(a+.28*edge,.12,.97);}
    result=vec4(pow(max(rgb,vec3(0)),vec3(1./2.2)),a);
}""")
bg=ctx.program(vertex_shader="""#version 430
out vec2 p;void main(){p=vec2(gl_VertexID==1?3:-1,gl_VertexID==2?3:-1);gl_Position=vec4(p,0.,1.);}""",
fragment_shader="""#version 430
in vec2 p;out vec4 c;void main(){
  vec3 a=vec3(.049,.088,.137);vec3 b=vec3(.20,.339,.40);
  c=vec4(mix(a,b,.09+.68*exp(-1.26*dot(p,p))+.09*p.y),1.);
}""")
quad=ctx.vertex_array(bg,[])
blank=ctx.texture((1,1),4,bytes([255]*4))
def mat(x=(0,0,0),sc=(1,1,1),R=None):
    m=np.eye(4);m[:3,:3]=np.diag(sc) if R is None else R*sc;m[:3,3]=x
    return m
def color(hex):return tuple(((hex>>j&255)/255)**2 for j in (16,8,0))+(1.,)
def part(v,n,f,uv=None,tex=blank,tint=(1,1,1,1),shine=.1):
    if uv is None:uv=np.zeros((len(v),2))
    d=np.hstack((v,n,uv)).astype('f4')
    vao=ctx.vertex_array(prog,[(ctx.buffer(d.tobytes()),'3f 3f 2f','v','n','uv')],ctx.buffer(np.asarray(f,'u4').tobytes()))
    return (vao,tex,tuple(tint),shine)
def shape(rows,N,rear=0.):
    points=[];normals=[];faces=[]
    for i,(y,w,d,z) in enumerate(rows):
        phi=np.pi*i/(len(rows)-1)
        for j in range(N):
            x=math.cos(2*math.pi*j/N);a=math.sin(2*math.pi*j/N)
            front=constant('LINER_FACE') if rear else 1.
            jaw=max(-.144-y,0)*constant('LINER_JAW') if rear else 0.
            points.append([x*w,y,z+a*d*(1+rear if a<0 else front)+jaw]);normals.append([x*np.sin(phi),np.cos(phi),a*np.sin(phi)])
            b=i*N+j;c=i*N+((j+1)%N)
            if i>=len(rows)-1:continue
            if i>0:faces.append([b,c,b+N])
            if i<len(rows)-2:faces.append([c,c+N,b+N])
    return part(points,normals,faces,shine=.03)
skull=shape(rings,40)
liner=shape(rings,40,constant('LINER_REAR'))
orb=shape([(np.cos(phi),np.sin(phi),np.sin(phi),0.) for phi in np.linspace(0,np.pi,25)],48)
lining=mat((0,constant('LINER_DY'),constant('LINER_DZ')),[constant('LINER_'+a) for a in 'XYZ'])
def load(key,name):
    path=root/('winter' if key<12 else 'props')/(name+'.glb')
    g,read,sha=read_glb(path);raw=path.read_bytes()
    base=28+struct.unpack_from('<I',raw,12)[0]
    models=[];textures={};positions=[]
    def visit(idx,parent):
        node=g['nodes'][idx]
        tr=parent@mat(node.get('translation',[0]*3),node.get('scale',[1]*3),rot(node.get('rotation',[0,0,0,1])))
        if 'mesh' in node:
            for pr in g['meshes'][node['mesh']]['primitives']:
                att=pr['attributes'];m=g['materials'][pr['material']];pbr=m.get('pbrMetallicRoughness',{})
                tex=blank
                if 'baseColorTexture' in pbr:
                    j=g['textures'][pbr['baseColorTexture']['index']]['source']
                    if j not in textures:
                        info=g['bufferViews'][g['images'][j]['bufferView']]
                        p=base+info.get('byteOffset',0)
                        img=Image.open(io.BytesIO(raw[p:p+info['byteLength']])).convert('RGBA')
                        t=ctx.texture(img.size,4,img.tobytes());t.build_mipmaps()
                        textures[j]=t
                    tex=textures[j]
                tint=pbr.get('baseColorFactor',[1]*4)
                blend=m.get('alphaMode')=='BLEND'
                if blend and name=='clock':tint=[*tint[:3],.24]
                shine=.055+.34*(1-pbr.get('roughnessFactor',.73))**2+.12*pbr.get('metallicFactor',0)
                v=read(att['POSITION'])
                positions.append(v@tr[:3,:3].T+tr[:3,3])
                models.append((blend,tr,part(v,read(att['NORMAL']),read(pr['indices']),read(att['TEXCOORD_0']) if 'TEXCOORD_0' in att else None,tex,tint,shine)))
        for j in node.get('children',[]):visit(j,tr)
    for i in g['scenes'][g.get('scene',0)]['nodes']:visit(i,np.eye(4))
    a=fit[key][0]
    base_xyz=np.vstack(positions)*a[3:]+a[:3]
    worn_xyz=center+wear*(base_xyz-center)
    ratio=np.ptp(worn_xyz,axis=0)/np.ptp(base_xyz,axis=0)
    top=center[1]+wear*(crests[key]-center[1])
    gap=top-worn_xyz[:,1].max()
    dimensions[name]={'ratio_xyz':ratio.round(4).tolist(),'crest_margin_mm':round(float(gap*1000),2)}
    if '--audit' in sys.argv:
        assert np.allclose(ratio,1.30) and 0<=gap<.004, (name,ratio,gap)
    return sorted(models,key=lambda item:item[0])
models=[load(k,n) for k,n in zip(keys,names)]
def upload(name,m):prog[name].write(np.asarray(m.T,'f4').tobytes())
def draw(part,m,tint=None,mode=0):
    vao,tex,rgba,shine=part
    prog['mode'].value=mode;prog['tint'].value=tint or rgba;prog['shine'].value=shine
    tex.use();upload('m',m);vao.render()
def frame(yaw,pitch,check=False,side=0.,distance=1.46,multiplier=wear):
    target=fb if check else ms
    target.use();target.clear(.023,.048,.08,1)
    c,s=math.cos(yaw),math.sin(yaw);cp,sp=math.cos(pitch),math.sin(pitch)
    R=np.array([[c,s*sp,s*cp],[0,cp,-sp],[-s,c*sp,c*cp]])
    neck=np.array([0,-.115,0])
    h=mat(neck-R@neck,R=R)
    shell=h@mat(center*(1-multiplier),[multiplier]*3)
    for i,key in enumerate(keys):
        x,y,sz=(i%3)*S,(2-i//3)*S,S
        ctx.viewport=(x+3,y+3,sz-6,sz-6)
        if not check:
            ctx.disable(gl.DEPTH_TEST|gl.BLEND);quad.render(vertices=3)
        ctx.enable(gl.DEPTH_TEST)
        k=distance/(.46 if check else (.54 if i==0 else .42))
        vp=np.array([[k,0,0,0],[0,k,0,0],[0,0,-1.001,-.04002],[0,0,-1,0]])@mat((-side,.005 if i==0 else .065,-distance))
        upload('vp',vp)
        if not check:
            draw(orb,mat([0,-.299,-.033],[.079,.142,.078]),color(0x997864))
            draw(orb,mat([0,-.478,-.067],[.347,.183,.165]),color(0x23524f))
            draw(orb,mat([0,-.343,-.03],[.134,.071,.112]),color(0x17393e))
        draw(skull,h,color(0xa07861),1 if check else 4)
        a,tone=fit[key]
        draw(liner,shell@lining,color(tone),2 if check else 0)
        for blend,tr,geo in models[i]:
            if blend:
                if check:continue
                ctx.enable(gl.BLEND);ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
            draw(geo,shell@mat(a[:3],a[3:])@tr,mode=3 if check else 0)
        ctx.disable(gl.BLEND)
    if not check:ctx.copy_framebuffer(fb,ms)
    return fb.read(components=3)
def still(name,yaw,pitch,multiplier=wear):
    raw=frame(math.radians(yaw),math.radians(pitch),multiplier=multiplier)
    Image.frombytes('RGB',(W,H),raw,'raw','RGB',0,-1).save(out/name,quality=94)
still('previous.jpg',0,0,1.)
still('front.jpg',0,0)
still('angle.jpg',57,0)
def audit(distance):
    leak=np.zeros(9,int);maxliner=np.zeros(9,float);samples=0
    for a in range(-180,180,15):
        for p in (-26,0,26):
            for eye in [-.032,.032]:
                buf=frame(np.radians(a),np.radians(p),True,eye,distance)
                im=np.frombuffer(buf,'u1').reshape(3,S,3,S,3)[::-1]
                counts=(im==255).sum((1,3)).reshape(9,3)
                leak=np.maximum(leak,counts[:,0]);maxliner=np.maximum(maxliner,counts[:,1]/counts.sum(1))
                samples+=1
    report={'distance_m':distance,'views_per_asset':samples,'keys':keys,'max_exposed_proxy_pixels':leak.tolist(),'max_visible_lining_fraction':maxliner.round(3).tolist()}
    print(report)
    return report

if '--audit' in sys.argv:
    runs=[audit(d) for d in (.85,1.46,3.20,5.00)]
    report={'wear_scale':wear,'dimensions':dimensions,'center_m':center.tolist(),'assets':names,'angles_per_eye':72,'eye_separation_m':.064,'views':sum(x['views_per_asset'] for x in runs)*len(names),
            'note':'Desktop model projection using authored rest poses, fixed 3D head proxy, opaque surfaces only. No device tracking.',
            'runs':runs}
    (out/'audit.json').write_text(json.dumps(report,indent=2))
    assert all(max(r['max_exposed_proxy_pixels'])==0 for r in runs)
if '--video' in sys.argv:
    ff=sys.argv[sys.argv.index('--video')+1]
    proc=subprocess.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','pipe:','-vf','vflip','-pix_fmt','yuv420p','-vcodec','libx264','-crf','16','-movflags','+faststart',str(out/'covers.mp4')],stdin=subprocess.PIPE)
    for j in range(210):
        a=j/210*2*math.pi
        proc.stdin.write(frame(1.30*math.sin(a)**3,.23*math.sin(a*2)**3))
    proc.stdin.close()
    assert proc.wait()==0
