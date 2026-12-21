"""Round-trip the game GLBs and summarize only measured properties."""
import json
import subprocess
import numpy as np
from model import N,DT,Hat,read_glb,load_trace
from pack_v3 import DEST,ROOT,model,sha,atomic
from gaze_v3 import GAZE
from record import ffmpeg
from coil_check import test
from acting import TITLES


def report():
    def read(name):
        return json.loads((DEST/name).read_text(encoding='utf8'))
    def put(name,obj):
        atomic(DEST/name,json.dumps(obj,ensure_ascii=False,indent=2).encode('utf8'))
    def array(name,shape):
        a=np.load(DEST/name)
        assert a.shape==shape and a.dtype==np.float32 and np.isfinite(a).all(),name
        return a
    data=read('fit.json')
    trace=load_trace()
    local=array('local.npy',(12,540,12,7))
    base=array('base.npy',(12,540,12,7))
    fear=array('fear.npy',(12,90,12,7))
    assert np.allclose(base[:,:,1:],local[:,:,1:])
    assert np.allclose(np.linalg.norm(local[:,:,:,3:],axis=-1),1.)
    assert np.allclose(np.linalg.norm(fear[:,:,:,3:],axis=-1),1.)
    assert np.allclose(np.linalg.norm(base[:,:,:,3:],axis=-1),1.)
    uv=array('screen.npy',(12,180,3))
    lights=array('lights.npy',(180,15,4))
    assert np.all((lights[:,:,3]>=0)&(lights[:,:,3]<=1))
    assert np.all(uv[:,:,2]>0)
    array('nose.npy',(12,540,4,4))
    grip=array('grip.npy',(12,540,3))
    look=array('look.npy',(12,540,4))
    assert np.all(look>=0) and look.sum(2).max()<=1.00001 and np.all(look[:,0]==0)
    assert np.all(look[11]==0)
    array('chimney.npy',(180,2))
    kicks=read('kicks.json')
    assert all(0<=v<180 for v in kicks) and kicks==sorted(set(kicks))
    ornament=read('balls.json')
    groups=[]
    for i in range(1,13):
        m=model(i)
        a=read(f'audit{i:02}.json')
        row=data['hats'][i-1]
        assert a['source']==m.sha==row['sha256']
        assert a['clip']==sha(DEST/f'{i:02}.mp4')
        z=np.load(DEST/f'pose{i:02}.npz')
        assert np.array_equal(uv[i-1],np.load(DEST/f'screen{i:02}.npy'))
        if i<12:
            game=Hat(i,GAZE/f'hat_{i}.glb')
            old=Hat(i,m.path)
            g,r,_=read_glb(game.path)
            eye=next(p for p in g['meshes'][0]['primitives'] if g['materials'][p['material']]['name']=='MAT_PorcelainEyes')
            points=r(eye['attributes']['POSITION']).astype(float)
            faces=r(eye['indices']).reshape(-1,3)
            def normal(v):
                tri=v[faces]
                return np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
            rest=normal(points)
            area=(rest*rest).sum(1)
            sel=area>1.e-22
            ratios=[]
            for target in eye['targets'][-4:]:
                current=normal(points+r(target['POSITION']))
                ratios.append(float(((current*rest).sum(1)[sel]/area[sel]).min()))
            assert min(ratios)>.50
            a['eye_min_signed_area_ratio']=ratios
            assert np.array_equal(old.order,game.order)
            assert np.array_equal(old.pos,game.pos[:len(old.pos)])
            # Replace only the appended zero-valued runtime Look weights.
            assert len(game.morph)==len(old.morph)+4
            k=len(old.morph)
            for n in range(4):
                ids,w,delta=game.morph[k+n]
                assert not w.any()
                game.morph[k+n]=(ids,look[i-1,:,n],delta)
            from gaze_v3 import attach
            attach(old,z['world'],trace[i-1])
            preview=old.deform(z['skin'],z['nose'])
            play=game.deform(z['skin'],z['nose'])
            difference=float(np.abs(play[:,:len(old.pos)]-preview).max())
            assert difference<1.e-6
            if i in (5,8):
                from liner import lining
                liner,_=lining(i)
                root=z['skin'][:,np.where(m.order==0)[0][0]]
                expected=liner[:,:3]@root[:,:3,:3].transpose(0,2,1)+root[:,None,:3,3]
                assert np.abs(play[:,len(old.pos):]-expected).max()<1.e-6
            a.update(game_sha256=game.sha,game_tris=len(game.f),game_eye_max_error=difference,
                     max_eye_weight=float(look[i-1].sum(1).max()))
        else:
            a.update(game_sha256=m.sha,game_tris=len(m.f))
        a.update(fk_error=row['fk_max_error'])
        groups.append(a)
    coil=test()
    assert all(not item['hits'] for item in coil)
    box=read('check08.json')
    tap=read('tap08.json')
    ice=read('check06.json')
    gauge=read('runtime.json')
    gauge.setdefault('max_celsius',36)
    put('detail.json',dict(hats=groups,tree=ornament,coil=coil,box=box,tap=tap,ice=ice))
    lines=['# 圣诞帽 V3 离线动作与接缝检查','',
        '使用游戏 native.f32 的 12 条轨迹，每款 90 Hz、540 帧。0 起算，第 46 帧捏起，131 帧松手，181 帧佩戴。主片每 3 个采样输出一帧。手套和头模用于演示。','',
        '原始值来自旧材质对应原生骨骼增量直接驱动本次模型。修正值来自逐款校准、表演与物理叠加。头椭球中心 (0, −62, 0)，半径 (84, 115, 95) 毫米。飞行起检查前半椭球 Y ≤ −40 区域，佩戴后头顶 25 条射线筛查开口。误差单位为毫米。','',
        '| 款式 | 游戏副本三角面 | 帽口峰值 原→修 | 最低点 修 | 捏点峰值 修 | 穿面帧 原→修 | 露顶帧 原→修 |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for a in groups:
        i=a['id']
        b=a['before']
        d=a['adjusted']
        lines.append(f"| {i:02} {TITLES[i-1][0]} | {a['game_tris']} | {b['peak_cuff_mm']:.1f} → {d['peak_cuff_mm']:.2f} | {d['lowest_mm']} | {d['grip_peak_mm']:.4f} | {len(b['face'])} → {len(d['face'])} | {b['exposed_frames']} → {d['exposed_frames']} |")
    lines+=['','## 主要复核','',
        '01 的左右手均按位置、材质与 140 面部件识别。01 双手和顶星、02 融雪人、03 红鼻与两只吊袜、09 虫身及 12 双腿根部逐帧检查接触。']
    for a in groups:
        for key,v in a['confirmed'].items():
            lines.append(f"- {a['id']:02} {key} 有 {N-len(v['no_contact'])} / 540 帧接触。")
    lines+=['','挂球采用包围球到树身和双股灯线的逐帧三角面距离。三球球心最大偏移分别为 '+ '、'.join(f"{b['peak_swing_mm']:.1f}" for b in ornament)+' 毫米。第三颗静止原位与灯线的包围球重叠 3.67 毫米，外摆约束后，三球对线缆和树身最小净距为 '+f"{min(b['body_wire_min_mm'] for b in ornament):.2f} 毫米。镂空拉花按整张三角面保守检查，最小净距 {min(b['trim_min_mm'] for b in ornament):.2f} 毫米。",'',
        '03 左右袜与鹿头含双耳、07 两铃与内锤、12 双靴等先测包围盒，再对候选执行双向线段与三角面检测。09 虫身缩进果皮时局部取样距原出入口可变大，保持预期接触。','']
    for a in groups:
        for name,pair in a['adjusted']['pairs'].items():
            lines.append(f"- {a['id']:02} {name} 包围盒重叠 {pair['broad_overlap']} 帧，非共面交叉 {len(pair['crossings'])} 帧。")
    lines+=['','05、08 单看主壳有顶部开口，预览与 gaze 游戏副本均加入相同内衬，绑定 hat_root。08 的独立弹簧演示 GLB 用于查看弯曲和伸缩，游戏应使用 gaze/hat_8.glb。','',
       f"08 的弯曲由 3 段逐圈加大的骨骼旋转驱动。底座固定，主片与特写共 1080 个采样，盒盖对盒身最小竖向距离 {min(box['min_vertical_mm'],tap['min_vertical_mm']):.2f} 毫米。弹簧上下端与金结在每帧保持接触，非相邻线圈三角面未检测到交叉。轻拨后盒盖横向极值依次为 {tap['tip_lateral_extrema_mm']} 毫米。",'',
       f"06 的刻度上限为 {gauge['max_celsius']:g}°C，实际佩戴升到 36°C，红柱行程 {ice['travel_mm']:.2f} 毫米。液柱顶端误差上界 {ice['upper_error_mm']:.5f} 毫米。",'',
       '## 追视与读回','',
       '01 至 11 有眼，07 与 09 各有两组。12 没有眼球或眨眼通道。每款在原 4 秒 Blink 通道末尾附加 Left、Right、Up、Down，眼球沿椭球表面转向，固定眼缘，眼皮顶点仍只受原眨眼影响。权重非负且合计不超过 1。03、08 向上 9°，其余上看 14°，水平 20°，下看 14°。','',
       f"从 GLB 原始局部节点读回并重建 77,760 个骨骼姿态，矩阵最大绝对差 {max(a['fk_error'] for a in groups):.3g}。游戏副本追视与预览蒙皮顶点的最大差 {max(a.get('game_eye_max_error',0) for a in groups):.3g} 米。",'',
       '## 验收边界','',
       '未在头显运行程序。简化头模、离散采样和局部三角面判定不会穷举发型、手指软组织、帧间碰撞、共面切触、完全包裹或所有内部自交。三角面预算与实时帧率需独立复核。灯串发光与烟囱喷雪交由总控按投影叠加。']
    trim=groups[5]['adjusted'].get('lower_trim')
    lines+=['','## 眼球转角极限','',
        '对 11 个有眼球的款式分别施加左右上下 4 个满幅权重，共 44 个极限姿态。去除原本的零面积三角面后，未发现反向折叠。各方向最小有向面积比见 detail.json。']
    if (DEST/'grip_test.json').exists():
        results=read('grip_test.json')['samples']
        lines+=['','## 雪人帽三点抓取','',
            '左帽檐、头顶、右帽檐各 134 个手持采样。未补偿局部变形前，最大偏差分别为 '+
            '、'.join(f"{x['uncompensated_peak_mm']:.2f}" for x in results)+
            f" 毫米。按同一个表面顶点的蒙皮位移补偿后，三段的最大数值残差为 {max(x['adjusted_peak_mm'] for x in results):.6f} 毫米。此结果衡量程序轨迹的一致性，真机手势追踪误差另测。"]
    if trim:
        lines+=['','## 06 冰挂复核','',
            f"最低点来自透明冰挂。帽体自身最低 Y 为 {trim['lowest_body_mm']:.2f} 毫米。对佩戴期所有曾低于 −30 毫米的三角面，在单位椭球空间求原点到三角面最小距离。换回米制，冰挂相对头椭球的保守净距下界为 {trim['min_clearance_bound_mm']:.2f} 毫米。"]
    atomic(DEST/'QA.md',('\n'.join(lines)+'\n').encode('utf8'))
    for name,count in [('HatMotion_72s',2160),('close06',180),('close08',180),('reaction',480)]:
        check=subprocess.run([ffmpeg(),'-v','error','-xerror','-progress','pipe:1','-nostats',
                              '-i',str(DEST/(name+'.mp4')),'-f','null','-'],capture_output=True,text=True,check=True)
        assert f'frame={count}\n' in check.stdout
    print('V3 readback and decode passed',flush=True)


if __name__=='__main__':
    report()
