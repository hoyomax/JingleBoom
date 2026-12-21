"""Numerical fixture checks. No external geometry add-ons required."""
import sys
sys.dont_write_bytecode=True
import json
import hashlib
import numpy as np
from model import Hat, head, load_trace, OUT, N, TRACE
from drive import native, FIT
from geometry import components, point_distance_sq, dot
from acting import TITLES
from liner import lining
from contact import intersects

# Named witnesses are placed on the accessory side of a mechanical interface, mm.
# Use connected-component ranks for the two current source families, sorted by area budget.
def interfaces(m, cs):
    new = 'finish_v2' in m.path.parts
    if m.i==3:
        new=m.ruby.any()
    thread=next((j for j,c in enumerate(cs) if len(c)==24),-1)
    lid,spring=(3,2) if len(cs)>3 and len(cs[2])==768 else (2,3)
    # Select by position and material, never by ranks that change when brows are added.
    left=right=-1
    if m.i==1:
        def arm(side):
            for j,c in enumerate(cs):
                ids=np.unique(m.f[c])
                x,y,_=m.pos[ids].mean(0)
                if m.mat[ids[0]]==m.mat[0] and x*side>.068 and .115<y<.175 and len(c)>110:
                    return j
            raise ValueError('Tree arm not found')
        left,right=arm(-1),arm(1)
    return {
        1:[('顶星底座',1,0,[36,258,16]),('左手',left,0,[-76,130,13]),('右手',right,0,[71,156,23])],
        2:[('雪人底部',1,0,[75,177,70]),('胡萝卜',6,1,[3,275,79])],
        3:[('左角',1,0,[-59,162,-24]),('右角',2,0,[59,151,10]),
           ('左袜',4 if new else 3,1,[-152,210,4]),('右袜',5 if new else 4,2,[155,210,-1])]
           +([('红鼻',3,0,[-66,47,93])] if m.ruby.any() else []),
        4:[('糖果手',4 if new else 3,0,[-91,115,7]),('挥动手',7 if new else 6,0,[94,94,13])],
        5:[('蝴蝶结',1,0,[-65,53,91]),('吊绳上端',thread,0,[90,239,-7]),('吊绳下端',thread,2,[102,201,-7])],
        6:[('外冰壳',6,0,[64,8,-46]),('温度计',5,0,[35,189,19])],
        7:[('左铃背面',2,0,[-31,99,122]),('右铃背面',3,0,[31,100,121])],
        8:[('弹簧下端',spring,0,[34,167,-6]),('弹簧上端',spring,lid,[-28,223,22]),('金结底部',1,lid,[-28,296,7])],
        9:[('虫身出入口',1,0,[47,182,63]),('木棍',2,0,[-21,173,20])],
        10:[('左眼',1,0,[-61,85,82])],
        11:[('袜尖眼睛',1,0,[111,156,59])],
        12:[('左髋',1,0,[-66,194,-13]),('右髋',1,0,[66,194,-13])]
    }[m.i]


def witness(m, cs, local):
    """Nearest surface gap upper bound at selected physical joins across every frame.
    Restrict to the local patch at rest, so a nearby unrelated object cannot mask a loose joint."""
    out={}
    for name,a,b,xyz in interfaces(m,cs):
        xyz=np.array(xyz)*.001
        points=np.unique(m.f[cs[a]])
        choose=points[np.linalg.norm(m.pos[points]-xyz,axis=1).argsort()[:5]]
        tris=m.f[cs[b]]
        order=point_distance_sq(xyz,m.pos[tris]).argsort()
        tris=tris[order[:20]]
        p=np.concatenate((m.pos[None,choose],local[:,choose]))
        t=np.concatenate((m.pos[None,tris],local[:,tris]))
        gap=np.sqrt(point_distance_sq(p[:,:,None],t[:,None]).min((1,2)))*1000
        out[name]=dict(rest_mm=round(float(gap[0]),2),min_mm=round(float(gap[1:].min()),2),
                       peak_mm=round(float(gap[1:].max()),2),frame=int(gap[1:].argmax()))
        frames=np.unique([0,46,78,131,181,189,224,279,335,406,463,502,int(gap[1:].argmax())])
        out[name]['rest_contact']=intersects(m.pos,m.f[cs[a]],m.f[cs[b]])
        out[name]['no_contact_frames']=[int(k) for k in frames if not intersects(local[k],m.f[cs[a]],m.f[cs[b]])]
        out[name]['checks']=len(frames)
    return out


def cap_checks(v, faces):
    # Vertical visibility test on the exact ellipsoid cap. Broad-phase AABBs span
    # the whole worn interval, and the narrow phase uses actual triangles every frame.
    lo=v.min(0)[faces].min(1)
    hi=v.max(0)[faces].max(1)
    exposed=np.zeros(len(v),int)
    for radius,k in [(0,1),(.39,8),(.66,16)]:
        height=-.062+.115*np.sqrt(1-radius*radius)
        for angle in np.arange(k)*2*np.pi/k:
            x,z=.084*radius*np.cos(angle),.095*radius*np.sin(angle)
            keep=(lo[:,0]<=x)&(hi[:,0]>=x)&(lo[:,2]<=z)&(hi[:,2]>=z)&(hi[:,1]>height)
            tri=faces[keep]
            a=v[:,tri[:,0]]
            b=v[:,tri[:,1]]-a
            c=v[:,tri[:,2]]-a
            dx=x-a[:,:,0]
            dz=z-a[:,:,2]
            det=b[:,:,0]*c[:,:,2]-b[:,:,2]*c[:,:,0]
            det[abs(det)<1.e-14]=np.nan
            r=(dx*c[:,:,2]-dz*c[:,:,0])/det
            s=(dz*b[:,:,0]-dx*b[:,:,2])/det
            y=a[:,:,1]+b[:,:,1]*r+c[:,:,1]*s
            cover=(r>=-1.e-5)&(s>=-1.e-5)&(r+s<=1.00001)&(y>=height)
            exposed+=~cover.any(1)
    return int((exposed>0).sum()), int(exposed.max())


def pair_checks(m, cs, local):
    """All-frame clearance screens for independent parts. A separated axis on the
    deformed points excludes any triangle intersection. Overlap triggers a warning."""
    v=m.pos
    checks=[]
    def part(k):
        return np.unique(m.f[cs[k]])
    def band(k,axis,low,high):
        ids=part(k)
        return ids[(v[ids,axis]>=low)&(v[ids,axis]<=high)]
    if m.i==3:
        a=4 if m.ruby.any() else 3
        checks=[('左袜与耳',part(a),part(0)),('右袜与耳',part(a+1),part(0))]
    if m.i==4:
        offset=int(len(cs[1])>650)
        checks=[('左右糖果手',part(3+offset),part(6+offset))]
    if m.i==5:
        checks=[('糖果人与蝴蝶结',part(2),part(1))]
    if m.i==7:
        checks=[('左右铃壳',part(2),part(3)),('左右内锤',part(8),part(9))]
    if m.i==8:
        checks=[('盒盖与盒身',part(3 if len(cs[2])==768 else 2),part(0))]
    if m.i==9:
        checks=[('小虫与木棍',part(1),part(2))]
    if m.i==12:
        ids=band(1,1,.264,.36)
        checks=[('双靴',ids[v[ids,0]<0],ids[v[ids,0]>0])]
    out={}
    for name,a,b in checks:
        x,y=local[:,a],local[:,b]
        gap=np.maximum(y.min(1)-x.max(1),x.min(1)-y.max(1)).max(1)*1000
        out[name]=dict(clearance_mm=round(float(gap.min()),2),broad_overlap=int((gap<=0).sum()),
                       worst=int(gap.argmin()))
        ta=m.f[np.isin(m.f,a).all(1)]
        tb=m.f[np.isin(m.f,b).all(1)]
        out[name]['crossings']=[int(k) for k in np.flatnonzero(gap<=0) if intersects(local[k],ta,tb)]
    return out


def metrics(m,h,cs,pose,idx,fix):
    skin,world,nose=pose
    local=m.deform(skin,nose)
    assert np.isfinite(local).all()
    near=witness(m,cs,local)
    pairs=pair_checks(m,cs,local)
    worn=h[:,16]==3
    hold=h[:,16]==1
    active=h[:,16]>=2
    pin=np.einsum('fij,fj->fi',world[:,:3,:3],local[:,idx])+world[:,:3,3]
    pinerr=np.linalg.norm(pin[hold]-h[hold,8:11],axis=1)*1000
    rel=np.linalg.inv(head(h))@world
    fit=np.array(FIT[m.i-1]) if fix else np.array([0,0,0,1])
    anchor=np.r_[-fit[:3]*.001/fit[3],1.]
    root=skin[:,np.where(m.order==0)[0][0]]
    cuff=(rel@root@anchor)[worn,:3]*1000
    drift=np.linalg.norm(cuff,axis=1)
    local=local[active]
    H=rel[active].astype('f')
    p=local@H[:,:3,:3].transpose(0,2,1)+H[:,None,:3,3]
    # Count face-band penetration on the provided tracked ellipsoid rather than on
    # the overlay character. Reject whole triangles if even their lowest vertex is safe.
    lower=np.min(p[:,:,1],1)
    face=[]
    for j in np.flatnonzero(lower<=-.04):
        t=p[j,m.f]
        t=t[(t[:,:,1].min(1)<=-.04)&(t[:,:,2].max(1)>=0)]
        if len(t):
            unit=(t-[0,-.062,0])/[.084,.115,.095]
            if np.any(point_distance_sq(np.zeros(3),unit)<1.):
                face.append(int(j+np.flatnonzero(active)[0]))
    v=p[worn[active]]
    exposed,holes=cap_checks(v,m.f[cs[0]])
    open_frames=exposed
    if fix and lining(m.i) is not None:
        vertices,tri=lining(m.i)
        rt=(rel@root)[worn]
        cap=vertices[:,:3]@rt[:,:3,:3].transpose(0,2,1)+rt[:,None,:3,3]
        exposed,holes=cap_checks(np.concatenate([v,cap],axis=1),np.vstack([m.f[cs[0]],len(m.pos)+tri]))
    lo=float(v[:,:,1].min()*1000)
    low=v[:,:,1].min(1)
    return dict(face=face,open_frames=open_frames,lowest_mm=round(lo,2),deep_frames=int((low<-.030).sum()),
                peak_cuff_mm=round(float(drift.max()),3),exposed_frames=exposed,max_holes=holes,
                grip_peak_mm=round(float(pinerr.max()),4),joins=near,pairs=pairs)


def verify():
    trace=load_trace()
    info=json.loads((OUT/'sources.json').read_text(encoding='utf8'))
    assert info['trace_sha256']==hashlib.sha256(TRACE.read_bytes()).hexdigest()
    assert info['poses_sha256']==hashlib.sha256((OUT/'poses.npz').read_bytes()).hexdigest()
    with np.load(OUT/'poses.npz') as z:
        data=[z[k] for k in ('skin','world','nose')]
    results=[]
    for k,h in enumerate(trace):
        m=Hat(k+1)
        meta=info['hats'][k]
        if m.sha!=meta['sha256']:
            raise RuntimeError(f'Asset changed: {m.name}. Rerun run.py to refresh.')
        cs=components(m)
        row=dict(style=m.name,triangles=len(m.f),blink=m.blink,components=len(cs),
                 max_weight_error=m.weight_error,unweighted=[int(j) for j in np.where(m.w.max(0)==0)[0]])
        for which,pose in [('native',native(h,m)),('calibrated',tuple(a[k] for a in data))]:
            row[which]=metrics(m,h,cs,pose,meta['grip'],which=='calibrated')
        results.append(row)
        print(m.name, 'peak drift, lowest, exposed, face',
              [(q['peak_cuff_mm'],q['lowest_mm'],q['exposed_frames'],len(q['face']))
               for q in (row['native'],row['calibrated'])],flush=True)
    (OUT/'qa.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
    report(results)


def report(results):
    lines=['# 圣诞帽 · 离线动作检查', '',
           '使用 native.f32 的 12 条 6 秒轨迹，90 Hz，每款 540 帧。第 46 帧捏起，第 131 帧甩出，第 181 帧佩戴，帧号从 0 起。原始列为按名称映射旧材质的原生增量直接驱动新 GLB，修正列为 poses.npz 的蒙皮、世界和鼻部变换。两者均计算源文件眨眼轨。','',
           '单位为毫米。帽口误差是头部局部系内经根骨变换的标定帽口点距目标的峰值。最低点为佩戴期间全网格最低 Y。穿面从飞行开始检查前半椭球内 Y ≤ −40 的三角形，采用保守判定。露顶在主壳上沿 +Y 检查头顶和两圈共 25 个椭球采样点，计有任一采样点未遮住的佩戴帧。捏点误差按同一实体顶点到双指中点的最大距离计算。', '',
           '| 款式 | 三角面 | 帽口误差 原→修 | 最低点 原→修 | 穿面帧 原→修 | 露顶帧 原→修 | 捏点误差 原→修 |',
           '|---|---:|---:|---:|---:|---:|---:|']
    for j,row in enumerate(results):
        a,b=row['native'],row['calibrated']
        def cmp(k):
            return f"{a[k]:.1f} → {b[k]:.1f}"
        lines.append(f"| {j+1:02} {TITLES[j][0]} | {row['triangles']} | {cmp('peak_cuff_mm')} | {cmp('lowest_mm')} | {len(a['face'])} → {len(b['face'])} | {a['exposed_frames']} → {b['exposed_frames']} | {cmp('grip_peak_mm')} |")
    lines.extend(['','## 附件与动作','','接缝抽样逐帧检查靠近指定挂点的 5 个子件顶点与 20 个邻近父件三角形的最小距离，再取全段峰值。它是局部间距上界，不能单凭非零数值断言断开。独立部件检查每帧的轴对齐包围盒，重叠记为候选，负值不代表穿入深度。完整数据与最差帧见 qa.json。'])
    for j,row in enumerate(results):
        a,b=row['native'],row['calibrated']
        lines.extend(['',f'### {j+1:02} {TITLES[j][0]} · {TITLES[j][1]}','',
                      '接缝峰值（毫米，原始 → 修正）'+'，'.join(f"{k} {a['joins'][k]['peak_mm']:.1f} → {v['peak_mm']:.1f}" for k,v in b['joins'].items())+'。'])
        if b['pairs']:
            lines.append('独立件包围盒重叠帧数（原始 → 修正）'+'，'.join(f"{k} {a['pairs'][k]['broad_overlap']} → {v['broad_overlap']}" for k,v in b['pairs'].items())+'。')
        if b['pairs']:
            lines.append('三角面相交帧数（原始 → 修正）'+'，'.join(f"{k} {len(a['pairs'][k]['crossings'])} → {len(v['crossings'])}" for k,v in b['pairs'].items())+'。')
        lines.append('源文件有 4 秒眨眼轨。' if row['blink'] else '源文件没有眨眼轨。')
        if lining(j+1) is not None:
            lines.append(f"修正前主壳露顶候选 {a['exposed_frames']} 帧，校准后单独主壳 {b['open_frames']} 帧，加独立内衬后 {b['exposed_frames']} 帧。内衬为离线演示附加件，未写入原 GLB 或应用。")
        if row['unweighted']:
            lines.append('未影响顶点的原生骨编号为 '+', '.join(map(str,row['unweighted']))+'。')
    lines.extend(['','## 边界','','可用于回放审阅。头部为指定椭球，中心 (0, −62, 0)，半径 (84, 115, 95) 毫米。额头以上可套入，最低 Y 低于 −30 毫米另记为过深候选。双指来自原生轨迹，手套、测试人及镜头为离线示意。简化几何检查不会穷举逐三角自交、指肚或真实发型碰撞。06 的透明冰壳跟随根骨。预算约 6000 三角面，超出者见表。此结果不验证真机跟踪、多人、SDK 写入、帧率或 APK。'])
    lines.extend(['','## 接缝判读','',
        '重叠包围盒仅作初筛，候选帧再对双方三角形的六条边执行双向线段与三角面相交测试。该测试可发现非共面交叉，不能排除共面贴合、完全被包裹的网格和两采样帧之间的接触。连体双靴只检查 Y 高于 264 毫米且位于各侧的完整面。接缝的局部距离是无符号距离，部件进入父网格时也可能变大。每处另以静止姿态、12 个动作时刻与最差帧检查接触，未检测到相交不等同于肉眼可见的断开。'])
    if (OUT/'detail.json').exists():
        detail=json.loads((OUT/'detail.json').read_text(encoding='utf8'))
        if detail['poses']==hashlib.sha256((OUT/'poses.npz').read_bytes()).hexdigest():
            lines.extend(detail['notes'])
    (OUT/'QA.md').write_text('\n'.join(lines)+'\n',encoding='utf8')


if __name__=='__main__':
    verify()
