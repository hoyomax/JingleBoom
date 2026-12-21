"""Measure shared silhouette pixels in the desktop carousel replay, including transparent geometry."""
from pathlib import Path
import sys, json, math, numpy as np
sys.path[:0]=['output/FXVolume/deps','Tools/FXVolume']
from model import rot,read_glb
import moderngl as gl

out=Path('output/OpeningQA')
assets=Path('app/src/main/assets/opening')
rows=np.fromfile(out/'carousel.f32','<f4').reshape(432,18,10)
ctx=gl.create_standalone_context(require=430)
W,H=1280,720
fb=ctx.simple_framebuffer((W,H))
fb.use()
ctx.disable(gl.DEPTH_TEST|gl.BLEND|gl.CULL_FACE)
tex=ctx.texture((W,H),1,dtype='u4')
tex.bind_to_image(0,read=True,write=True)
prog=ctx.program(vertex_shader="""#version 430
uniform mat4 m;
in vec3 p;
void main(){gl_Position=m*vec4(p,1.);}""",fragment_shader="""#version 430
layout(r32ui,binding=0) uniform uimage2D mask;
uniform int id;
out vec4 color;
void main(){ imageAtomicOr(mask,ivec2(gl_FragCoord.xy),1u<<uint(id));color=vec4(0); }""")
models=[]
for i in range(18):
    g,read,_=read_glb(assets/f'mini/{i}.glb')
    parts=[]
    for pr in g['meshes'][0]['primitives']:
        v=read(pr['attributes']['POSITION']).astype('f4')
        idx=read(pr['indices']).astype('u4')
        parts.append(ctx.vertex_array(prog,[(ctx.buffer(v.tobytes()),'3f','p')],ctx.buffer(idx.tobytes())))
    models.append(parts)
pitch=math.radians(13)
cp,sp=math.cos(pitch),math.sin(pitch)
V=np.eye(4)
V[:3,:3]=[[1,0,0],[0,cp,-sp],[0,sp,cp]]
V[:3,3]=-V[:3,:3]@[0,1.6,0]
k=1/math.tan(math.radians(41))
vp=np.array([[k*H/W,0,0,0],[0,k,0,0],[0,0,-1.001,-.04002],[0,0,-1,0]])@V
blank=bytes(W*H*4)
ratios=[]
min_size=W*H
for j,frame in enumerate(rows):
    tex.write(blank)
    for i,p in enumerate(frame):
        m=np.eye(4)
        m[:3,:3]=rot(p[3:7])*p[7:]
        m[:3,3]=p[:3]
        prog['m'].write((vp@m).T.astype('f4').tobytes())
        prog['id'].value=i
        for part in models[i]:
            part.render()
    ctx.memory_barrier()
    bits=np.frombuffer(tex.read(),np.uint32).reshape(H,W)
    assert not bits[[0,-1],:].any() and not bits[:,[0,-1]].any(),j
    nonzero=bits[bits!=0]
    multi=nonzero[(nonzero & (nonzero-1))!=0]
    row=[]
    for i in range(18):
        n=np.count_nonzero(nonzero & (1<<i))
        assert n>0,(i,j)
        min_size=min(min_size,n)
        row.append(np.count_nonzero(multi & (1<<i))/n)
    ratios.append(row)
r=np.array(ratios)
assert r.max()<1
def summary(step):
    a=r[::step]
    f,i=np.unravel_index(a.argmax(),a.shape)
    return dict(samples=len(a),shared_frames=int((a.max(axis=1)>0).sum()),max_shared_fraction=float(a.max()),
                worst_frame=int(f*step),item=int(i),by_item=a.max(axis=0).round(5).tolist())
data=dict(size=[W,H],down_deg=13,min_silhouette_pixels=int(min_size),all_frames=summary(1),stops=summary(36),initial_max=float(r[0].max()))
print(data)
(out/'visibility.json').write_text(json.dumps(data,indent=2))
