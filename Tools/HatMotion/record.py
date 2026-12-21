"""Offscreen 1080p30 recording. Run run.py first. --proof draws critical frames only."""
import sys
sys.dont_write_bytecode=True
import io
import json
import os
from pathlib import Path
import subprocess
import time
import numpy as np
from PIL import Image
from model import ROOT, OUT, Hat, load_trace, head, affine, read_glb, N
sys.path.insert(0,str(ROOT/'output/HatLab/_work/lib'))
import moderngl as gl
import cast
import shaders
from liner import lining
from stage import W,H,camera,lighting,screen_sample,backdrop,overlay,LIGHT


def write(uniform, mat):
    uniform.write(np.ascontiguousarray(mat.T,'f').tobytes())


class Geometry:
    def __init__(self, studio, vertices, faces, material=None):
        self.studio=studio
        self.mat=material
        if vertices.shape[1]==9:
            vertices=np.column_stack((vertices,np.zeros((len(vertices),2)))).astype('f')
        self.data=vertices
        self.vb=studio.ctx.buffer(vertices)
        self.ib=studio.ctx.buffer(faces.astype('u4'))
        self.va=studio.ctx.vertex_array(studio.main,[(self.vb,'3f 3f 3f 2f','p','n','colour','uv')],self.ib)
        self.depth=studio.ctx.vertex_array(studio.depth,[(self.vb,'3f 32x','p')],self.ib)
        self.transparent=bool(material and material['glass'])
        self.obj=np.eye(4)

    def release(self):
        for item in [self.va,self.depth,self.vb,self.ib]:
            item.release()

    def draw(self,shadow=False):
        if shadow:
            if not self.transparent:
                write(self.studio.depth['obj'],self.obj)
                self.depth.render()
        else:
            pg=self.studio.main
            write(pg['obj'],self.obj)
            mat=self.mat or self.studio.plain
            for k,v in mat.items():
                if k=='textures':
                    for slot,texture in v.items():
                        texture.use(slot)
                else:
                    pg[k].value=v
            self.va.render()


class Costume:
    def __init__(self, studio, hat, skin, world, nose):
        self.parts=[]
        self.textures={}
        self.world=world
        self.local=hat.deform(skin,nose)
        g,read,sha=read_glb(hat.path)
        assert sha==hat.sha
        file=hat.path.read_bytes()
        data=memoryview(file)[28+int.from_bytes(file[12:16],'little'):]
        def texture(tex):
            key=tex['index']
            if key not in self.textures:
                im=g['images'][g['textures'][key]['source']]
                view=g['bufferViews'][im['bufferView']]
                off=view.get('byteOffset',0)
                pic=Image.open(io.BytesIO(data[off:off+view['byteLength']])).convert('RGBA')
                t=studio.ctx.texture(pic.size,4,pic.tobytes())
                t.build_mipmaps()
                t.anisotropy=4.
                self.textures[key]=t
            return self.textures[key]
        self.normals=[]
        morph_normals=[]
        start=0
        for node in g['nodes']:
            if 'mesh' not in node:
                continue
            for prim in g['meshes'][node['mesh']]['primitives']:
                attr=prim['attributes']
                n=read(attr['NORMAL'])
                self.normals.append(n)
                count=len(n)
                if 'targets' in prim:
                    sm=g['animations'][0]['samplers'][0]
                    t=read(sm['input'])
                    vals=read(sm['output']).reshape(len(t),-1)
                    for target,w in zip(prim['targets'],vals.T):
                        if 'NORMAL' not in target:
                            continue
                        delta=read(target['NORMAL'])
                        ids=np.flatnonzero(np.any(delta,1))
                        if len(ids):
                            morph_normals.append((start+ids,np.interp(np.arange(N)/90%t[-1],t,w),delta[ids]))
                uv=read(attr['TEXCOORD_0']) if 'TEXCOORD_0' in attr else np.zeros((count,2))
                vertices=np.column_stack((np.zeros((count,6)),np.ones((count,3)),uv)).astype('f')
                ma=g['materials'][prim['material']]
                pbr=ma.get('pbrMetallicRoughness',{})
                maps=[pbr.get('baseColorTexture'),pbr.get('metallicRoughnessTexture'),
                      ma.get('normalTexture'),ma.get('emissiveTexture')]
                tx={k:texture(v) for k,v in enumerate(maps) if v}
                em=ma.get('extensions',{}).get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1.)
                mat=dict(factor=tuple(pbr.get('baseColorFactor',[1,1,1,1])),
                         roughness=pbr.get('roughnessFactor',1.),metallic=pbr.get('metallicFactor',1.),
                         emission=tuple(x*em for x in ma.get('emissiveFactor',[0,0,0])),
                         normalScale=ma.get('normalTexture',{}).get('scale',1.),
                         cutoff=ma.get('alphaCutoff',.5) if ma.get('alphaMode')=='MASK' else 0.,
                         glass=float(ma.get('alphaMode')=='BLEND'),maps=sum(1<<k for k in tx),textures=tx)
                part=Geometry(studio,vertices,read(prim['indices']),mat)
                if hat.i==6 and 'MAT_IcePrism' in hat.mat:
                    # Resolve the core before its outer shell and the screen-printed
                    # graduation before glass. Respect the actual alpha of the atlas.
                    part.glass_order={'MAT_IceCore':1,'MAT_ThermoReadout':2,'MAT_ThermoGlass':3,
                                      'MAT_IcePrism':4,'MAT_IceGlint':5}.get(ma['name'],0)
                    if part.transparent:
                        mat['glass']=.45 if ma['name']!='MAT_ThermoReadout' else .01
                self.parts.append(part)
                start+=count
        # Normals include per-target deltas. Do not synthesize blink timing.
        rest=np.vstack(self.normals)
        w=hat.w[:,hat.order].astype('f')
        base=(rest[:,None,:]*w[:,:,None]).reshape(len(w),36)
        pal=skin[:,:,:3,:3].transpose(0,2,1,3).reshape(-1,36)
        self.normals=(pal@base.T).reshape(N,3,len(w)).transpose(0,2,1).copy()
        def update(ids,dp):
            for j in np.where(w[ids].max(0)>0)[0]:
                self.normals[:,ids]+=(dp@skin[:,j,:3,:3].transpose(0,2,1))*w[ids,j,None]
        for ids,weights,d in morph_normals:
            update(ids,weights[:,None,None]*d)
        if hasattr(hat,'look'):
            ids,weights,d=hat.look
            update(ids,np.einsum('fk,kvj->fvj',weights,d))
        if hat.ruby.any():
            nr=rest[hat.ruby]
            update(hat.ruby,nr@np.linalg.inv(nose[:,:3,:3])-nr)
        self.liner=None
        extra=lining(hat.i)
        if extra is not None:
            self.liner=Geometry(studio,*extra)
            self.base=world@skin[:,int(np.where(hat.order==0)[0][0])]

    def frame(self,j):
        a=0
        for part in self.parts:
            b=a+len(part.data)
            part.data[:,:3]=self.local[j,a:b]
            part.data[:,3:6]=self.normals[j,a:b]
            part.obj=self.world[j]
            part.vb.write(part.data)
            a=b
        if self.liner is not None:
            self.liner.obj=self.base[j]
            return [*self.parts,self.liner]
        return self.parts

    def close(self):
        if self.liner is not None:
            self.liner.release()
        for obj in self.parts+list(self.textures.values()):
            obj.release()


class Studio:
    plain=dict(factor=(1.,1.,1.,1.),maps=0,cutoff=0.,metallic=0.,roughness=.64,
               emission=(0.,0.,0.),normalScale=0.,glass=0.)

    def __init__(self):
        c=self.ctx=gl.create_standalone_context(require=330)
        print(c.info['GL_RENDERER'],flush=True)
        self.main=c.program(vertex_shader=shaders.VERT,fragment_shader=shaders.FRAG)
        self.depth=c.program(vertex_shader=shaders.DEPTH,fragment_shader='#version 330\nvoid main(){}')
        self.img=c.program(vertex_shader=shaders.QUAD,fragment_shader=shaders.IMAGE)
        self.quad=c.vertex_array(self.img,[])
        self.shadow_map=c.depth_texture((2048,2048))
        self.shadow_map.repeat_x=self.shadow_map.repeat_y=False
        self.shadow=c.framebuffer(depth_attachment=self.shadow_map)
        self.ms=c.simple_framebuffer((W,H),components=4,samples=4)
        self.final=c.simple_framebuffer((W,H),components=4)
        self.spruce=c.texture((W,H),3,backdrop().tobytes())
        self.spruce.repeat_x=self.spruce.repeat_y=False
        self.title=c.texture((W,H),4)
        self.key=None
        self.actor=Geometry(self,*cast.face())
        self.coat=Geometry(self,*cast.body())
        self.glove=None
        self.gap=None
        self.main['source'].value=tuple(LIGHT)
        self.img['img'].value=5
        for j,name in enumerate(['albedo','orm','normalMap','glowMap','depth']):
            self.main[name].value=j
        self.shadow_map.use(4)
        write(self.depth['vp'],lighting())
        write(self.main['lightvp'],lighting())
        c.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA

    def draw(self,i,j,h,Hpose,costume):
        c=self.ctx
        row=h[j]
        eye,vp=camera(row[0],i)
        if i==8 and getattr(self,'bend_margin',False):
            vp[1]-=.19*vp[3]
        write(self.main['vp'],vp)
        self.main['eye'].value=tuple(eye)
        self.actor.obj=Hpose[j]
        body=Hpose[j].copy()
        body[:3,:3]=.85*np.eye(3)+.15*body[:3,:3]
        body[:3,3]+=.68*(Hpose[j,:3,:3]-np.eye(3))@np.array([0,-.152,0])
        self.coat.obj=body
        objs=[self.coat,self.actor,*costume.frame(j)]
        if j<183:
            gap=round(row[11]*1000,3)
            if gap!=self.gap:
                if self.glove:
                    self.glove.release()
                self.glove=Geometry(self,*cast.hand(gap))
                self.gap=gap
            self.glove.obj=affine(np.eye(3),row[8:11])
            objs.append(self.glove)
        return self.composite(i,j,h,objs,eye,vp)

    def composite(self,i,j,h,objs,eye,vp,title=None,key=None):
        c=self.ctx
        row=h[j]
        self.shadow.use()
        self.shadow.clear(depth=1.)
        c.enable_only(gl.DEPTH_TEST)
        for obj in objs:
            obj.draw(True)
        self.ms.use()
        self.ms.clear(.03,.12,.22,1.,depth=1)
        c.enable_only(0)
        self.img['offset'].value=(.034*(eye[0]-.035),.012*(eye[2]-.125))
        self.spruce.use(5)
        self.quad.render(vertices=3)
        c.enable_only(gl.DEPTH_TEST)
        for obj in objs:
            if not obj.transparent:
                obj.draw()
        c.enable(gl.BLEND)
        for obj in sorted((o for o in objs if o.transparent),key=lambda o:getattr(o,'glass_order',0)):
            obj.draw()
        c.disable(gl.DEPTH_TEST)
        stage=int(row[16]) if j<202 else 4
        key=(i,stage) if key is None else key
        if key!=self.key:
            self.title.write((overlay(i,stage) if title is None else title()).tobytes())
            self.key=key
        self.img['offset'].value=(0.,0.)
        self.title.use(5)
        self.quad.render(vertices=3)
        c.copy_framebuffer(self.final,self.ms)
        return self.final.read(components=3,alignment=1),vp


def ffmpeg():
    return str(max((Path(os.environ['LOCALAPPDATA'])/'Programs/Flova/resources/bundled-tools/win32-x64/ffmpeg').glob('*/ffmpeg.exe')))


def main():
    proof='--proof' in sys.argv
    styles=[int(x) for x in sys.argv[1:] if x.isdigit()] or list(range(1,13))
    if not proof:
        assert styles==list(range(1,13))
    s=Studio()
    start=time.monotonic()
    trace=load_trace()
    with np.load(OUT/'poses.npz') as z:
        sk,w,n=z['skin'],z['world'],z['nose']
    info=json.loads((OUT/'sources.json').read_text(encoding='utf8'))['hats']
    screen=np.zeros((12,180,3),'f')
    temp=OUT/'preview.tmp.mp4'
    if not proof:
        cmd=[ffmpeg(),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r','30','-i','pipe:0','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
             '-an','-c:v','libx264','-preset','veryfast','-crf','15','-g','60','-threads','10',
             '-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-movflags','+faststart',str(temp)]
        film=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for i in styles:
        idx=i-1
        h=trace[idx]
        Hpose=head(h)
        m=Hat(i)
        if info[idx]['sha256']!=m.sha:
            raise RuntimeError(f'Asset changed: {m.path}. Rerun run.py before recording.')
        suit=Costume(s,m,sk[idx],w[idx],n[idx])
        frames=[0,21,35,43,49,61,79,94,112,158] if proof else range(180)
        for f in frames:
            j=f*3
            buf,vp=s.draw(i,j,h,Hpose,suit)
            screen[idx,f]=screen_sample(h[j],m,w[idx,j],vp,suit.local[j])
            if not proof:
                film.stdin.write(buf)
            if proof or f==112:
                im=Image.frombytes('RGB',(W,H),buf).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                im.save(OUT/f'frame_{i:02d}_{f:03d}.jpg',quality=95,subsampling=0)
        suit.close()
        print(i, 'elapsed',round(time.monotonic()-start,1),flush=True)
    if not proof:
        film.stdin.close()
        if film.wait()!=0:
            raise RuntimeError('ffmpeg encoding failed')
        assert np.isfinite(screen).all() and (screen[:,:,2]>0).all()
        np.save(OUT/'screen.npy',screen)
        temp.replace(OUT/'HatMotion_72s.mp4')


if __name__=='__main__':
    main()
