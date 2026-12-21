# XmasSpace 04 · 十二顶圣诞飞帽

本机版以 Windows、RTX 4080、OpenGL 4.3 和 Python 3.12 制作。全部成片位于项目的 `output/FXVolume`，本目录 `Tools/FXVolume` 是渲染源工程。编号后缀沿用已选参考图的顺序，A 为左上，B 为右上，C 为左下，D 为右下。参考图只用于美术判断。

## 选片

- 用本机浏览器打开 [选片页](../../output/FXVolume/select.html)。点帽子可切换正片、绕拍和大图。标星后可复制入选编号。本地网页的保存能力取决于浏览器对文件页面的存储权限。
- [四格速览](../../output/FXVolume/overview.mp4) 共 24.6 秒。每组按左上、右上、左下、右下排列，三组依次为 01–04、05–08、09–12。每一组使用左上角那顶帽子的配乐。
- [正片连播](../../output/FXVolume/preview.mp4) 为 98.4 秒。独立影片 `01.mp4` 到 `12.mp4` 各长 8.2 秒，1920 × 1080，60 fps，各有合成的双声道音效及配乐。
- [绕拍连播](../../output/FXVolume/orbit.mp4) 为 64.8 秒。每顶的 `orbit/NN.mp4` 长 5.4 秒。飞行、命中与祝福分别定格在模拟时间 2.303、3.126 和 4.860 秒。镜头连续转动，三个时刻之间直接切换。绕到字背面时笔画方向自然翻转。
- [雪人底座一整圈](../../output/FXVolume/02-close.mp4) 和 [六视图](../../output/FXVolume/02-joint.jpg) 用于检查帽口。只在本工程的 `players.py` 给 02 增加了环形积雪，随原模型一起运动。原 GLB 没有改动。
- [编号图](../../output/FXVolume/index.jpg)、[命中图](../../output/FXVolume/burst.jpg)、[祝福图](../../output/FXVolume/wish.jpg) 与 `frames/NN-*.png` 来自渲染器，PNG 在视频编码前保存。

| 编号 | 帽子 | 动效 | 祝福 |
|---|---|---|---|
| 01B | 圣诞树 | 红绿金边缎带、串灯与双层星冠 | 圣诞快乐 |
| 02D | 雪人 | 冷蓝回卷冰浪、六角雪晶与飞冰 | 岁岁平安 |
| 03D | 驯鹿 | 鹿蹄掠过分叉电光，赤金火星向上迸发 | 一路顺风 |
| 04B | 姜饼人 | 香草糖霜绕曲，饼干和糖针弹开 | 甜甜蜜蜜 |
| 05A | 拐杖糖 | 红白糖绳、薄荷糖与旋转星环 | 好事成双 |
| 06D | 冰晶温度计 | 热流穿透蓝冰，棱晶向外炸开 | 好运升温 |
| 07B | 铃铛贝雷 | 五线谱和跳动的音符，层叠金色声波 | 喜乐常伴 |
| 08C | 弹簧礼盒 | 六股卷带、翻滚的小礼物和彩屑 | 惊喜连连 |
| 09B | 苹果糖 | 蜜糖弧线、果实与琥珀色飞滴 | 平安喜乐 |
| 10D | 圣诞球 | 彩色玻璃球、轨道和旋转的星尘 | 心愿成真 |
| 11B | 圣诞袜 | 红绿编绳、迷你袜子和翠色烟花 | 福气满满 |
| 12D | 圣诞烟囱 | 橙红火芯、紫色飞灰、翻腾的小砖块 | 红红火火 |

## 自由查看

在本机双击此目录下的 `Open3D.cmd`。查看器从模型和数值模拟重新生成画面。拖动画面旋转，滚轮推拉，左、右方向键逐帧，空格播放或暂停，R 恢复视角。可选导演镜头、自由绕拍、跟随帽子、祝福特写。点阶段按钮能跳到目标时刻。查看器为无声工具，帧率随机器负载与场景复杂度而变化。按固定节奏看动画可用上面的 MP4。

## 美术和渲染源文件

- `input` 保存本轮 12 顶 GLB、树饰及佩戴参数的项目快照。原材质仅用于帽子。角色由 `cast.py` 和 `players.py` 生成。后者还处理帽子骨架、表情、影子、反光和受击亮度。
- `stage.py`、`space.py`、`model.py` 处理米制坐标、头部和相机运动、帽子曲线以及 GLB 数据。飞行动画在片中约 1.4 秒开始，约 3.4 秒落帽。导演镜头放慢了飞行顶点附近的时间，绕拍使用独立镜头。
- `solstice.py`、`series.py` 定义发射时间、速度、阻力、重力、旋转扰动、消散和几何造型。01 分配 114,000 个飞行粒子样本。其余主题各分配 56,800 个飞行粒子样本。实际可见数量由寿命、空间位置和遮挡决定。
- `jewels.py` 读取本机华文新魏轮廓，三角剖分并生成正面、背板、侧壁和多层倒角。`photon.py` 生成实体粒子、带截面的轨迹与着色器。字模、人物和粒子使用同一个深度缓冲区。
- `volume.py` 负责 4 倍多重采样、浮点渲染、程序化极光及镜头光晕。每个绕拍段落复用固定时刻的几何数据，逐帧重新计算透视和高光。未读取参考图像、贴片或帧序列生成运动。
- `sound.py` 合成铃音、气流和落帽音。`produce.py` 生成独立视频，`reel.py` 生成连播、四格对照和本地选片页。H.264 仅用于观看成片。无移动端特效烘焙、游戏集成或设备操作。

## 复现

在 `XmasSpace` 根目录运行下面的 PowerShell 命令。执行后会更新同名的 04 成片。如果只需要重做单顶，可用 `produce.py 2` 替换整批命令，再重建总览。

```powershell
$py = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
& $py -X utf8 -B Tools/FXVolume/produce.py
& $py -X utf8 -B Tools/FXVolume/snowcheck.py
& $py -X utf8 -B Tools/FXVolume/reel.py
& $py -X utf8 -B Tools/FXVolume/check.py
& $py -X utf8 -B Tools/FXVolume/match.py
& $py -X utf8 -B Tools/FXVolume/inspect3d.py --test
```

本机环境使用 NumPy 2.3.5、Pillow 13.0.0、Tk 8.6。专用库 ModernGL 5.13.0、glcontext 3.3.0、Shapely 2.1.2、fontTools 4.69.1 位于 `output/FXVolume/deps`。Windows 系统字体用到 STXINWEI.TTF、msyhbd.ttc、msyh.ttc 和 arialbd.ttf。视频编码使用支持 h264_nvenc 的 FFmpeg 和对应 ffprobe，优先搜索 PATH，再查本机 Flova 的工具目录。源码归档按原目录保存，另行解包时请保持 Tools 和 output 两个目录并列。归档不含系统字体、Python 解释器、FFmpeg 或已生成的影片。

## 检查

`review/decoded.json` 记录 28 个可观看视频逐帧解码、帧数、时长和亮度检查。合计 21,420 帧，包含重复出现在连播和速览的内容。`review/main-decoded.jpg` 和 `review/orbit-decoded.jpg` 每行是一顶帽子的解码抽样。`review/originals.json` 是 48 张原帧的再渲染比对记录。不同显卡或驱动的浮点和多重采样边缘可能略有差异。`review/free-views.jpg` 来自自由查看器的离屏机位测试。
