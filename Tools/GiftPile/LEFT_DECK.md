# 礼物枪与左侧双层轮盘

本轮用户要求把 Art/JingleBell/HOYO-BooM.glb 原样接进游戏。模型和 28 张内嵌贴图按字节保留。原文件为 19,978 个三角面，包含 360 面的占位球。运行时只隐藏原占位球，替换为玩家所选的实物。代码用原机械动画的十二条局部轨道和弹簧形态键，根节点改由手臂和开场位姿驱动。光照探针按原五盏摄影灯的位置、尺寸和颜色生成，只绑定到礼物枪。PICO 对 HDR、清漆和真实遮挡的支持需实测。

## 接入位置

- app/src/main/assets/launcher 下有原枪、局部反射环境、双环和装填及落地数据。res/raw/jb_*.wav 来自原声工程的分段音轨。十组主事件按原时间可无误差重组为原 WAV，另附独立铃声。
- JingleBell.kt 和 MagneticMount.kt 管装配、运动轨道、右手五指朝向、落地、蓄力和吸附。LeftDeck.kt 负责左手轮盘、捏取、装填及音效。LoaderGlove.kt 使用左手关节绘制前景手套。XmasStageScene.kt、HomeStage.kt 承接加载和每帧调用。GiftFlight.kt、GiftOpening.kt 接左侧提前飞出时间和舱内显示。没有修改原生 ABI。
- 用户指示的地面段通过 landing.bin 播放。表格 180 × 7 float32 大端，每帧位置三元组和 XYZW。第 51、80、96、103 帧先后触地，145 帧稳定。五指朝向满足 132ms 后才播放后 34 帧振动，再用 257ms 动态对准肘腕轴。朝向正常来自身体追踪，缺少可靠肘点时使用腕到中指掌指关节近似。原生双手覆盖模式一起控制，装备后用可追踪左手套保持前景。
- 上排 12 顶展示宽度为第一版的两倍。下排 6 件主选按前次增加 35% 后的尺寸，其他位置按用户圈选再乘 3.5。锁盖前把物品切换为同款刚性 mini 网格并按顶点包围半径缩小。舱内和枪口轨迹使用原 GLB 的第 67 至 139 帧。发射完成、前筒收回后再计 2 秒，随后用 0.5 秒打开舱盖。发射目标仍由已有程序的注视与头部目标求解。
- 这版未操作设备、未更新 APK。请在 01 真机集成环节核查右肘追踪、手套与系统手臂显示互斥、原始 PBR 反光和装备后高负载帧耗。离线视频的手臂是模拟数据。动态磁吸接近路径与用户房间内其他物体之间未计算真实碰撞。

## 核验

项目根目录下可离线运行 gradlew.bat --offline :app:testDebugUnitTest :app:mergeDebugAssets。项目 Tools/GiftPile 中 deck_original.py 生成原件和摄影棚反射图，deck_clearance.py 计算 18 个不同装填比例并逐姿态复核三角面，deck_drop.py 生成落地支撑轨迹，deck_audio.py 生成分轨。deck_assets.py、deck_rails.py、deck_page.py 打包 HTML 及环形资产。deck_verify.cjs 测试手势，deck_manual.cjs 用离线浏览器输入复查，deck_record.cjs --render、deck_chamber.cjs 和 deck_finish.py 生成带声回放。

录像文件、模型校验、装填检查、触地采样和事件时间都在 output/GiftPile/LeftDeck。离线回放独立读取原枪 GLB，实现有限视角的交互复现，采用单独的预演着色器。网页的“亲手试试”从装备后开始，用移动指针、按住左键、滚轮和点击红钮分别模拟拨轮、捏取、观察和按压。
