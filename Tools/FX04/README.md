# XmasSpace · 04 特效

[PC 主片](../../output/FX04/preview.mp4)　[高清回放](../../output/FX04/baked_HQ.mp4)　[轻量回放](../../output/FX04/baked_preview.mp4)　[对照图](../../output/FX04/compare.jpg)

两段各 8.2 秒，2560 × 1440，60 fps，H.264 BT.709 和 48 kHz 双声道 AAC。第 1 段是 01B 圣诞树，第二段从 8.20 秒开始，为 02D 雪人。主片用本机离屏渲染，动作是为审片设计的单目镜头。未连接头显，未改 APK、追踪和游戏文件。

## 复现

在 XmasSpace 根目录用 PowerShell 执行以下命令。程序会重写同名样片与烘焙文件。默认用本机 RTX 4080，需 Windows、OpenGL 4.3、支持 h264_nvenc 的 FFmpeg、Python 3.12、NumPy、Pillow、ModernGL，字体为 Windows 中的华文琥珀和微软雅黑。FFmpeg 可由 PATH 或本机 Flova 提供。ModernGL 优先使用项目现有的 output/HatLab/_work/lib。

```powershell
$py = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
& $py -B Tools/FX04/render.py
& $py -B Tools/FX04/sound.py
& $py -B Tools/FX04/finish.py
& $py -B Tools/FX04/verify.py
& $py -B Tools/FX04/benchmark.py
```

- 场景只读导入 Tools/HatMotion 下的 model.py、cast.py 和 shaders.py。帽子来自 app/src/main/assets/winter 下的 hat_1.glb、hat_2.glb、catalogue.json 和三个 ball 模型。objects.py 校验本次用的两个打包文件的 SHA-256。模型版本变更后需先复核结构、尺寸与接缝再更新校验值。
- 输出目录 V9/01B.png 与 V9/02D.png 是两张下载的成图。gallery.py 从同一目录的 48 个 WebP 预览重建选图页与确认图。用户选择保存在 chosen.json，包含各自的 Midjourney 详情链接。复现不用访问 Midjourney。
- stage.py 保存镜头、头部和帽子轨迹，magic.py 控制光点的聚散和冲击波。两张源图按亮度和颜色分离，按弧线时序及深度分布成粒子，飞行高潮时聚回选图构图，随后逐粒散开。原图背景、边缘及画面外元素不参与合成。composite.py 处理灯光、雪、辉光、遮挡和文字扫光。art.py 生成冬夜背景及两张祝福贴图。sound.py 在本机合成了不同音区的钟琴、风声、碰撞和泛音。
- 雪人修复只在 objects.py 的工作副本上进行。按蒙皮权重分离相互独立的雪人和礼帽网格，整体下移 15.5 mm，压低毡帽后侧高点，补连续积雪薄层并固定接面以下关节。原模型保持原状。joint.jpg 来自最终编码，rim.png 为检查用多角度试片。
- 只调整一顶时可设置环境变量 FX04_ONLY 为 01B 或 02D，运行 render.py 后再用 finish.py 合片。要重新制作全部影片，请清空该变量。render.py 也可单独指定 pc、replay、bakeHQ 或 playHQ 阶段。回放阶段依赖对应烘焙和 PC 对照帧。

## 回放资源

轻量资源放在 output/FX04/Baked，高清资源在其 HQ 子目录。每顶只需对应的 layers.mp4、title.png 和 JSON，即可取出主粒子层、前景及文字时序。两层光效共用一个黑底 H.264 视频，不含人物、帽子、天空或游戏界面。播放素材是数据图，直接看会发现下方前景被分成两块。完整的合成效果请看上方两份回放。

| 文件规格 | 主层 | 前景还原后 | 打包帧 |
| --- | --- | --- | --- |
| 轻量 | 1920 × 1080 | 960 × 540 | 1920 × 1360 |
| HQ | 2560 × 1440 | 1280 × 720 | 2560 × 1800 |

时间用 60 Hz 和零基帧索引。每顶 492 帧，光效为前 448 帧，之后取黑。约第 85 帧发射，第 156 帧为选图构图，第 204 帧触顶，第 219 帧绽放，第 324 帧可检查文字。JSON 中每一行依次为帧号、慢动作映射后的仿真秒、帽子中心横纵坐标、文字中心横纵坐标、文字宽占比、文字透明度。UV 原点在左上。标题是独立透明 PNG，按原比例采样。对于 16∶9 画面，文字高度占比为宽度占比乘 0.54717。

1. 按 JSON 的 back、frontTop、frontBottom 读取像素矩形。前景的上下两半在视频下方左右并排。轻量视频最下方留了 10 行填充。layers.glsl 给出了分区采样及以帽心为锚点的二维变换。
2. 解码为 BT.709 显示 RGB 后做滤色混合，先画主层，再画角色和帽子，再叠加前景。最后按透明度画祝福。项目中的参考播放器是 render.py 的回放分支。它不运行拖尾粒子、冲击波模拟及辉光模糊，仍绘制演示角色、背景雪、独立灯泡与标题扫光。
3. 两种烘焙均绑定这次的单目镜头，粒子内部没有逐点双目视差。后续在 MR 使用时，应分别处理蓄势、飞行、命中的事件时间，按每眼投影对齐锚点，并把长尾分段贴合真实轨迹。任意轨迹和视角不能保证与这条样片一致。

## 验证边界

finish.py 对三份合成片和四个分层视频逐帧解码。verify.py 对两条最终编码与同长度主片做全帧 SSIM 和 PSNR 对比，原始数值见 fidelity.json。相同背景会抬高全画面相似度，放大时请看高速星屑和细小冰晶。分阶段数据在各级目录内的 measurement.json。benchmark.py 使用桌面 OpenGL 时间查询，比较同一分辨率下原粒子 pass 和已驻留纹理的两层拆包，不包含解码、上传、角色、环境、标题或成片编码。不能据此推算 PICO 帧率。
