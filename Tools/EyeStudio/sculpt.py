"""Build spherical eyes with independent curved lid shells over the original skin."""
import bpy,bmesh,math, numpy as np
from mathutils import Vector
from survey import parts
from expressions import DESIGN,CUES
from measure import OLD,basis
from surfaces import eye_material,finish
def axes(code,spec):
    c,h,v,f,w=basis(code)
    x,z,y,rx,rz,ry,yaw,roll,_,_=spec
    cx=c+h*x+v*z+f*y
    yaw=math.radians(yaw);roll=math.radians(roll)
    side=h*math.cos(yaw)-f*math.sin(yaw)
    return cx,side*math.cos(roll)+v*math.sin(roll),v*math.cos(roll)-side*math.sin(roll),f*math.cos(yaw)+h*math.sin(yaw)
def make(o,i,folder):
    finish(o,i)
    groups=DESIGN[i]
    if not groups:return {}
    if i==2:
        from mouth import rebuild
        rebuild(o,folder)
    mat,tiles=eye_material(groups,folder)
    me=o.data
    if me.shape_keys:raise RuntimeError('unexpected existing facial animation')
    me.materials.append(mat);slot=len(me.materials)-1
    bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
    uv=bm.loops.layers.uv.active
    skin=bm.verts.layers.deform.verify()
    islands=list(parts(me))
    old={min(g):[bm.verts[j] for j in g] for g in islands if (len(g)==200 if i==2 else min(g) in OLD.get(i,[]))}
    if i==2:
        assert len(old)==2
        protected=set(j for g in islands if len(g)==97 for j in g)
    kill=[v for g in old.values() for v in g]
    oldgroups=[old[key] for key in sorted(old)]
    retired=set(kill)
    all_orig=[v for v in bm.verts if v not in retired]
    changed=0
    if i==2:
        # Recess the remnant between the two old eye sockets, underneath
        # the existing separate carrot. Do not touch the carrot itself.
        for v in all_orig:
            if v.index<1680 or v.index in protected:continue
            x,y,z=v.co*1000
            if -17<x<14 and 272<z<295 and y< -81:
                v.co.y=(-81.25+.045*(y+81))*.001
                changed+=1
    channels=[];influences=[]
    for gidx,(code,lid,line,sty,r,upper,lower,specs) in enumerate(groups):
        channels.append([])
        for idx,spec in enumerate(specs):
            which=gidx*2+idx
            center,right,up,toward=axes(code,spec)
            rx,rz,ry=spec[3:6]
            sx,sy,total=tiles[which]
            if which<len(oldgroups):
                near=oldgroups[which]
            else:
                near=sorted(all_orig,key=lambda v:(v.co*1000-center).length_squared)[:6]
            weights={}
            for v in near:
                for j,val in v[skin].items(): weights[j]=weights.get(j,0)+val
            weights=sorted(weights.items(),key=lambda p:-p[1])[:4]
            total_w=sum(w for _,w in weights)
            assert total_w>.00001
            weights={j:w/total_w for j,w in weights if w>0}
            influences.append({o.vertex_groups[j].name:round(w,4) for j,w in weights.items()})
            # Recess only the exposed original eye patch, preserve the face and accessory silhouettes.
            for v in all_orig:
                if i==2 and (v.index in protected or v.co.z<.281):continue
                d=v.co*1000-center;u=d.dot(right)/rx;t=d.dot(up)/rz;y=d.dot(toward)/ry
                if u*u+t*t>(1.19 if code in [2,4,9,10,11,19] else 1.015) or y<-.44 or y>1.95:continue
                if i==6 and t>.79:continue
                bound=.69*math.sqrt(max(0,1-u*u-t*t))-.135
                if y>bound:
                    v.co-=toward*(ry*(y-bound)*.001);changed+=1
            # Keep an unscaled eyeball beneath two sliding shell meshes. Eyelid folds
            # follow three in-between shapes so they never cut through the globe on a blink.
            def point(x,a,size):
                k=math.sqrt(max(0,1-x*x))
                return (center+right*(rx*x*size)+up*(rz*k*math.sin(a)*size)+toward*(ry*k*math.cos(a)*size))*.001
            def vertex(co):
                v=bm.verts.new(co)
                for j,w in weights.items():v[skin][j]=w
                return v
            def grid(rows,cols,fn,moving=False,invert=False):
                prev=None
                for j in range(rows+1):
                    line=[]
                    for k in range(cols+1):
                        x=math.sin((k/cols-.5)*math.pi)
                        co,u,v=fn(x,j,0)
                        if (k==0 or k==cols) and prev and (not moving or (prev[k][0].co-co).length<1e-8):
                            new=prev[k][0]
                        else:
                            new=vertex(co)
                            if moving:channels[gidx].append((new,[fn(x,j,b/3)[0] for b in (1,2,3)]))
                        line.append((new,((sx+u)/1024,(sy+v)/total)))
                    if prev:
                        for k in range(cols):
                            pts=[prev[k],prev[k+1],line[k+1],line[k]]
                            if invert:pts.reverse()
                            d=dict(pts)
                            if len(d)<3:continue
                            face=bm.faces.new(list(d));face.smooth=True;face.material_index=slot
                            for loop in face.loops:loop[uv].uv=d[loop.vert]
                    prev=line
            detail=14 if rx>=9 else 12
            lat=10 if rx>=9 else 8
            def ball(x,j,_):
                a=(j/lat-.5)*math.pi
                y=math.sqrt(max(0,1-x*x))*math.sin(a)
                return point(x,a,1),256+242*x,256+242*y
            grid(lat,detail,ball)
            for top,opening in ((True,upper),(False,lower)):
                sign=1 if top else -1
                # Three narrow rolled edge bands and a skirt buried in the socket.
                def shell(x,j,b):
                    a0=opening*(1-.13*x*x)
                    if code in (3,8) and top:a0-=.08*x*x
                    closed=sign*(-.13+.18*x*x)-.022
                    a=(1-b)*a0+b*closed
                    strip=[(a,1.042,.07),(a+.046,1.080,.135),(a+.10,1.085,.34)]
                    for p in [.26,.51,.76,1.]:
                        strip.append((a+.10+(1.72-a)*p,1.075-.036*p,.39+.54*p))
                    strip.append((2.39,.90,.965))
                    angle,scale,col=strip[j]
                    scale=1+(.54+.46*(1-x*x))*(scale-1)
                    if abs(x)>.9999:scale=1.039
                    return point(x,angle*sign,scale),256+240*x,512+col*128
                grid(7,detail,shell,True,not top)
            # Rolled socket skirting joins each lid to the original face. Its outer
            # lip sits behind the arc, concealing the edge of the baked pupil.
            if code in [2,4,5,9,10,11,19]:
                prev=None
                size={2:1.09,4:1.12,5:1.08,9:1.17,10:1.15,11:1.14,19:1.10}[code]
                for radius,z,col in [(.88,.26,.7),(1.029,.288,.78),(size,.09,.56),(size+.02,-.40,.86)]:
                    ring=[]
                    for j in range(24):
                        phi=math.tau*j/24
                        p=center+right*(math.cos(phi)*rx*radius)+up*(math.sin(phi)*rz*radius)+toward*(z*ry)
                        ring.append((vertex(p*.001),((sx+256)/1024,(sy+512+col*128)/total)))
                    if prev:
                        for j in range(24):
                            k=(j+1)%24
                            pts=dict([prev[j],ring[j],ring[k],prev[k]])
                            face=bm.faces.new(list(pts));face.smooth=True;face.material_index=slot
                            for loop in face.loops:loop[uv].uv=pts[loop.vert]
                    prev=ring
    bmesh.ops.delete(bm,geom=kill,context='VERTS')
    bm.verts.index_update()
    paths=[[(v.index,vs) for v,vs in c] for c in channels]
    bm.normal_update();bm.to_mesh(me);bm.free();me.update()
    o.shape_key_add(name='Basis',from_mix=False)
    sc=bpy.context.scene;sc.render.fps=30;sc.render.fps_base=1;sc.frame_start=1;sc.frame_end=120
    for gidx,data in enumerate(paths):
        keys=[]
        for m in range(3):
            key=o.shape_key_add(name=f'Blink_{gidx+1}_{m+1}of3',from_mix=False)
            for v,poses in data:key.data[v].co=poses[m]
            keys.append(key)
        seq={1:0,121:0}
        for c in CUES[i][gidx]:
            if i==3:curve=[(-9,0),(-7,.045),(-3,.56),(-1,1),(3,1),(5,.87),(11,.12),(16,0)]
            else:curve=[(-4,0),(-3,.09),(-2,.44),(-1,.86),(0,1),(1,1),(2,.79),(3,.44),(4,.18),(5,.047),(7,0)]
            for fr,a in curve:seq[c+fr]=a
        for f,b in sorted(seq.items()):
            for q,key in enumerate(keys):
                key.value=max(0,1-abs(b*3-(q+1)));key.keyframe_insert(data_path='value',frame=f)
    anim=me.shape_keys.animation_data;action=anim.action
    action.name=f'AN_{i:02d}_Blink'
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:k.interpolation='LINEAR'
    track=anim.nla_tracks.new();track.name='Blink';anim.action=None
    track.strips.new('Blink',1,action)
    sc.frame_set(1)
    return dict(eyes=len(tiles), removed_eye_vertices=len(kill),socket_vertices=changed,weights=influences,cues=CUES[i],action=action.name)

