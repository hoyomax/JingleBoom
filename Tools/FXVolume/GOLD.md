# 04　红绳上的祝福

[选片页](../../output/FXVolume/Gold/select.html)　·　[金字特写](../../output/FXVolume/Gold/solo.mp4)　·　[四格速览](../../output/FXVolume/Gold/overview.mp4)　·　[十二顶连播](../../output/FXVolume/Gold/preview.mp4)

本轮交付在 `output/FXVolume/Gold`。上一级目录的 MP4、自由查看器和旧版 README 保留上一版演示。PC 影片、GLB 和性能测试代表三种不同的工作负载。没有修改游戏程序、设备、原始帽子或活跃场景。

## 小精灵的动作

在影片约 3.40 秒落帽，等约 0.37 秒，红绳才从左侧开始展开。接入时按实际佩戴状态触发，等戴稳再启动，不用写死影片时间。每顶帽子的祝福跟随该帽子形变后的最高点，避开头顶装饰。雪人下面的积雪承接帽口。作为视觉参照，帽顶到完全展开的文字下沿约有 5 厘米间隔。

- 字幕动画本身长 4.04 秒。前 1.20 秒拉绳，小精灵把最后一个字往回拽了一下。字模各绕最高笔画的挂点摆动。红绳上有绳结、挂线和端饰，六套端饰为铃铛，另六套为松针和红果。
- 定稿使用 [GPT Image 亮金设定](../../output/FXVolume/Gold/concept.png) 的材质方向，形状取自用户选中的 [B 版字形](../../output/FXVolume/Type/Imps/B.png)。离线从轮廓建模并清除细碎悬点。PC 样片由 48 个独立字模、动态绳索、三维微粒、实时反射与光晕组成。动画运行时不采样汉字图。近看轮廓与金属反射和设定图略有差异。
- 对应表和模型面数见 [manifest.json](../../output/FXVolume/Gold/Models/manifest.json)。每顶独立影片 `Gold/01.mp4` 至 `Gold/12.mp4` 为 1080p60，8.2 秒，合成双声道。编号 PNG 是未编码原帧。

## GLB 接入要点

将 GLB 场景整体挂在帽子顶点中心，单位为米，Y 向上，初始正面朝 +Z。已有上方留白，不用重复加高度。让整体朝向观看者，保留相同的世界空间双眼锚点。触发一次 `PullTheWish`，4.04 秒后隐藏并回收。首次显示前将动画采样到零时刻，默认未播放姿势为方便查看的展开姿势。提前摘帽可提前收回。建议复用同一模型，避免全套同时入场。

每套一副骨架，59 或 60 个关节，3 至 4 个材质组。四字、三维绳段、绳结、端饰、5 个闪星和 24 颗金屑共 7,148 至 8,612 个三角面。金色 PBR 材质内嵌 128×128 的微表面色纹和法线两张小图。标准 GLB 将绳子近似为分段弯曲，用较少的实体闪光。影片里的程序化扫光、密集抖落的金粉、泛光和声效另见 `gilded.py`、`goldfilm.py`。GLB 本身不含帽子、落帽触发逻辑和特定引擎的自定义着色器。亮度和反射依赖目标场景，未在 PICO 引擎验证。

[模型检查](../../output/FXVolume/Gold/Models/qa.json) 读取实际二进制并核对 12 套各 102 个采样时刻的关节变换、法线、蒙皮权重、材质分组与纹理。绕拍视频用独立诊断灯光重建第一套骨骼动画，在展开后暂停动作绕转一周。光照和纹理在诊断工具中近似采样。片尾及完整连播的解码记录见 [视频检查](../../output/FXVolume/Gold/qa.json)。

## 同批试片

- [鹿角灯光](../../output/FXVolume/Deer/comparison.mp4) 同一镜头左边模拟原球壳硬边，右边改用径向衰减。14 盏灯保留原有灯位、颜色和 1.5 秒追逐时序。画面为 PC 预览。独立接入包包含 `soft.patch` 与 `deer_bloom.png`。审核时以 XmasSpace 为根，图片对应 `app/src/main/assets/deer_bloom.png`。补丁仅作用于鹿角的发光层，透传已有的观看者位置供朝向计算。每灯两块共享渐变纹理的面，深度测试开启，深度写入关闭。加载失败时保留原模型灯珠。补丁通过 `git apply --no-index --check` 文本匹配检查，未应用或编译。
- [投掷爆炸](../../output/FXVolume/Throws/preview.mp4) 依次是金猪存钱罐、冰冻闹钟、幸运煤球、姜饼砖、圣诞火鸡。独立视频在 `Throws`，原雪球无变更。[绕拍](../../output/FXVolume/Throws/orbit.mp4) 用于检查空间深度。
- [轻量试验](../../output/FXVolume/Lite/comparison.mp4) 左侧为完整效果，右侧为镂空材质加三维带状网格，半速播放。树帽与闹钟两组真实空间轨迹单独测试。两眼共用朝向，另附 [双眼视差图](../../output/FXVolume/Lite/stereo.jpg)。每条主带约 48 个三角面，动态小物和金粉合批。主峰在 16,408 三角面以内，单次效果 2 至 3 次绘制。
- [性能数据](../../output/FXVolume/Lite/timing.csv) 来自 RTX 4080 上的 OpenGL 单眼 1920×1080 四倍多重采样。每个时间点重放 32 次，舍弃 6 次预热，用 GPU 计时查询。仅算已准备好的特效绘制，不含 CPU、网格生成、帽子、角色、祝福、场景、后期和头显合成。不可直接换算 PICO 帧率。真机检查建议依次看单个近景、连续投掷、多个帽子同时戴上时的双眼帧时和透明层覆盖率。面数更少，细粉密度和颜色也会变化。

## 重新生成

在 Windows 项目根目录，按 [旧版 README 的环境说明](README.md) 准备 Python、依赖与 FFmpeg。新归档包含模型快照、选用轮廓、程序、GLB、提示词和专用依赖。保持 Tools 与 output 平级。影片未打包。执行以下命令不会写入 app。

```powershell
$py = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
Set-Location Tools/FXVolume
& $py -B pendants.py
& $py -B antlers.py
& $py -B goldfilm.py solo 1 2 3 4 5 6 7 8 9 10 11 12
& $py -B goldindex.py
& $py -B portable.py
& $py -B portable_check.py
& $py -B propfilms.py
& $py -B propindex.py
& $py -B litetest.py
& $py -B handoff.py
```

如需针对最新游戏代码重新生成鹿角差异文件，在完整项目里单独执行 `deer_handoff.py`。此脚本只读取已有 Kotlin 源码，旧版定位行已变化时会终止，避免产生过时补丁。
