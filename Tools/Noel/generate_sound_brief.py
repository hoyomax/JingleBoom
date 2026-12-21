"""Authoring aids only. Never replace a runtime asset when splitting AI audio."""
from pathlib import Path
import json, csv, wave, math, zipfile, io

ROOT=Path(__file__).resolve().parents[2]
RAW=ROOT.parent/'sounds/原版备份'
if not RAW.exists():RAW=ROOT/'app/src/main/res/raw'
DOC=ROOT.parent/'演示/AI音效'
DOC.mkdir(parents=True,exist_ok=True)
CUES=[
('noel_idlejet','悬浮喷射器','稳定的低频气流，绒布般柔软的风声，微弱魔法嗡鸣，匀速循环，无起停','Steady soft hover jet, velvety compressed air, low magical hum, seamless loop, no attack or release'),
('noel_crank','黄铜齿轮','匀速转动的黄铜小齿轮，细密咬合，轻木箱共鸣，无摇柄撞击，循环','Steady hand-cranked brass gear mesh, fine tooth whirr, warm wood resonance, seamless loop, no ratchet hits'),
('noel_coast','惯性滑转','重飞轮高速滑行，音高逐渐降低，轴承摩擦减弱至静止，无卡嗒','Heavy flywheel winding down, pitch falls smoothly, bearings coast to rest, no clicks'),
('noel_detent','逐格卡嗒','单次清脆短促的黄铜棘爪轻敲，干净、收尾快','Single tiny crisp brass ratchet tick, short dry decay'),
('noel_bellhit','过格小铃','单颗小雪橇铃轻叮一下，高而短，余音迅速消失','One delicate high sleigh bell ting, quickly damped'),
('noel_jingle','停轮对齐','一声木质定位咔哒接两颗小金铃轻摇，清亮余韵','Wooden index catch followed by two tiny gold bells settling, delicate decay'),
('noel_press','玻璃按键','厚玻璃键帽弹性下沉一次，圆润的咚声，末端轻脆触点','One springy thick glass key press, rounded plock with a soft contact click'),
('noel_jelly','透明果冻充能','晶莹果冻从低到高连续鼓起，小气泡逐渐上升，偏明亮，末尾收住','Clear jelly inflating, rising glassy bubbles and a bright elastic shimmer, clean stop'),
('noel_port','中央出货口','木质圆舱虹膜打开，黄铜弧形滑轨分离，短气阀泄压','Wood and brass iris opens, curved slides separate with a brief valve hiss'),
('noel_releasepuff','礼物出洞','单次有弹性的软木塞噗声，带一小股空气冲出，轻巧','Single soft cork poof, small outward air puff, buoyant and playful'),
('jb_lift','磁吸提炮','低沉磁力逐渐增强，厚重玩具炮向手中飞起，收在柔软吸合声','Magnetic pull rises, weighty toy launcher lifts in an upward whoosh, gentle catch'),
('jb_bell','枪身挂铃','黄铜铃铛被甩动一次，两三下疏密不同的铃响，自然衰减','One swing of a hanging brass bell, two or three uneven jingles, natural decay'),
('jb_press','红色扳机','小型机械扳机压入，短弹簧压缩声接干脆的触点声','Mechanical thumb trigger depresses, tiny spring squeeze and tactile click'),
('jb_open','弹仓开盖','弧形金属舱盖弹开一次，前段快速，后段轻微铰链摩擦','Spring-loaded curved lid pops open, fast hinge sweep with a faint brass rub'),
('jb_stop','开盖限位','小黄铜支架抵达橡胶限位，嗒一声，金属轻颤收尾','Brass stop taps a rubber bumper once, brief damped metallic tremor'),
('jb_draw','吸附礼物','短促向内吸气，柔软真空啾声，音高上滑','Short inward suction swoop with a soft rising vacuum chirp'),
('jb_snap','回弹扣动','一声利落的小弹片回弹，清脆、轻、有弹性','One bright spring tab snap, slight elastic rebound, dry'),
('jb_seat','礼物落座','有分量的包裹落进衬毡木槽，低沉闷咚，极短','Solid present drops into a felt-lined wooden cradle, single muted thunk'),
('jb_close','合上弹仓','金属弧形盖滑回，先滑动再柔和合拢，无锁扣声','Curved metal lid sweeps shut with a padded clop, no latch click'),
('jb_lock','黄铜锁止','厚重黄铜锁销两段咔嚓，先轻后重，短机械余震','Two-stage brass bolt locks, light click then firm clack, subtle mechanical resonance'),
('jb_boom','礼物发射','单发圣诞玩具空气炮，圆润低频砰声接快速气浪，细小清亮铃尾，无真实爆炸','Single festive toy air cannon, rounded punchy bass thump, fast outgoing whoosh, faint bell tail, no explosive crack'),
]
assert len(CUES)==21 and {p.stem for p in RAW.glob('*.wav') if p.stem!='noel_win'}=={c[0] for c in CUES}
RATE=48000
MS=RATE//1000
def ts(v):return f'{v/1000:.1f}'
def precise(v):return f'{v/1000:.3f}'
rows=[]
ref=bytearray(50*RATE*4)
for i,(stem,name,zh,en) in enumerate(CUES):
    group='A' if i<10 else 'B'
    if i in (0,10):
        start=500
        base=0 if i==0 else 26000
    with wave.open(str(RAW/(stem+'.wav')),'rb') as w:
        assert (w.getsampwidth(),w.getframerate(),w.getnchannels())==(2,RATE,2)
        n=w.getnframes()
        frames=w.readframes(n)
    dur=math.ceil(n*10/RATE)*100
    end=start+dur
    a=(base+start)*MS*4
    assert end<=(26000 if group=='A' else 24000)
    ref[a:a+len(frames)]=frames
    rows.append(dict(id=i+1,file=stem+'.wav',label=name,group=group,start=start,end=end,
                     full=base+start,stop=base+end,source=round(n*1000/RATE),zh=zh,en=en,loop=i in (0,1)))
    start=end+1000
assert len(ref)==50*RATE*4
assert all(b['full']-a['stop']>=1000 for a,b in zip(rows,rows[1:]))
with wave.open(str(DOC/'原音定时参考_50s.wav'),'wb') as wav:
    wav.setparams((2,2,RATE,0,'NONE','not compressed'))
    wav.writeframes(ref)
for row in rows:
    following=rows[row['id']]['full'] if row['id']<len(rows) else 50000
    assert not any(ref[row['stop']*MS*4:following*MS*4])
    row['gap']=following-row['stop']
def prompt(group,lang):
    subset=[r for r in rows if group=='AB' or r['group']==group]
    seconds={'AB':50,'A':26,'B':24}[group]
    if lang=='zh':
        head=f'生成一条严格 {seconds} 秒的游戏音效素材带，共 {len(subset)} 个独立音效。圣诞手工玩具工坊，黄铜、胡桃木、水晶，细节清晰，近距离干声，音量均衡。禁止人声、旁白、音乐、背景氛围、底噪和长混响。时间单位为秒，时间码仅作指令，严禁念出。每个音效在标记起点立即发声，尾音在终点前收净。未标注的区间全部数字静音，绝不交叠，不要自动裁剪首尾留白。前两款循环音保持匀速和恒定响度，切点可无缝循环。' 
        if group=='B':head=head.split('前两款')[0]
    else:
        head=f'Exactly {seconds} seconds. {len(subset)} isolated game SFX, handcrafted Christmas toys, brass, walnut and crystal. Dry close-mic studio Foley, consistent levels. No voices, narration, music, ambience, noise floor or long reverb. Do not read timestamps. Start each cue exactly at its onset, finish all decay inside its window. Absolute silence everywhere else. No overlap or trimming.' 
        if group!='B':head+=' First two cues must loop cleanly at constant power.'
    lines=[head,'']
    prev=0
    silence='完全静音' if lang=='zh' else 'SILENCE'
    for r in subset:
        a,b=(r['full'],r['stop']) if group=='AB' else (r['start'],r['end'])
        if a>prev:lines.append(f'{ts(prev)}–{ts(a)}  {silence}')
        lines.append(f'{ts(a)}–{ts(b)}  {r[lang]}')
        prev=b
    lines.append(f'{ts(prev)}–{seconds}.0  {silence}')
    return '\n'.join(lines)
prompts={}
for group,title in [('A','A_轮盘_26s'),('B','B_礼物枪_24s'),('AB','合并_50s')]:
    selected=[r for r in rows if group=='AB' or r['group']==group]
    for lang in ['zh','en']:
        prompts[group+lang]=prompt(group,lang)
        (DOC/(title+'_'+lang+'.txt')).write_text(prompts[group+lang]+'\n',encoding='utf-8')
    with (DOC/(title+'_Audacity.txt')).open('w',encoding='utf-8') as f:
        for r in selected:
            a,b=(r['full'],r['stop']) if group=='AB' else (r['start'],r['end'])
            f.write(f"{precise(a)}\t{precise(b)}\t{Path(r['file']).stem}\n")
with (DOC/'音效切割表.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['序号','分组','用途','输出文件名','分组起点秒','分组终点秒','合并起点秒','合并终点秒','窗口秒','合并后续静音秒','原文件秒','播放','中文提示词','英文提示词'])
    for r in rows:
        w.writerow([r['id'],r['group'],r['label'],r['file'],ts(r['start']),ts(r['end']),ts(r['full']),ts(r['stop']),ts(r['stop']-r['full']),ts(r['gap']),precise(r['source']),'循环' if r['loop'] else '单次',r['zh'],r['en']])
print('\n'.join(f"{r['id']:02} {r['label']} {ts(r['full'])}-{ts(r['stop'])} {ts(r['start'])}-{ts(r['end'])}" for r in rows))
page=(Path(__file__).with_name('audio_split.html')).read_text(encoding='utf-8')
page=page.replace('__ROWS__',json.dumps(rows,ensure_ascii=False)).replace('__PROMPTS__',json.dumps(prompts,ensure_ascii=False))
(DOC/'生成与切割.html').write_text(page,encoding='utf-8')

intro="""NOEL　AI 音效制作包

用浏览器打开「生成与切割.html」。可复制整段中英文提示词，或按每个名字单独生成。
推荐先生成 A 轮盘 26 秒，再生成 B 礼物枪 24 秒。如果只想提交一次，请用合并版 50 秒。
不要在两种方案之间混用起止时间。合并版的 B 组时刻 = B 组分轨时刻 + 26 秒。

1. 每次只复制一个版本的一种语言，时间也要在生成器中单独设置。生成后关闭自动去静音。
2. 打开同一页的相应分组，选择生成的音频。检查第一声与最后一声是否对齐。
3. 逐段试听，手动微调起止秒数。红色行代表时间重叠、切点越界或空窗口。
4. 点击「导出 WAV 压缩包」。A 组得到 10 个文件，B 组 11 个，合并组 21 个。
5. 如果用 Audacity，导入对应组的标签文件即可按标签切割。文件名已使用工程原名。
6. 原音定时参考_50s.wav 由现有工程的 21 个声音按表排列，仅用来对照节奏。不要把它当作新的 AI 生成音效。

留白与循环
每组开头 0.5 秒静音，组内每段间隔 1 秒。A 组末尾留 1.4 秒，B 组末尾留 1.3 秒。
第一、二条为持续循环声，生成时保持匀速，切割后检查首尾是否有静音或咔嗒。
其余 19 条均为单次音效。不要加入配乐、旁白或旁人声音。
"""
(DOC/'使用说明.txt').write_text(intro,encoding='utf-8')
with zipfile.ZipFile(DOC.parent/'NOEL-C-AI音效工具包.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(DOC.iterdir()):
        if p.name in ['使用说明.txt','音效切割表.csv','原音定时参考_50s.wav','生成与切割.html'] or p.name.startswith(('A_轮盘_26s_','B_礼物枪_24s_','合并_50s_')):
            z.write(p,p.name)
