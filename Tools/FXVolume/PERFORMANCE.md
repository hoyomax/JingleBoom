# 04 特效 · 完整佩戴与道具第二版

这版的入口是 [选片页](../../output/FXVolume/Full/select.html)。早期 README 里的片长对应旧样片。

## 如何看动作

Full/01.mp4 至 12.mp4 每段 10.6 秒。落帽后才拉开红绳与金字。最后约 2.6 秒看佩戴角色转头、点头及饰件回摆。Full/preview.mp4 按编号连播，overview.mp4 每四顶一组，motion.mp4 是无声的佩戴段拼接。Throws/V2/preview.mp4 为姜饼砖与圣诞火鸡，all.mp4 还保留原版前三件道具。orbit.mp4 定格命中后的一刻并绕拍。

这是 PC 镜头表演。投掷、佩戴者头部轨迹和景别由预览工程控制。wear_motion.py 从项目的 90 Hz 骨骼动画和模型快照驱动网格，另算加速度响应、挂球摆动及盒盖弹簧。实际戴帽与头部追踪需由游戏端独立接入。视频无法用作 PICO 帧率测试。

## 重做

按原结构解压到独立工作目录。Windows、Python 3.12、NumPy、Pillow、OpenGL 4.3、FFmpeg 与 ffprobe（含 h264_nvenc）的环境说明见 README.md。专用 Python 库在 output/FXVolume/deps。以下命令从 Tools/FXVolume 执行。

```powershell
python -B wear_film.py
python -B showtime.py
python -B propfilms.py 1 2 3
python -B feast_film.py
python -B performance_delivery.py
```

只重做一顶可执行 python -B wear_film.py 8。已有前三件道具的 MP4 和 WAV 时跳过 propfilms.py。feast_geo.py 为道具网格，feast_air.py 为体积光烟，feast.py 控制动作与场景。归档包含输入、源文件、动作缓存和报告，成片另存。

## 核对

Full/qa.json 和 Throws/V2/qa.json 记录解码帧数与音轨。Full/NN-pose.npz 为姿势缓存。NN-movement.csv 每 6 帧采样一次。peak_vertex_relative_to_root_mm 为去掉帽根整体运动后顶点相对绑定姿势的最大偏移，包含角色本身的表演。max_abs_ndc 用于检查采样时刻模型顶点是否超出左右或上下画框，不评估光效边缘。
