"""Compare the locked recording to later art refreshes without changing the recording."""
import sys
sys.dont_write_bytecode=True
import json
import hashlib
import numpy as np
from model import OUT, Hat, load_trace, ROOT
from geometry import components
from contact import intersects
from drive import solve, native
from qa import report, interfaces, metrics


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    info=json.loads((OUT/'sources.json').read_text(encoding='utf8'))
    measured=json.loads((OUT/'qa.json').read_text(encoding='utf8'))
    assert info['poses_sha256']==sha(OUT/'poses.npz')
    traces=load_trace()
    with np.load(OUT/'poses.npz') as z:
        data=[z[k] for k in ('skin','world','nose')]
    audit={'poses':info['poses_sha256'],'glbs':{},'checks':{}}
    changed=[]
    sys.path.insert(0,str(ROOT/'Tools/LiveMRPlayer'))
    from glb_loader import SkinnedGlbMesh
    for i,h in enumerate(traces,1):
        m=Hat(i)
        rig=SkinnedGlbMesh(m.path)
        raw=native(h,m)[0]
        error=max(abs(rig.compute_skin_matrices(h[k],16).transpose(0,2,1)-raw[k]).max()
                  for k in [0,46,99,131,181,304,425,539])
        audit['glbs'][i]={'sha256':m.sha,'raw_reference_error':float(error)}
        orig=info['hats'][i-1]
        pose=[a[i-1] for a in data]
        cs=components(m)
        if orig['sha256']!=m.sha:
            changed.append(i)
            new,grip=solve(h,m)
            delta=max(float(abs(a-b).max()) for a,b in zip(pose,new))
            audit['glbs'][i].update(grip_match=grip==orig['grip'],matrix_delta=delta)
            assert grip==orig['grip'] and delta<1.e-5, f'Animation changed for {i:02d}'
            audit['glbs'][i]['refreshed']=metrics(m,h,cs,pose,grip,True)
        if i not in (1,3,9):
            continue
        loc=m.deform(*[pose[k] for k in [0,2]])
        if i==1:
            pairs=[(name,a,b) for name,a,b,_ in interfaces(m,cs)]
        elif i==3:
            a=4 if m.ruby.any() else 3
            pairs=[('左袜与耳',a,0),('右袜与耳',a+1,0),('左袜与角',a,1),('右袜与角',a+1,2)]
        else:
            pairs=[('虫身与果皮',1,0)]
        for name,a,b in pairs:
            x,y=m.f[cs[a]],m.f[cs[b]]
            hits=[int(k) for k,v in enumerate(loc) if intersects(v,x,y)]
            audit['checks'][name]={'faces':[len(x),len(y)],'contact_count':len(hits),'frames':hits}
            print(name,len(hits),flush=True)
        if i==9:
            centers=loc[:,np.unique(m.f[cs[1]])].mean(1)
            audit['worm_travel_mm']=float(1000*np.ptp(centers[:,1]))
    count=lambda name:audit['checks'][name]['contact_count']
    notes=['','## 01、03、09 逐帧复核','',
        '对照同目录 joins.jpg，从成片解码截取原分辨率局部。方括号内是该款 90 Hz 模拟帧号。详细三角面接触帧和版本摘要见 detail.json。','',
        f"**01 圣诞树**　初版脚本按部件大小排序，新增的两片眉毛占用了原来的手臂序号，导致 208.5 / 137.8 毫米的错误读数。现按主材质、空间和左右方向选择两侧各 140 面的手臂。左手在 {count('左手')}/540 帧与树体接触，右手在 {count('右手')}/540 帧接触。树顶星星另属一个 1600 面的部件，星星与树体直接相交 {count('顶星底座')}/540 帧。其余帧不保证严丝合缝，特写有手抬离树尖的姿态，未见整颗星星飞离。",'',
        f"**03 驯鹿**　按左右袜子各自对整颗鹿头（含耳朵）检查。左袜真实三角面交叉 {count('左袜与耳')}/540 帧，右袜 {count('右袜与耳')}/540 帧。左、右袜与各自鹿角直接接触分别为 {count('左袜与角')} 和 {count('右袜与角')} 帧。吊袜有挂绳，直接接触不是佩挂的必要条件。抽查第 78、234、306、465 帧，袜子随角摆动，未见明显穿耳或脱离。未验证挂绳与袜口全程焊接。",'',
        f"**09 苹果糖**　固定取样点随虫子缩回，距原出入口的小片果皮最远 29.7 毫米（第 64 帧）。虫身中心沿 Y 的全程活动范围为 {audit['worm_travel_mm']:.1f} 毫米。虫身与果皮维持预期接触 {count('虫身与果皮')}/540 帧。第 63 帧可见虫子在洞口，第 198 至 222 帧探出，随后张望。没有把这处设计内的进出动作计作意外穿模。",'',
        f"**矩阵核验**　以项目 LiveMRPlayer 的 glb_loader 为参照，逐款在 8 个时刻比较原始蒙皮矩阵，换回数学行列后最大绝对差 {max(q['raw_reference_error'] for q in audit['glbs'].values()):.2g}。"]
    if changed:
        notes+=['', '复核时相对录制清单已有更新的 GLB 为 '+'、'.join(f'{i:02d}' for i in changed)+'。已另外计算更新后的动作，捏点索引一致，矩阵差小于 0.00001。成片保留录制时的外观，版本以 sources.json 为准。']
    audit['notes']=notes
    (OUT/'detail.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
    report(measured)


if __name__=='__main__':
    main()
