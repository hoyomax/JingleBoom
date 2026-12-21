# NOEL 程序接入

运行目录为 XmasSpace。Art/ClockworkSelector/Noel 是只读交付源。当前交付来自 Selected_B 目录，使用其 Noel_Rig.glb 的控件层级和 Noel_Animated.glb 的喷焰、地面和出货光流。四路喷口和各自地面光斑共用相位，三个出货挂点固定。旧版开场与候选轮盘不参与渲染。保留旧开场源码，发布包排除 opening。18 个图标到运行 ID 的映射由 CatalogueItem.kt 维护。

1. 对方更新后，在安装了 NumPy 和 Pillow 的 Python 环境运行 `python Tools/Noel/pack.py`。脚本检查实际按键命名、半径、三角面、UV、索引和运动层级，独立生成应用资源。结果写入 output/NoelSelector/pack.json。
2. 运行 `./Build.ps1 -Offline` 生成 Builds/XmasSpace.apk。使用 `python Tools/Noel/check_release.py` 核对 APK 内所有对应资产、音频、SHA-256 以及发布版测试结果。
3. 开发人员可在 MSVC x64 命令提示符里以 /O2 /std:c++17 编译 Tools/Noel/verify_frame.cpp、native/verify_crowd.cpp 和 Tools/Headwear/verify_hoods.cpp，保留断言。首项对照旧帧尾部写入路径，只测本机 CPU。真机验收见 Builds/Noel-C-20261221/测试说明.md。
4. 运行 `python Tools/Noel/verify_B.py` 可独立检查贴图透明边、三层火焰的循环、出货口与地面反光的 41 条材质轨道。正式打包时会自动执行。
5. 新版本单独归档。历史目录中的安装脚本绑定该版本的摘要和指定头显，不应与后续 APK 混放。

## C 版更新

- 图标源在 Art/ClockworkSelector/IconC。badges.py 读取透明格间空隙，为原始键面分配相同的颜色和法线 UV。pack.py 在构建时替换旧图集，保留 Selected_B 只读。
- 原始出货动画变更后，在工程根目录运行 blender -b --factory-startup --disable-autoexec -P Tools/Noel/sample_delivery.py，重新生成 NoelTracks.kt。
- 执行 ./Build.ps1 后运行 python Tools/Noel/check_release.py。再执行 ./Build.ps1 -NoelPreview -SkipNative 后运行 python Tools/Noel/check_release.py --preview。两份签名 APK 独立存放。检查脚本会读取包内 GLB、核对两张 PNG 摘要及法线连接，并确保每个图标仍为两个三角面。
- 挂饰复测时先构建发布版，将 app/build-local/tmp/kotlin-classes/release 和 kotlin-stdlib 2.1.20 JAR 加入 Java 21 类路径。运行 java -cp <类路径> Tools/Noel/HangerTrace.java <TEMP>/NoelSway.txt，再执行 blender -b --factory-startup --disable-autoexec -P Tools/Noel/verify_hangers.py。

## 礼物反馈与空间声音

在工程根目录运行 `python Tools/Noel/gift_sounds.py`。脚本以 sounds 中三条长录音和一条魔法录音为来源，用 `剪辑/新版立体声母带` 里的前版音效重建全套 59 个单声道 WAV。以 120 ms 滑窗 K 加权电平校准短音，保留动作间强弱。读入时间按解码的音频采样点计算。切点表含原始起止、叠入时间、增益与最终摘要。不要把之前的游戏选用 CSV 当作当前单声道素材的校验表。

重建两个安装包后分别执行 `python Tools/Noel/check_release.py` 和 `python Tools/Noel/check_release.py --preview`，再执行 `python Tools/Noel/sound_catalogue.py` 校验整理试听页。
