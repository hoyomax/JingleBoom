# 12 款圣诞帽离线物理与表演

从 XmasSpace 目录运行。所有录像与分析结果写入 `output/HatMotion`，不需要启动 Blender、PICO 或 APK。输入为 `output/HatLab/_work/native.f32` 和 `output/christmas_hats_v2_cartoon` 内同款 GLB，每款独立优先选择 `finish_v2`，缺少时选择 `eye_studio_v1`。保留模型的关节、权重、形态键和时钟。重新运行会刷新同名输出，若资产发生变化，请先保留需要继续使用的录像及坐标配对。

## 入口

```powershell
$py = 'C:/Users/HOYOMAX/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
& $py -B -X utf8 Tools/HatMotion/run.py
& $py -B -X utf8 Tools/HatMotion/record.py
& $py -B -X utf8 Tools/HatMotion/check_reel.py
& $py -B -X utf8 Tools/HatMotion/audit_frames.py
& $py -B -X utf8 Tools/HatMotion/detail.py
```

- `run.py` 使用 Python 3.12 和 NumPy，按 90 Hz 原生时钟生成姿态和数值 QA。录制前先核对 `sources.json`。它记录模型、姿态和轨迹的 SHA-256。
- `record.py` 需要 Pillow、`output/HatLab/_work/lib` 中的 ModernGL 5.13 和 glcontext、OpenGL 3.3、Windows 微软雅黑、Flova 自带 FFmpeg 和 libx264。全程使用独立离屏上下文，录制 1080p30 H.264 无声 MP4。源文件摘要与姿态清单不符时会停止，避免新旧资产混录。试拍可执行 `record.py --proof 1 3 9`，仅写选定款式关键帧。
- `check_reel.py` 用 FFmpeg 解码视频，并用当前几何检查画面边界、投影、帧数和时长。生成 `reel.json` 和 `HatMotion.jpg`。
- `audit_frames.py` 对成片解码，按网格投影定位并截取原像素局部，输出 `joins.jpg`。方括号是每款从零开始的 90 Hz 帧号。
- `detail.py` 补查 01、03、09 的逐帧接触，验证原生矩阵与 LiveMRPlayer 加载器一致性。对录制后更新的资产另行解算，若捏点或矩阵不匹配会中止。详细复核记录在 `detail.json` 和 `QA.md`。

## 特效坐标

`HatMotion_72s.mp4` 和 `screen.npy` 必须配对。每款 6 秒，共 2160 帧。视频帧号 `f = 0..2159` 时，读取 `x, y, r = screen[f // 180, f % 180]`。三者均为 1920×1080 原图上的像素，原点在左上，X 右、Y 下。数组为 float32，形状 (12,180,3)。不可先裁黑边或二次变焦。

| 每款视频帧 | 90 Hz 轨迹状态 | 投影参考 |
|---|---|---|
| 0–15 | 悬浮、右手靠近 | 帽体中心 |
| 16–43 | 捏取 | 帽体中心 |
| 44–60 | 飞行 | 帽体中心，可跟随拖尾 |
| 61–179 | 佩戴、左右摇头 | 头部帽口输入点，可投落点闪光 |

每帧取原始 `j = 3 * (f % 180)`。原生状态切换在 46、131、181 帧。半径为帽檐横向尺寸在相机平面上的近似投影。60 → 61 帧会切换参考点，拖尾终止和落点特效分开使用，不跨这两帧求飞行速度。魔法特效由 01 另行合成。

## 变换与附件

`poses.npz` 三键均为 float32 列向量矩阵，米制，平移在 [:3,3]，不转置。

- `skin[款,帧,关节]` 是 glTF 的 global_pose @ inverseBind，按每款 skins[0].joints 的真实次序。完整形状为 (12,540,12,4,4)。
- `world[款,帧]` 包含缩放，形状 (12,540,4,4)。捏持时约束真实外表顶点到双指中点，落头后用给定的无噪声测试头姿及分款偏置锁定帽口。
- `nose[款,帧]` 与 world 同形，03 的 MAT_RubyNose 在蒙皮前应用，其他款为单位矩阵。使用材质包围盒中心，缺少鼻子材质时保留约定的占位。
- `liners.npz` 为 05、08 附加薄内衬，键为 vertices_05、faces_05、vertices_08、faces_08。每顶点 9 个值为 XYZ 米、法线及 sRGB。按 world @ skin[hat_root] 放置。内衬不写回模型。
- `acting.py` 编排 12 款独立动作，`drive.py` 保留原生骨骼增量并叠加二级运动。01–11 的 Blink 保留 4 秒循环，12 无原始眨眼轨。
- `QA.md` 和 `qa.json` 对比同一轨迹、同一资产上的原始及校准结果。原始列直接应用旧材质配置，不能视作新款已经在真机运行的实测数据。

## 绑定接入

`bind.patch` 仅描述 SantaHatRig.kt 接入差异，独立类为应用目录下 HatSkeletonBinding.kt。01 已反馈接入并通过编译，无需重复应用补丁。真机需分开核对可见槽位的 `bound: 12 joints mapped=12`、`first pose accepted` 及实际骨骼动作。隐藏的池化槽位只在激活后尝试绑定。消息中出现 `bind pending` 可区分场景未激活、网格未发现、刚挂组件、关节数为零与名称不全。
